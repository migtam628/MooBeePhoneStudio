import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio import History
from windows_acl import prepare_private_directory, failure_stage

class Sprint012(unittest.TestCase):
    def test_storage_creation_delegated_to_acl_guard(self):
        with tempfile.TemporaryDirectory() as d:
            h = History(d); h.windows_acl_lab = True; h.session_only = False
            with patch('windows_acl.prepare_private_directory') as guard, patch('studio.sqlite3.connect') as connect:
                with self.assertRaises(PermissionError): h._connect()
                guard.assert_called_once_with(h.directory, create_database=True)
                connect.assert_not_called()
                self.assertFalse((Path(d)/'history.sqlite3').exists())

    def test_new_stage_codes(self):
        for stage in ('create_file_acl', 'create_file'):
            self.assertEqual(failure_stage('MPS_PRIVATE_FAIL:'+stage),stage)

    @unittest.skipUnless(os.name == 'nt', 'Native Windows ACL test')
    def test_create_only_and_reopen(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root)/'lab'
            prepare_private_directory(target, create_database=True)
            p = target/'history.sqlite3'
            self.assertTrue(p.is_file()); self.assertEqual(p.stat().st_size,0)
            p.write_bytes(b'fixture')
            prepare_private_directory(target, create_database=True)
            self.assertEqual(p.read_bytes(),b'fixture')

if __name__ == '__main__': unittest.main()
