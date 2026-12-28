"""Hardware-independent HTTP checks for the workbench's core workflow."""

import http.client
import importlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch


class WorkbenchHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Imports create application state, so use a private temporary directory.
        cls.temp = tempfile.TemporaryDirectory()
        with patch.object(Path, 'home', return_value=Path(cls.temp.name)):
            cls.backend = importlib.import_module('backend')
        cls.server = cls.backend.Server(('127.0.0.1', 0), cls.backend.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.temp.cleanup()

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
        # The schema should not require local model/camera services or Pi utilities.
        with patch.object(self.backend, '_v3_port_state', return_value='unknown'), \
             patch.object(self.backend, '_v3_throttle', return_value=None), \
             patch.object(self.backend, '_v3_gemma_state', return_value='unknown'):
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

    def test_v3_overview_missing_sensors_and_history_redaction(self):
        # Simulate a non-Pi host with no sensors and a saved history containing
        # private/legacy fields; the HTTP response must stay usable and redacted.
        samples = [
            {'time': i, 'temperature': 50, 'memory_percent': 20,
             'disk_free_bytes': 1024, 'hostname': 'private-test-host',
             'ip_addresses': ['private-test-address'], 'token': 'private-test-token'}
            for i in range(1441)
        ]
        samples.append('malformed sample')
        with patch.object(self.backend, '_v3_read', return_value=''), \
             patch.object(self.backend, '_v3_cpu_usage', return_value={}), \
             patch.object(self.backend, '_v3_port_state', return_value='unknown'), \
             patch.object(self.backend, '_v3_throttle', return_value=None), \
             patch.object(self.backend, '_v3_gemma_state', return_value='unknown'), \
             patch.object(self.backend.extras_v2, 'get_history', return_value={'samples': samples}):
            status, headers, body = self.request(
                'GET', '/api/v3/overview', headers=self.authenticated_headers())
        self.assertEqual(status, 200)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        report = json.loads(body)
        self.assertIsNone(report['device']['model'])
        self.assertEqual(report['cpu'], {'percent': None, 'cores': [],
                                        'frequency_mhz': None, 'temperature_c': None})
        self.assertTrue(all(value is None for value in report['memory'].values()))
        self.assertIsNone(report['power'])
        self.assertEqual(report['gemma_service'], 'unknown')
        self.assertTrue(all(service['state'] == 'unknown' for service in report['services']))
        # History is limited to the last 1440 input entries; malformed entries
        # are dropped, and only the four documented metrics survive.
        self.assertEqual(len(report['history']), 1439)
        self.assertEqual(report['history'][0]['time'], 2)
        self.assertEqual(report['history'][-1]['time'], 1440)
        self.assertEqual(set(report['history'][0]),
                         {'time', 'temperature', 'memory_percent', 'disk_free_bytes'})
        self.assertNotIn(b'private-test-', body)

    def test_v3_cpu_delta_excludes_guest_ticks(self):
        before = self.backend._v3_cpu_snapshot('cpu 1 2 3 40 4 1 1 1 99 99')
        after = self.backend._v3_cpu_snapshot('cpu 2 2 4 43 4 1 1 1 100 100')
        self.assertEqual(self.backend._v3_cpu_delta(before, after)['cpu'], 40.0)
        self.assertIsNone(self.backend._v3_cpu_delta({}, after)['cpu'])
        self.assertIsNone(self.backend._v3_cpu_delta(after, before)['cpu'])


if __name__ == '__main__':
    unittest.main()
