import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import interface_inventory as i
import hardware_inventory as h

class Interfaces(unittest.TestCase):
    def test_cached_aggregate(self):
        raw = plistlib.dumps([{'bInterfaceClass': 6, 'private': 'secret'},
                              {'bInterfaceClass': 255}, {'IORegistryEntryChildren': [{'bInterfaceClass': 6}]}]).decode()
        with patch.object(i, 'run', return_value=raw) as run:
            value = i.collect('Darwin', True)
            self.assertEqual(value, i.result('host_metadata','macos_host_registry',2))
            self.assertNotIn('secret', str(value))
            run.assert_called_once()
    def test_malformed(self):
        for raw in [None, 'bad', '<?xml version="1.0"?><plist><array><dict>', plistlib.dumps([{'bInterfaceClass': '6'}]).decode()]:
            self.assertIsNone(i.mac_count(raw))
    def test_no_authorized_normal_access_no_query(self):
        with patch.object(i,'run') as run, patch.object(i,'linux_count') as linux:
            for os in ('Darwin','Linux','Windows'):
                self.assertEqual(i.collect(os)['status'], 'not_requested')
            run.assert_not_called();linux.assert_not_called()
    def test_linux(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for n,v in enumerate(('06','ff','06')):
                p=root/str(n);p.mkdir();(p/'bInterfaceClass').write_text(v)
            self.assertEqual(i.linux_count(root),2)
            (root/'0'/'bInterfaceClass').write_text('oops')
            self.assertIsNone(i.linux_count(root))
    def test_integration_gate(self):
        with patch.object(h,'usb_scan',return_value=([], 'ok')), patch.object(h,'portable_inventory',return_value=h.portable('unsupported','test')), patch.object(h,'adb_inventory',return_value=([{'state':'device','model':'SM_A135U'}],'ok')), patch.object(i,'collect',return_value=i.result('not_requested','none')) as adapter:
            h.collect(True,'unknown');self.assertFalse(adapter.call_args.args[1])
            h.collect(True,'normal_unlocked');self.assertTrue(adapter.call_args.args[1])
            self.assertIn('Interfaces de imagen',h.summary_text(h.collect(True),'es'))
    def test_windows_unsupported(self):
        self.assertEqual(i.collect('Windows',True),i.result('unsupported','none'))
