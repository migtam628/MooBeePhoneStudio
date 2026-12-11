import unittest
from app import scan_summary

class SummaryTests(unittest.TestCase):
    def test_empty_success(self):
        r = dict(usb=[], adb=[{}], usb_status='ok', adb_status='ok')
        s = scan_summary(r, 'en')
        self.assertIn('0 vendor matches', s)
        self.assertIn('1 records', s)
        self.assertIn('does not prove', s)
    def test_spanish(self):
        r = dict(usb=[], adb=[], usb_status='ok', adb_status='ok')
        self.assertIn('Inventario filtrado vacío', scan_summary(r, 'es'))
    def test_unavailable(self):
        r = dict(usb=[], adb=[], usb_status='unavailable', adb_status='missing')
        s = scan_summary(r, 'en')
        self.assertIn('Unavailable', s)
        self.assertNotIn('Filtered inventory empty', s)
    def test_nonempty(self):
        r = dict(usb=[{}], adb=[], usb_status='ok', adb_status='ok')
        s = scan_summary(r, 'en')
        self.assertIn('1 vendor matches', s)
        self.assertNotIn('Filtered inventory empty', s)
