import unittest
from android_service import inspect, PROPERTIES

USB='List of devices attached\nabc device usb:1 model:Phone\n'

class ServiceTests(unittest.TestCase):
    def runner(self, *args):
        if args[1:] == ('devices','-l'): return USB
        self.assertEqual(args[1:4], ('-s','abc','shell'))
        cmd=args[4:]
        if cmd == ('dumpsys','battery'): return 'level: 100\nhealth: 2\n'
        if cmd == ('df','-k','/data'): return 'vol 1000 400 600 40% /data\n'
        if cmd[0]=='getprop' and cmd[1] in PROPERTIES.values(): return 'sample\n'
        if cmd==('pm','list','packages','-3'): return 'package:com.example.app\n'
        self.fail('Unexpected command')
    def test_complete(self):
        r=inspect('adb',True,self.runner)
        self.assertEqual(r['status'],'ok'); self.assertEqual(r['apps'],['com.example.app'])
        self.assertEqual(r['health']['storage']['total_bytes'],1024000)
        self.assertNotIn('abc',str(r)); self.assertFalse(r['device_modified'])
    def test_no_consent(self):
        self.assertEqual(inspect('adb',False,lambda *a:self.fail('invoked'))['status'],'normal_unlocked_authorization_required')
    def test_reject_non_normal(self):
        for listing in ('abc sideload usb:1\n','abc unauthorized usb:1\n','abc offline usb:1\n','abc device model:Phone\n',USB+'xyz device usb:2\n'):
            calls=[]
            def runner(*a): calls.append(a); return listing
            self.assertEqual(inspect('adb',True,runner)['status'],'authorized_usb_connection_required'); self.assertEqual(len(calls),1)
    def test_change_discards(self):
        calls=[]
        def runner(*a):
            calls.append(a)
            return USB if len(calls)==1 else 'xyz device usb:2\n'
        r=inspect('adb',True,runner)
        self.assertEqual(r['status'],'device_changed_or_failed'); self.assertIsNone(r['health']); self.assertTrue(all(x[1:]==('devices','-l') for x in calls))
    def test_bad_app_output(self):
        def runner(*a): return 'unexpected line' if a[-3:]==('list','packages','-3') else self.runner(*a)
        r=inspect('adb',True,runner); self.assertEqual(r['status'],'partial'); self.assertIsNone(r['apps'])
    def test_missing_adb(self):
        self.assertEqual(inspect(None,True)['status'],'adb_not_installed')

if __name__=='__main__': unittest.main()
