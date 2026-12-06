import os
import tempfile
import unittest
from pathlib import Path
from studio import History, inventory, summary


def sample():
    return {'usb_status': 'ok', 'adb_status': 'ok',
            'usb': [{'manufacturer': 'Google', 'descriptor_vendor': 'Samsung', 'vid': '18d1', 'pid': 'd001'}],
            'adb': [{'model': 'SM_A135U', 'state': 'sideload', 'id': 'PRIVATE'}]}


class StudioTests(unittest.TestCase):
    def test_descriptor_preferred(self):
        self.assertEqual(inventory(sample())[0], ('USB', 'Samsung', '18d1:d001', 'unknown', 'descriptor'))

    def test_no_assumed_pairing(self):
        self.assertEqual(len(inventory(sample())), 2)
        self.assertEqual(inventory(sample())[1][1], 'unknown')

    def test_no_serial_export(self):
        self.assertNotIn('PRIVATE', str(inventory(sample())))
        self.assertNotIn('PRIVATE', str(summary(sample())))
        self.assertNotIn('SM_A135U', str(summary(sample())))

    def test_untrusted_states(self):
        r = sample(); r['adb'][0]['state'] = 'PRIVATE'
        self.assertEqual(summary(r)['states'], [])

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            h = History(Path(d) / 'history')
            h.save(sample(), True)
            self.assertEqual(h.recent()[0][1], summary(sample()))
            h.clear()
            self.assertEqual(h.recent(), [])

    def test_no_unauthorized_history(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history'
            with self.assertRaises(PermissionError): History(path).save(sample(), False)
            self.assertFalse(path.exists())

    def test_bounded_history(self):
        with tempfile.TemporaryDirectory() as d:
            h = History(Path(d) / 'history')
            for _ in range(102): h.save(sample(), True)
            self.assertEqual(len(h.recent()), 100)

    @unittest.skipIf(os.name == "nt", "Windows storage is session-only")
    def test_reject_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d); target = base / 'target'; target.mkdir()
            link = base / 'link'
            try: link.symlink_to(target, target_is_directory=True)
            except OSError: self.skipTest('symlink unavailable')
            with self.assertRaises(OSError): History(link).recent()
