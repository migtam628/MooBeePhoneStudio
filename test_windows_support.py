import os
import tempfile
import unittest
from pathlib import Path
from cases import Cases
from studio import History
from test_cases import report
from windows_support import WindowsHotplug, inspect_signature


class WindowsSupportTests(unittest.TestCase):
    def test_session_cases_and_history_do_not_write(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'private'
            cases = Cases(target, session_only=True)
            history = History(target, session_only=True)
            try:
                key = cases.create(report())
                cases.change(key, 'close')
                self.assertEqual(cases.list()[0]['status'], 'closed')
                history.save(report(), True)
                self.assertEqual(len(history.recent()), 1)
                self.assertFalse(target.exists())
                cases.close(); history.close()
                self.assertEqual(cases.list(), [])
                self.assertEqual(history.recent(), [])
            finally:
                cases.close(); history.close()

    def test_event_coalesces_without_payload(self):
        watcher = WindowsHotplug()
        try:
            actual = watcher.active
            watcher.active = True
            watcher.notify(None, None, 2, None, 0)
            self.assertFalse(watcher.drain())
            for action in (0, 1):
                watcher.notify(None, None, action, None, 0)
            self.assertTrue(watcher.drain())
            self.assertFalse(watcher.drain())
            watcher.active = actual
        finally:
            watcher.close()

    @unittest.skipUnless(os.name == 'nt', 'Windows native registration required')
    def test_native_registration_and_default_session_policy(self):
        watcher = WindowsHotplug()
        try:
            self.assertTrue(watcher.available)
        finally:
            watcher.close()
        self.assertFalse(watcher.available)
        self.assertTrue(History().session_only)
        self.assertTrue(Cases().history.session_only)

    @unittest.skipUnless(os.name == 'nt', 'Windows Authenticode required')
    def test_unsigned_package(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'unsigned.exe'
            path.write_bytes(b'not an executable')
            result = inspect_signature(path)
            self.assertNotEqual(result['status'], 'Valid')
            self.assertFalse(result['installed'])
            self.assertFalse(result['oem_identity_verified'])
