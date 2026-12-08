"""Fail-closed storage diagnostics; no changes to existing ACL requirements."""
import tempfile
import unittest
from unittest.mock import patch
from studio import History
from windows_acl import failure_stage

class Sprint029(unittest.TestCase):
    def test_sidecar_failure_codes(self):
        for kind in ('journal', 'wal', 'shm'):
            for reason in ('owner','rule_count','principal','rights'):
                stage = f'{kind}_{reason}'
                self.assertEqual(failure_stage('MPS_PRIVATE_FAIL:'+stage), stage)
        self.assertEqual(failure_stage('MPS_PRIVATE_FAIL:arbitrary'), 'subprocess')

    def test_ownership_failure_prevents_sqlite_open(self):
        with tempfile.TemporaryDirectory() as d:
            h = History(d)
            h.windows_acl_lab = True
            h.session_only = False
            with patch('windows_acl.prepare_private_directory', side_effect=PermissionError('journal_owner')), patch('studio.sqlite3.connect') as connect:
                with self.assertRaisesRegex(PermissionError,'journal_owner'):
                    h._connect()
                connect.assert_not_called()
