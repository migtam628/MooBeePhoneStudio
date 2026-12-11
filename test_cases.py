import tempfile
import unittest
from pathlib import Path
from cases import Cases


def report():
    return dict(authorization_attested=True, frp_status='not_determined', frp_removed=False, device_modified=False, usb_status='ok', adb_status='ok', usb=[{'serial':'PRIVATE'}], adb=[{'state':'sideload','model':'PRIVATE'}])


class CaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Cases(Path(self.tmp.name) / 'private')

    def test_lifecycle(self):
        key = self.store.create(report())
        row = self.store.list()[0]
        self.assertEqual(row['status'], 'open')
        self.assertEqual(row['evidence']['states'], ['sideload'])
        self.assertNotIn('PRIVATE', str(row))
        self.store.change(key, 'close')
        self.assertEqual(self.store.list()[0]['status'], 'closed')
        self.store.change(key, 'delete')
        self.assertEqual(self.store.list(), [])

    def test_reject_unauthorized(self):
        with self.assertRaises(ValueError):
            self.store.create({**report(), 'authorization_attested':False})
        self.assertEqual(self.store.list(), [])

    def test_reject_removal_claim(self):
        with self.assertRaises(ValueError):
            self.store.create({**report(), 'frp_removed':True})

    def test_unknown_case(self):
        with self.assertRaises(ValueError):
            self.store.change('missing', 'close')
