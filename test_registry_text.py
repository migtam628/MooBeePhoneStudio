import unittest
from unittest.mock import patch
import engine

# Reconstructed, redacted fixture from technician's filtered registry output.
FIXTURE = '''  |   | +-o SM-A135U@00117000  <class IOUSBHostDevice, id 0x10001c366, registered, matched, active>
  |   |     {
  |   |       "idProduct" = 53249
  |   |       "USB Product Name" = "SM-A135U"
  |   |       "USB Vendor Name" = "samsung"
  |   |       "idVendor" = 6353
  |   |       "USB Serial Number" = "PRIVATE"
  |   |     }
  |   +-o Dock@00120000 <class IOUSBHostDevice, id 0x10001c367>
  |     {
  |       "USB Vendor Name" = "DisplayLink"
  |       "idVendor" = 6121
  |       "idProduct" = 17159
  |     }
'''
EXPECTED = {'manufacturer':'Google','vid':'18d1','pid':'d001','driver_health':'unknown','descriptor_vendor':'Samsung'}
class RegistryTextTests(unittest.TestCase):
    def test_technician_fixture(self):
        self.assertEqual(engine.mac_registry_text_usb(FIXTURE),[EXPECTED])
    def test_plist_descriptor(self):
        self.assertEqual(engine.mac_registry_usb([{'idVendor':6353,'idProduct':53249,'USB Vendor Name':'samsung'}]),[EXPECTED])
    def test_no_cross_node_join(self):
        raw='''+-o A <class IOUSBHostDevice, id 1>
  {
    "idVendor" = 6353
  }
+-o B <class IOUSBHostDevice, id 2>
  {
    "idProduct" = 53249
  }
'''
        self.assertEqual(engine.mac_registry_text_usb(raw),[])
    def test_unknown_descriptor_not_exported(self):
        result=engine.registry_record(6353,53249,'PRIVATE')
        self.assertNotIn('descriptor_vendor',result)
    @patch('engine.run',side_effect=['invalid',FIXTURE])
    def test_text_fallback(self,run):
        self.assertEqual(engine.mac_usb_scan(),([EXPECTED],'ok'))
        self.assertEqual(run.call_count,2)
    def test_invalid_values(self):
        self.assertEqual(engine.mac_registry_text_usb(FIXTURE.replace('53249','65536')),[])
