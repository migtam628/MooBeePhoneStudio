import unittest, tempfile, json, plistlib
from pathlib import Path
from unittest.mock import patch
import engine
class Tests(unittest.TestCase):
    def test_linux(self):
        with tempfile.TemporaryDirectory() as p:
            d=Path(p)/'1-1';d.mkdir();(d/'idVendor').write_text('04e8');(d/'idProduct').write_text('1234')
            self.assertEqual(engine.linux_usb(Path(p))[0]['manufacturer'],'Samsung')
    def test_mac(self):
        data={'SPUSBDataType':[{'_items':[{'vendor_id':'0x18d1 (Google)','product_id':'0x1234','serial_num':'SECRET'}]}]}
        self.assertEqual(engine.mac_usb(data),[engine.record('18d1','1234')])
    def test_windows(self):
        data=[{'InstanceId':r'USB\VID_04E8&PID_1234\SECRET','Status':'Error'},{'InstanceId':r'USB\VID_04E8&PID_1234&MI_00\SECRET','Status':'OK'}]
        self.assertEqual(engine.windows_usb(data),[engine.record('04e8','1234','error')])
    def test_unknown(self): self.assertIsNone(engine.record('ffff','1234'))
    def test_parser(self):
        d=engine.parse_devices('List of devices attached\na device model:SM_A135F\nb unauthorized\nc no permissions\nd offline')
        self.assertEqual([x['state'] for x in d],['device','unauthorized','no permissions','offline'])
    @patch('engine.shutil.which',return_value=None)
    def test_no_adb(self,m): self.assertEqual(engine.adb_scan(),([], 'missing'))
    @patch('engine.shutil.which',return_value='/adb')
    @patch('engine.run',side_effect=['a unauthorized\nb offline'])
    def test_unauthorized_no_shell(self,r,w):
        d,s=engine.adb_scan(); self.assertEqual(len(d),2); self.assertEqual(r.call_count,1)
    @patch('engine.shutil.which',return_value='/adb')
    @patch('engine.run',side_effect=['a device model:SM_A135F','[ro.product.model]: [SM-A135F]\n[ro.build.version.release]: [13]\n[ro.serialno]: [SECRET]'])
    def test_authorized_props(self,r,w):
        d,s=engine.adb_scan();self.assertEqual(d[0]['android'],'13');self.assertNotIn('SECRET',json.dumps(d))
    @patch('engine.usb_scan',return_value=([], 'ok'))
    @patch('engine.adb_scan',return_value=([{'id':'SECRET','state':'unauthorized','model':''}],'ok'))
    def test_scan_privacy(self,a,u):
        d=engine.scan(); self.assertNotIn('SECRET',json.dumps(d));self.assertFalse(d['frp_removed']);self.assertEqual(d['frp_status'],'not_determined')
    def test_report_authorization(self):
        with self.assertRaises(PermissionError): engine.report({},'A13','unknown',False)
    def test_report(self):
        r=engine.report({'adb':[],'usb':[]},'A13','google_verification',True); self.assertFalse(r['device_modified']);self.assertEqual(r['frp_status'],'not_determined')
    @patch('engine.platform.system',return_value='Darwin')
    @patch('engine.run',return_value='invalid')
    def test_invalid_usb(self,r,s): self.assertEqual(engine.usb_scan(),([], 'unavailable'))
    def test_registry_nested_privacy(self):
        data=[{'IORegistryEntryChildren':[{'idVendor':0x04e8,'idProduct':0x1234,'USB Serial Number':'PRIVATE','IORegistryEntryName':'SM-A135U'},{'idVendor':0xffff,'idProduct':1}]}]
        self.assertEqual(engine.mac_registry_usb(data),[engine.record('04e8','1234')])
        self.assertNotIn('PRIVATE',json.dumps(engine.mac_registry_usb(data)))
    def test_registry_bad_descriptors(self):
        self.assertEqual(engine.mac_registry_usb([{'idVendor':True,'idProduct':1},{'idVendor':0x04e8,'idProduct':65536},{'idVendor':'1256','idProduct':1}]),[])
    @patch('engine.run')
    def test_registry_preferred(self,r):
        r.return_value=plistlib.dumps([{'idVendor':0x04e8,'idProduct':0x1234}]).decode()
        self.assertEqual(engine.mac_usb_scan(),([engine.record('04e8','1234')],'ok'))
        self.assertEqual(r.call_count,1)
        r.assert_called_once_with(['/usr/sbin/ioreg','-a','-l','-p','IOUSB','-w0'],15)
    @patch('engine.run')
    def test_registry_fallback(self,r):
        r.side_effect=['invalid',None,json.dumps({'SPUSBDataType':[{'vendor_id':'0x04e8','product_id':'0x1234'}]})]
        self.assertEqual(engine.mac_usb_scan(),([engine.record('04e8','1234')],'ok'))
    @patch('engine.run')
    def test_registry_empty(self,r):
        r.side_effect=[plistlib.dumps([]).decode(),None,None]
        self.assertEqual(engine.mac_usb_scan(),([], 'ok'))
    @patch('engine.run',side_effect=[None,None,'{}'])
    def test_registry_invalid_profiler(self,r):
        self.assertEqual(engine.mac_usb_scan(),([], 'unavailable'))
    @patch('engine.shutil.which',return_value='/adb')
    @patch('engine.run',return_value='example sideload usb:123 product:a13sq model:SM_A135U device:a13 transport_id:2')
    def test_sideload_read_only(self,r,w):
        d,s=engine.adb_scan()
        self.assertEqual(d[0]['state'],'sideload')
        self.assertEqual(d[0]['model'],'SM_A135U')
        self.assertNotIn('android',d[0])
        r.assert_called_once_with(['/adb','devices','-l'])
    def test_localization(self):
        import app
        self.assertEqual(len(app.TEXT['en']),len(app.TEXT['es'])); self.assertEqual(set(app.STATUS['en']),set(app.STATUS['es'])); self.assertEqual(len(engine.LINKS),13)
if __name__=='__main__': unittest.main()
