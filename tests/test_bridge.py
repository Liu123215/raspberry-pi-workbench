"""Exercise update policy without running system tools."""
import importlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from isolated_app import isolated_app

class BridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        fixture = isolated_app(Path(cls.temp.name))
        fixture.__enter__()
        cls.addClassCleanup(fixture.__exit__, None, None, None)
        cls.u = importlib.import_module('update_service')
        cls.extra = importlib.import_module('workbench_extra')

    def test_bridge_state_paths_stay_in_temporary_home(self):
        home = Path(self.temp.name)
        self.assertEqual(self.u.DATA, home / '.local/share/pi-workbench')
        self.assertTrue(all(home in path.parents
                            for path in self.extra.ROOTS.values()))

    def test_helper(self):
        u = self.u
        with patch.object(u.Path, 'is_file', return_value=True):
            for args, op in [(['update'], 'refresh'), (['-s','upgrade'], 'preview'), (['upgrade'], 'upgrade')]:
                self.assertEqual(u._workbench_apt(args), ['sudo','-n','/usr/local/libexec/pi-workbench-system',op])
        with patch.object(u.Path, 'is_file', return_value=False):
            self.assertEqual(u._workbench_apt(['apt-get','update']), ['apt-get','update'])

    def test_checkout(self):
        u = self.u
        with patch.object(u.Path,'exists',return_value=True), patch.object(u.shutil,'which',return_value='/usr/bin/git'):
            for result in [[(0,'maintenance/test')],[(1,'')],[(0,'main'),(0,' M backend.py')]]:
                with patch.object(u,'_run',side_effect=result),patch.object(u,'_download') as download:
                    with self.assertRaises(RuntimeError):u._workbench('install')
                    download.assert_not_called()
            with patch.object(u,'_run',side_effect=[(0,'main'),(0,'')]):
                u._protect_checkout()

    def test_power(self):
        extra = self.extra
        with patch.object(extra,'check_camera'), patch.object(extra.Path,'is_file',return_value=True), patch.object(extra.subprocess,'run') as run:
            run.return_value.returncode=0
            with self.assertRaises(ValueError):extra.power({'action':'invalid'}, {})
            with self.assertRaises(ValueError):extra.power({'action':'poweroff'}, {'system':{'state':'running'}})
            run.assert_not_called()
            extra.power({'action':'reboot'}, {})
            self.assertEqual(run.call_args.args[0],['sudo','-n','/usr/local/libexec/pi-workbench-system','reboot'])
