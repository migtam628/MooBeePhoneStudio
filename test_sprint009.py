import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cases import Cases
from studio import History
from test_cases import report
from windows_support import inspect_signature
from windows_acl import prepare_private_directory


class Sprint009(unittest.TestCase):
    def test_default_windows_storage_stays_session_only(self):
        with patch('studio.os.name', 'nt'), patch('studio.Path'):
            self.assertTrue(History().session_only)

    def test_no_lab_on_non_windows(self):
        if os.name != 'nt':
            with self.assertRaises(ValueError): History('private', windows_acl_lab=True)
            with self.assertRaises(OSError): prepare_private_directory('private')

    @unittest.skipUnless(os.name == 'nt', 'Native Windows ACL test')
    def test_acl_lab_persistence_and_unsafe_entry_rejection(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / 'lab'
            a = Cases(target, windows_acl_lab=True)
            try: key = a.create(report())
            finally: a.close()
            b = Cases(target, windows_acl_lab=True)
            try:
                self.assertEqual(b.list()[0]['id'], key)
                self.assertNotIn('PRIVATE', str(b.list()))
                (target / 'unexpected.txt').write_text('fixture')
                with self.assertRaises(PermissionError): b.list()
                (target / 'unexpected.txt').unlink()
                b.change(key, 'delete')
                self.assertEqual(b.list(), [])
            finally: b.close()

    @unittest.skipUnless(os.name == 'nt', 'Native Windows ACL test')
    def test_acl_lab_rejects_existing_inherited_directory(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'lab'; path.mkdir()
            with self.assertRaises(PermissionError): Cases(path, windows_acl_lab=True).list()
            self.assertFalse((path/'history.sqlite3').exists())

    def test_publisher_pin_requires_valid_status_and_exact_reference(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'test.exe'; p.write_bytes(b'fixture')
            with patch('windows_support.os', wraps=os) as fake:
                fake.name = 'nt'; fake.environ = {**os.environ, 'SystemRoot': d}
                for status, fingerprint, expected, matched in [('Valid','a'*64,'a'*64,True),('Valid','a'*64,'b'*64,False),('NotTrusted','a'*64,'a'*64,False),('Valid','invalid','a'*64,False),('Valid','a'*64,None,None)]:
                    payload=json.dumps({'status':status,'signer':'CN=Example','certificate_sha256':fingerprint})
                    with patch('windows_support.subprocess.run', return_value=subprocess.CompletedProcess([],0,payload,'')):
                        r=inspect_signature(p,expected)
                    self.assertEqual(r['reference_match'],matched)
                    self.assertFalse(r['oem_identity_verified']); self.assertFalse(r['installed'])
                with self.assertRaises(ValueError): inspect_signature(p,'bad')

    def test_acl_failure_prevents_database_open(self):
        with tempfile.TemporaryDirectory() as d:
            h=History(Path(d)/'lab'); h.windows_acl_lab=True; h.session_only=False
            with patch('windows_acl.prepare_private_directory',side_effect=PermissionError('bad ACL')),patch('studio.sqlite3.connect') as conn:
                with self.assertRaises(PermissionError): h.recent()
                conn.assert_not_called()

if __name__ == '__main__': unittest.main()
