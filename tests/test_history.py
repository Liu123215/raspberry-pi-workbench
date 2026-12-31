"""Status history persistence and sampling with synthetic observations only."""

import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from isolated_app import isolated_app


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        app = isolated_app(home)
        app.__enter__()
        self.addCleanup(app.__exit__, None, None, None)
        self.extra = importlib.import_module('extras_v2')
        self.assertEqual(self.extra.BASE, home / '.local/share/pi-workbench')
        self.extra.BASE.mkdir(parents=True)
        self.file = self.extra.BASE / 'history.json'

    def sample(self, status, now=500):
        with patch.object(self.extra.time, 'time', return_value=now):
            self.extra._sample(lambda: status)
        return json.loads(self.file.read_text(encoding='utf-8'),
                          parse_constant=lambda x: self.fail('Non-finite history JSON: ' + x))

    @staticmethod
    def valid_sample(timestamp=500):
        return {'time': timestamp, 'temperature': 81, 'memory_percent': 75.0,
                'disk_free_bytes': 10, 'camera': 'failed', 'online': False}

    @staticmethod
    def status():
        return {'cpu_temp_c': 81, 'memory': {'total_bytes': 100, 'available_bytes': 25},
                'disk': {'total_bytes': 200, 'free_bytes': 10}, 'camera_service': 'failed',
                'ip_addresses': []}

    def test_sampler_recovers_incompatible_stored_history(self):
        for value in (None, [], {'samples': None}, {'samples': 12},
                      {'samples': 'stale', 'alerts': False}):
            with self.subTest(value=value):
                self.file.write_text(json.dumps(value), encoding='utf-8')
                self.assertEqual(self.sample(self.status()), {
                    'samples': [self.valid_sample()],
                    'alerts': ['high_temperature', 'low_disk', 'camera_failed',
                               'network_disconnected']})

    def test_sampler_records_available_metrics_without_false_threshold_alerts(self):
        for changes, expected in [
            ({'cpu_temp_c': 'unknown', 'memory': None, 'disk': []},
             {'temperature': None, 'memory_percent': None, 'disk_free_bytes': None,
              'alerts': []}),
            ({'cpu_temp_c': float('nan'),
              'memory': {'total_bytes': 100, 'available_bytes': True},
              'disk': {'total_bytes': float('inf'), 'free_bytes': 25}},
             {'temperature': None, 'memory_percent': None, 'disk_free_bytes': 25,
              'alerts': []}),
            ({'cpu_temp_c': 81, 'memory': {'total_bytes': 0, 'available_bytes': 25},
              'disk': {'total_bytes': 200, 'free_bytes': -1}},
             {'temperature': 81, 'memory_percent': None, 'disk_free_bytes': None,
              'alerts': ['high_temperature']}),
            ({'cpu_temp_c': 10 ** 400,
              'memory': {'total_bytes': 100, 'available_bytes': 125},
              'disk': {'total_bytes': 200, 'free_bytes': False}},
             {'temperature': None, 'memory_percent': None, 'disk_free_bytes': None,
              'alerts': []}),
            ({'cpu_temp_c': None,
              'memory': {'total_bytes': 100, 'available_bytes': 0},
              'disk': {'total_bytes': 100, 'free_bytes': 0}},
             {'temperature': None, 'memory_percent': 100.0, 'disk_free_bytes': 0,
              'alerts': ['low_disk']}),
        ]:
            with self.subTest(changes=changes):
                self.file.unlink(missing_ok=True)
                status = self.status()
                status.update(camera_service='active', ip_addresses=['synthetic-address'])
                status.update(changes)
                h = self.sample(status)
                alerts = expected['alerts']
                self.assertEqual(h['alerts'], alerts)
                self.assertEqual(h['samples'], [{
                    'time': 500, 'temperature': expected['temperature'],
                    'memory_percent': expected['memory_percent'],
                    'disk_free_bytes': expected['disk_free_bytes'],
                    'camera': 'active', 'online': True}])

    def test_sampler_keeps_unknown_camera_and_network_separate_from_failures(self):
        for value in ({}, {'camera_service': {'invalid': True}, 'ip_addresses': 'invalid'}):
            with self.subTest(value=value):
                self.file.unlink(missing_ok=True)
                h = self.sample(value)
                self.assertEqual(h, {'samples': [{
                    'time': 500, 'temperature': None, 'memory_percent': None,
                    'disk_free_bytes': None, 'camera': None, 'online': None}],
                    'alerts': []})

    def test_sampler_retains_valid_history_within_cap(self):
        previous = {'samples': [self.valid_sample(i) for i in range(1441)]}
        previous['samples'][1440] = None
        self.file.write_text(json.dumps(previous), encoding='utf-8')
        h = self.sample(self.status(), now=2000)
        self.assertEqual(len(h['samples']), 1440)
        self.assertEqual(h['samples'][0], self.valid_sample(1))
        self.assertEqual(h['samples'][-1], self.valid_sample(2000))


if __name__ == '__main__':
    unittest.main()
