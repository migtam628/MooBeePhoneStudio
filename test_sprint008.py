import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from mac_hotplug import MacHotplug
from windows_support import inspect_signature


class Sprint008Tests(unittest.TestCase):
    def test_mac_unavailable_or_native_registration(self):
        watcher = MacHotplug()
        try:
            if sys.platform == 'darwin':
                self.assertTrue(watcher.ready.wait(5))
                self.assertTrue(watcher.available)
            else:
                self.assertFalse(watcher.available)
            watcher.close()
            self.assertFalse(watcher.available)
        finally:
            watcher.close()

    def test_mac_event_coalescing(self):
        with patch('mac_hotplug.sys.platform', 'linux'):
            watcher = MacHotplug()
        watcher.active = True
        watcher.changed.set()
        self.assertTrue(watcher.drain())
        self.assertFalse(watcher.drain())
        watcher.close()
        self.assertFalse(watcher.drain())

    def test_signature_errors_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'test.exe'
            p.write_bytes(b'not a package')
            # Patch only the OS name used by the module; avoid changing pathlib semantics.
            with patch('windows_support.Path', side_effect=Path), patch('windows_support.os', wraps=os) as fake:
                fake.name = 'nt'
                fake.environ = {**os.environ, 'SystemRoot': d}
                for error in (subprocess.CalledProcessError(1, ['powershell']), subprocess.TimeoutExpired('powershell',30), OSError('unavailable')):
                    with patch('windows_support.subprocess.run', side_effect=error):
                        result = inspect_signature(p)
                        self.assertEqual(result, {'status':'Unverified','signer':None,'certificate_sha256':None,'reference_match':None,'oem_identity_verified':False,'installed':False})
                for payload in ('[]','not JSON','{"status":"fake","signer":"fake"}'):
                    with patch('windows_support.subprocess.run', return_value=subprocess.CompletedProcess([],0,payload,'')):
                        self.assertEqual(inspect_signature(p)['status'], 'Unverified')
                        self.assertIsNone(inspect_signature(p)['signer'])

    def test_signature_valid_does_not_certify_oem(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'test.exe'
            p.write_bytes(b'fixture')
            with patch('windows_support.os', wraps=os) as fake:
                fake.name = 'nt'
                fake.environ = {**os.environ, 'SystemRoot': d}
                output = '{"status":"Valid","signer":"CN=Example"}'
                with patch('windows_support.subprocess.run', return_value=subprocess.CompletedProcess([],0,output,'')):
                    result = inspect_signature(p)
            self.assertEqual(result['status'], 'Valid')
            self.assertEqual(result['signer'], 'CN=Example')
            self.assertFalse(result['oem_identity_verified'])
            self.assertFalse(result['installed'])
