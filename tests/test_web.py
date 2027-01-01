"""Hardware-independent HTTP checks for the workbench's core workflow."""

import http.client
import importlib
import json
import subprocess
import sys
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from isolated_app import isolated_app


class WorkbenchHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Imports create application state, so use a private temporary directory.
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        fixture = isolated_app(Path(cls.temp.name))
        fixture.__enter__()
        cls.addClassCleanup(fixture.__exit__, None, None, None)
        cls.backend = importlib.import_module('backend')
        cls.server = cls.backend.Server(('127.0.0.1', 0), cls.backend.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def authenticated_headers(self):
        return {'Cookie': 'pi_workbench=' + self.backend.TOKEN}

    def test_app_state_paths_stay_in_temporary_home(self):
        home = Path(self.temp.name)
        state = home / '.local' / 'share' / 'pi-workbench'
        self.assertEqual(self.backend.DATA, state)
        self.assertEqual(self.backend.update_service.DATA, state)
        self.assertEqual(self.backend.fan_control.DATA, state)
        self.assertEqual(self.backend.extras_v2.BASE, state)
        self.assertTrue(all(home in path.parents
                            for path in self.backend.workbench_extra.ROOTS.values()))

    def test_login_and_protected_page(self):
        status, _, page = self.request('GET', '/')
        self.assertEqual(status, 200)
        self.assertIn(b'name="token"', page)
        status, _, _ = self.request('GET', '/api/tasks')
        self.assertEqual(status, 401)
        status, _, _ = self.request('GET', '/api/tasks', headers={'Cookie': 'pi_workbench=invalid'})
        self.assertEqual(status, 401)

        status, headers, _ = self.request('GET', '/?token=' + self.backend.TOKEN)
        self.assertEqual(status, 303)
        self.assertEqual(headers['Location'], '/')
        self.assertIn('HttpOnly', headers['Set-Cookie'])
        self.assertIn('SameSite=Strict', headers['Set-Cookie'])
        status, _, page = self.request('GET', '/', headers=self.authenticated_headers())
        self.assertEqual(status, 200)
        self.assertEqual(page, (self.backend.ROOT / 'index.html').read_bytes())
        self.assertEqual(self.backend.TOKEN_FILE.stat().st_mode & 0o777, 0o600)

    def test_task_validation_and_origin_protection(self):
        headers = self.authenticated_headers()
        headers.update({'Content-Type': 'application/json',
                        'Origin': 'http://127.0.0.1:' + str(self.server.server_port)})
        task = {'website': {'enabled': False, 'url': '', 'interval_seconds': 300},
                'photo': {'enabled': False, 'interval_seconds': 3600}}
        body = json.dumps(task)
        status, _, _ = self.request('POST', '/api/tasks', body, {'Content-Type': 'application/json'})
        self.assertEqual(status, 401)
        status, _, _ = self.request('POST', '/api/tasks', body, {**headers, 'Origin': 'http://example.com'})
        self.assertEqual(status, 403)
        status, _, data = self.request('POST', '/api/tasks', body, headers)
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(data)['website']['enabled'])
        saved = json.loads(self.backend.SETTINGS_FILE.read_text())
        task['website'].update(enabled=True, url='file:///etc/passwd')
        status, _, _ = self.request('POST', '/api/tasks', json.dumps(task), headers)
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(self.backend.SETTINGS_FILE.read_text()), saved)

    def test_photo_path_traversal_rejected(self):
        status, _, _ = self.request('GET', '/photo/%2e%2e%2faccess-token', headers=self.authenticated_headers())
        self.assertEqual(status, 404)


    def test_v3_overview_auth_and_schema(self):
        status, _, _ = self.request('GET', '/api/v3/overview')
        self.assertEqual(status, 401)
        status, _, body = self.request('GET', '/api/v3/overview',
                                      headers=self.authenticated_headers())
        self.assertEqual(status, 200)
        report = json.loads(body)
        self.assertEqual(report['version'], '3.0')
        self.assertEqual([s['port'] for s in report['services']], [8766, 8080, 11434, 8091])
        self.assertNotIn('hostname', report['device'])
        self.assertNotIn('ip_addresses', report)
        self.assertNotIn('access-token', body.decode())
        self.assertIn('history', report)
        self.assertIn(report['gemma_service'], ('active', 'inactive', 'failed', 'activating', 'deactivating', 'unknown'))
        self.assertEqual(self.request('GET', '/api/v3/overview',
                        headers={**self.authenticated_headers(), 'Host': 'not-local.example'})[0], 403)
        self.assertEqual(self.request('POST', '/api/v3/overview', '{}',
                        self.authenticated_headers())[0], 404)
        status, _, page = self.request('GET', '/', headers=self.authenticated_headers())
        self.assertEqual(status, 200)
        self.assertIn(b'v3-dashboard', page)
        self.assertIn(b'Version 3.0', page)

    def test_v2_history_normalizes_incompatible_containers_without_writing(self):
        history_file = self.backend.extras_v2.BASE / 'history.json'
        self.addCleanup(history_file.unlink, missing_ok=True)
        self.assertEqual(self.request('GET', '/api/v2/history')[0], 401)
        for history in (None, [], {'samples': None, 'alerts': 'invalid'},
                        {'samples': 12}, {'samples': 'invalid'}, {'samples': {}}):
            with self.subTest(history=history):
                history_file.write_text(json.dumps(history), encoding='utf-8')
                original = history_file.read_bytes()
                status, _, body = self.request(
                    'GET', '/api/v2/history', headers=self.authenticated_headers())
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body), {'samples': [], 'alerts': []})
                self.assertEqual(history_file.read_bytes(), original)

    def test_v2_history_returns_valid_json_and_keeps_usable_samples(self):
        history_file = self.backend.extras_v2.BASE / 'history.json'
        self.addCleanup(history_file.unlink, missing_ok=True)
        valid = {'time': 100, 'temperature': 42.5, 'memory_percent': 25,
                 'disk_free_bytes': 1234, 'camera': 'active', 'online': True}
        history_file.write_text(json.dumps({'samples': [
            valid,
            {'time': 200, 'temperature': float('inf'), 'memory_percent': float('nan'),
             'disk_free_bytes': 10 ** 400, 'camera': {'private': 'invalid'},
             'online': 'invalid'},
            None, {}, {'time': True}, {'time': 'invalid'},
        ], 'alerts': ['low_disk', None, True, {'invalid': 'value'}]}), encoding='utf-8')
        original = history_file.read_bytes()
        status, _, body = self.request(
            'GET', '/api/v2/history', headers=self.authenticated_headers())
        self.assertEqual(status, 200)
        history = json.loads(body, parse_constant=lambda x: self.fail('Non-finite JSON: ' + x))
        self.assertEqual(history, {'samples': [
            valid,
            {'time': 200, 'temperature': None, 'memory_percent': None,
             'disk_free_bytes': None, 'camera': None, 'online': None}],
            'alerts': ['low_disk']})
        self.assertEqual(history_file.read_bytes(), original)

    def test_v3_overview_accepts_malformed_history_container(self):
        history_file = self.backend.extras_v2.BASE / 'history.json'
        self.addCleanup(history_file.unlink, missing_ok=True)
        for history in ({'samples': None}, {'samples': 12}, {'samples': 'invalid'},
                        {'samples': {}}, [], None):
            with self.subTest(history=history):
                history_file.write_text(json.dumps(history), encoding='utf-8')
                with patch.object(self.backend, '_v3_port_state', return_value='unknown'), \
                     patch.object(self.backend, '_v3_throttle', return_value=None), \
                     patch.object(self.backend, '_v3_gemma_state', return_value='unknown'):
                    status, _, body = self.request(
                        'GET', '/api/v3/overview', headers=self.authenticated_headers())
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)['history'], [])
                self.assertEqual(json.loads(history_file.read_text()), history)

    def test_v3_overview_history_exports_only_finite_numeric_metrics(self):
        history_file = self.backend.extras_v2.BASE / 'history.json'
        self.addCleanup(history_file.unlink, missing_ok=True)
        history_file.write_text(json.dumps({'samples': [
            {'time': 100, 'temperature': 42.5, 'memory_percent': 25, 'disk_free_bytes': 1234},
            {'time': 200, 'temperature': None, 'memory_percent': 30},
            {'time': 300, 'temperature': {'text': 'synthetic-private-data'},
             'memory_percent': float('nan'), 'disk_free_bytes': True},
            {'time': 400, 'temperature': float('inf'), 'memory_percent': -float('inf'),
             'disk_free_bytes': 10 ** 400},
            {'time': 'synthetic-private-data', 'temperature': 45},
            {'time': True, 'temperature': 45},
            {'time': float('nan'), 'temperature': 45},
            {'temperature': 45},
            'bad sample',
        ]}), encoding='utf-8')
        original = history_file.read_bytes()
        with patch.object(self.backend, '_v3_port_state', return_value='unknown'), \
             patch.object(self.backend, '_v3_throttle', return_value=None), \
             patch.object(self.backend, '_v3_gemma_state', return_value='unknown'):
            status, _, body = self.request(
                'GET', '/api/v3/overview', headers=self.authenticated_headers())
        self.assertEqual(status, 200)
        self.assertNotIn(b'synthetic-private-data', body)
        report = json.loads(body, parse_constant=lambda token: self.fail('Non-finite JSON: ' + token))
        self.assertEqual(report['history'], [
            {'time': 100, 'temperature': 42.5, 'memory_percent': 25, 'disk_free_bytes': 1234},
            {'time': 200, 'temperature': None, 'memory_percent': 30, 'disk_free_bytes': None},
            {'time': 300, 'temperature': None, 'memory_percent': None, 'disk_free_bytes': None},
            {'time': 400, 'temperature': None, 'memory_percent': None, 'disk_free_bytes': None},
        ])
        self.assertEqual(history_file.read_bytes(), original)

    def test_status_distinguishes_missing_address_from_probe_failure(self):
        history_file = self.backend.extras_v2.BASE / 'history.json'
        self.addCleanup(history_file.unlink, missing_ok=True)
        cases = [(subprocess.CompletedProcess([], 0, '', ''), [], False),
                 (subprocess.CompletedProcess([], 0, '192.0.2.10\n', ''), ['192.0.2.10'], True),
                 (subprocess.CompletedProcess([], 1, '', ''), None, None),
                 (OSError('probe unavailable'), None, None),
                 (subprocess.TimeoutExpired(['hostname', '-I'], 2), None, None)]
        for probe, addresses, online in cases:
            with self.subTest(probe=probe):
                history_file.unlink(missing_ok=True)
                def run(args, **kwargs):
                    if args == ['hostname', '-I']:
                        if isinstance(probe, Exception):
                            raise probe
                        return probe
                    return subprocess.CompletedProcess(args, 0, 'active\n', '')
                with patch.object(self.backend.subprocess, 'run', side_effect=run):
                    status, _, body = self.request(
                        'GET', '/api/status', headers=self.authenticated_headers())
                self.assertEqual(status, 200)
                observation = json.loads(body)
                self.assertEqual(observation['ip_addresses'], addresses)
                self.backend.extras_v2._sample(lambda: observation)
                status, _, body = self.request('GET', '/api/v2/history',
                                                headers=self.authenticated_headers())
                self.assertEqual(status, 200)
                h = json.loads(body)
                self.assertEqual(h['samples'][-1]['online'], online)
                self.assertEqual('network_disconnected' in h['alerts'], online is False)

    def test_embedded_history_fallback_preserves_unknown_network_state(self):
        history_file = self.backend.extras_v2.BASE / 'history.json'
        self.addCleanup(history_file.unlink, missing_ok=True)
        history_file.unlink(missing_ok=True)
        absent = ModuleNotFoundError(name='extras_v2')
        with patch.dict(sys.modules), patch.object(self.backend.importlib, 'import_module', side_effect=absent):
            fallback = self.backend._load_release_module('extras_v2')
        fallback.BASE = history_file.parent
        fallback._sample(lambda: {'ip_addresses': None})
        history = fallback.get_history()
        self.assertIsNone(history['samples'][-1]['online'])
        self.assertNotIn('network_disconnected', history['alerts'])
        fallback._sample(lambda: {'ip_addresses': []})
        history = fallback.get_history()
        self.assertFalse(history['samples'][-1]['online'])
        self.assertIn('network_disconnected', history['alerts'])

    def test_v3_cpu_delta_excludes_guest_ticks(self):
        before = self.backend._v3_cpu_snapshot('cpu 1 2 3 40 4 1 1 1 99 99')
        after = self.backend._v3_cpu_snapshot('cpu 2 2 4 43 4 1 1 1 100 100')
        self.assertEqual(self.backend._v3_cpu_delta(before, after)['cpu'], 40.0)
        self.assertIsNone(self.backend._v3_cpu_delta({}, after)['cpu'])
        self.assertIsNone(self.backend._v3_cpu_delta(after, before)['cpu'])


if __name__ == '__main__':
    unittest.main()
