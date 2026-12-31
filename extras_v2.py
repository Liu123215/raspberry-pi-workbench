import json, math, os, shutil, socket, subprocess, threading, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

BASE = Path.home() / '.local' / 'share' / 'pi-workbench'
LOCK = threading.RLock()
BACKUP_LOCK = threading.Lock()

def _read(name, default):
    try:
        return json.loads((BASE / name).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default

def _write(name, value):
    BASE.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = BASE / (name + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    os.chmod(tmp, 0o600)
    tmp.replace(BASE / name)

def _history_number(value):
    # JSON booleans are not numeric readings; non-finite values (and integers
    # too large to represent as finite numbers) cannot be sent to the browser.
    if type(value) not in (int, float):
        return None
    try:
        return value if math.isfinite(value) else None
    except OverflowError:
        return None

def _history_camera(value):
    return value if isinstance(value, str) and value in (
        'active', 'inactive', 'failed', 'activating', 'deactivating', 'unknown') else None

def get_history():
    with LOCK:
        raw = _read('history.json', {})
        if not isinstance(raw, dict):
            raw = {}
        samples = []
        rows = raw.get('samples')
        if isinstance(rows, list):
            for row in rows[-1440:]:
                if not isinstance(row, dict):
                    continue
                sample = {key: _history_number(row.get(key)) for key in (
                    'time', 'temperature', 'memory_percent', 'disk_free_bytes')}
                if sample['time'] is None:
                    continue
                sample['camera'] = _history_camera(row.get('camera'))
                online = row.get('online')
                sample['online'] = online if isinstance(online, bool) else None
                samples.append(sample)
        alerts = raw.get('alerts')
        alerts = [alert for alert in alerts if isinstance(alert, str) and alert in (
            'high_temperature', 'low_disk', 'camera_failed', 'network_disconnected'
        )] if isinstance(alerts, list) else []
        return {'samples': samples, 'alerts': alerts}

def _sample(status):
    s = status(); now = time.time()
    memory = s.get('memory'); disk = s.get('disk')
    if not isinstance(memory, dict):
        memory = {}
    if not isinstance(disk, dict):
        disk = {}
    total = _history_number(memory.get('total_bytes'))
    available = _history_number(memory.get('available_bytes'))
    memory_percent = None
    if total is not None and total > 0 and available is not None and 0 <= available <= total:
        memory_percent = round((total - available) / total * 100, 1)
    disk_total = _history_number(disk.get('total_bytes'))
    disk_free = _history_number(disk.get('free_bytes'))
    if disk_free is not None and (disk_free < 0 or (
            disk_total is not None and disk_total >= 0 and disk_free > disk_total)):
        disk_free = None
    addresses = s.get('ip_addresses')
    item = {'time': now, 'temperature': _history_number(s.get('cpu_temp_c')),
            'memory_percent': memory_percent, 'disk_free_bytes': disk_free,
            'camera': _history_camera(s.get('camera_service')),
            'online': bool(addresses) if isinstance(addresses, list) else None}
    alerts = []
    if item['temperature'] is not None and item['temperature'] >= 80: alerts.append('high_temperature')
    if disk_total is not None and disk_total > 0 and disk_free is not None and disk_free / disk_total < .1: alerts.append('low_disk')
    if item['camera'] == 'failed': alerts.append('camera_failed')
    if item['online'] is False: alerts.append('network_disconnected')
    with LOCK:
        h = get_history(); h['samples'] = (h['samples'] + [item])[-1440:]; h['alerts'] = alerts
        _write('history.json', h)

def get_shortcuts():
    with LOCK: return _read('shortcuts.json', [])

def save_shortcuts(data):
    from urllib.parse import urlsplit
    if not isinstance(data, list) or len(data) > 30: raise ValueError('Expected up to 30 shortcuts')
    result = []
    for item in data:
        if not isinstance(item, dict): raise ValueError('Invalid shortcut')
        label = str(item.get('label', '')).strip(); url = str(item.get('url', '')).strip()
        p = urlsplit(url)
        if not label or len(label) > 80 or len(url) > 1024 or p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password:
            raise ValueError('Shortcut requires a label and HTTP(S) address')
        result.append({'label': label, 'url': url})
    with LOCK: _write('shortcuts.json', result)
    return result

def network_check():
    start = time.monotonic()
    try:
        with socket.create_connection(('1.1.1.1', 53), timeout=3): pass
        return {'reachable': True, 'latency_ms': round((time.monotonic() - start)*1000, 1), 'target': '1.1.1.1:53', 'method': 'TCP'}
    except OSError as exc:
        return {'reachable': False, 'latency_ms': None, 'target': '1.1.1.1:53', 'method': 'TCP', 'error': str(exc)}

def speed_test():
    start = time.monotonic(); size = 0
    with urlopen('https://speed.cloudflare.com/__down?bytes=2000000', timeout=15) as response:
        while size < 2000000:
            data = response.read(min(65536, 2000000-size))
            if not data: break
            size += len(data)
    if size != 2000000:
        raise ValueError('Speed test ended before the complete sample was downloaded')
    seconds = time.monotonic() - start
    return {'bytes': size, 'seconds': round(seconds, 2), 'download_mbps': round(size * 8 / max(seconds, .001) / 1000000, 2)}

def get_backup():
    with LOCK: return _read('backup.json', {'enabled': False, 'source': str(Path.home() / 'Pictures' / 'CCD Camera'), 'destination': '', 'interval_hours': 24, 'last_success': None, 'last_error': None})

def _validate_backup(source, destination):
    if not isinstance(source, str) or not source.strip() or not isinstance(destination, str) or not destination.strip():
        raise ValueError('Choose both a source and a destination folder')
    home = Path.home().resolve(); src = Path(source).expanduser().resolve(strict=True); dst = Path(destination).expanduser().resolve(strict=True)
    if not src.is_dir() or not dst.is_dir() or src == home or home not in src.parents: raise ValueError('Source must be an existing folder inside your home directory')
    if src == dst or src in dst.parents or dst in src.parents: raise ValueError('Source and destination cannot contain each other')
    if src.stat().st_dev == dst.stat().st_dev: raise ValueError('Choose an external mounted disk as destination')
    if not os.access(dst, os.W_OK): raise ValueError('Destination is not writable')
    return src, dst

def configure_backup(data):
    enabled = data.get('enabled', False)
    if not isinstance(enabled, bool): raise ValueError('Invalid enabled value')
    with LOCK:
        old = get_backup()
        source = str(data.get('source', old['source'])); destination = str(data.get('destination', old['destination']))
        hours = int(data.get('interval_hours', 24))
        if not 1 <= hours <= 720: raise ValueError('Backup interval must be 1 to 720 hours')
        if enabled: _validate_backup(source, destination)
        if source != old['source'] or destination != old['destination']:
            old.update(last_success=None, last_error=None)
        old.update(enabled=enabled, source=source, destination=destination, interval_hours=hours)
        _write('backup.json', old)
        return old

def run_backup():
    if not BACKUP_LOCK.acquire(blocking=False): raise ValueError('Backup already running')
    cfg = {}
    try:
        cfg = get_backup(); src, dst = _validate_backup(cfg['source'], cfg['destination'])
        name = 'pi-workbench-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S-%fZ')
        partial = dst / (name + '.partial')
        shutil.copytree(src, partial, symlinks=True)
        partial.rename(dst / name)
        completed = time.time()
        with LOCK:
            current = get_backup()
            if (current.get('source'), current.get('destination')) == (cfg['source'], cfg['destination']):
                current.update(last_success=completed, last_error=None)
                _write('backup.json', current)
        return {'path': str(dst / name), 'last_success': completed}
    except Exception as exc:
        with LOCK:
            current = get_backup()
            if (current.get('source'), current.get('destination')) == (cfg.get('source'), cfg.get('destination')):
                current['last_error'] = str(exc)
                _write('backup.json', current)
        raise
    finally: BACKUP_LOCK.release()

def start(status):
    def sampler():
        while True:
            try: _sample(status)
            except Exception: pass
            time.sleep(60)
    def backup_worker():
        last_attempt = 0
        while True:
            try:
                cfg = get_backup()
                if cfg['enabled'] and time.time() - max(cfg.get('last_success') or 0, last_attempt) >= cfg['interval_hours'] * 3600:
                    last_attempt = time.time()
                    run_backup()
            except Exception: pass
            time.sleep(60)
    threading.Thread(target=sampler, daemon=True, name='workbench-history').start()
    threading.Thread(target=backup_worker, daemon=True, name='workbench-backup').start()
