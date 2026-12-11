import contextlib
import io
import json
import unittest
from collections import Counter
from physical_usb_check import assess, main, snapshot


class PhysicalUsbCheckTests(unittest.TestCase):
    def test_consistent_cycle(self):
        a = Counter({('1234', '0001'): 1, ('1234', '0002'): 1})
        b = Counter({('1234', '0001'): 1})
        r = assess(a, b, a)
        self.assertEqual(r['outcome'], 'consistent_cable_cycle')
        self.assertFalse(r['device_identity_verified'])
        self.assertFalse(r['recovery_verified'])
        self.assertEqual(r['counts'], [2, 1, 2])

    def test_ambiguous_substitution(self):
        a = Counter({('1234', '0001'): 1})
        b = Counter({('1234', '0002'): 1})
        self.assertEqual(assess(a, b, a)['outcome'], 'ambiguous_change')

    def test_unavailable_not_empty(self):
        self.assertIsNone(snapshot(lambda: ([], 'unavailable')))
        self.assertEqual(assess(Counter(), None, Counter())['outcome'], 'inventory_unavailable')
        self.assertEqual(assess(*[Counter()] * 3)['outcome'], 'no_observed_change')

    def test_sanitized_snapshot(self):
        r = snapshot(lambda: ([{'vid': '1234', 'pid': 'abcd', 'serial': 'private'}], 'ok'))
        self.assertEqual(r, Counter({('1234', 'abcd'): 1}))
        self.assertIsNone(snapshot(lambda: ([{'vid': 'bad', 'pid': 'abcd'}], 'ok')))

    def test_authorization_before_scan(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([], scan=lambda: self.fail('unauthorized scan'), prompt=lambda: None)

    def test_cli_bilingual_and_no_identifier_export(self):
        rows = [{'vid': '1234', 'pid': 'abcd', 'serial': 'private'}]
        scans = iter([(rows, 'ok'), ([], 'ok'), (rows, 'ok')])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(['--authorized', '--lang', 'es'], scan=lambda: next(scans), prompt=lambda: '')
        self.assertEqual(code, 0)
        self.assertIn('Desconecte', err.getvalue())
        self.assertNotIn('1234', out.getvalue())
        self.assertNotIn('private', out.getvalue())
        self.assertFalse(json.loads(out.getvalue())['adb_used'])

    def test_cancel(self):
        def cancel():
            raise EOFError
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(['--authorized'], scan=lambda: self.fail('cancelled scan'), prompt=cancel)
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out.getvalue())['outcome'], 'cancelled')
