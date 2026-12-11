import unittest
import subprocess
from moobee_android_health import inspect, parse_battery, parse_storage, storage_result

class HealthTests(unittest.TestCase):
    def test_no_consent(self):
        self.assertEqual(inspect('adb',False,lambda *a: self.fail('ADB invoked'))['status'],'normal_unlocked_authorization_required')
    def test_no_adb(self):
        self.assertEqual(inspect(None,True)['status'],'adb_not_installed')
    def test_reject_unapproved_states(self):
        for state in ['unauthorized','offline','sideload','recovery']:
            calls=[]
            def run(*a):
                calls.append(a)
                return f'List of devices attached\nabc {state} usb:1\n'
            self.assertEqual(inspect('adb',True,run)['status'],'authorized_usb_connection_required')
            self.assertEqual(len(calls),1)
    def test_reject_network(self):
        self.assertEqual(inspect('adb',True,lambda *a:'10.0.0.1:5555 device model:phone\n')['status'],'authorized_usb_connection_required')
    def test_reject_multiple(self):
        self.assertEqual(inspect('adb',True,lambda *a:'a device usb:1\nb device usb:2\n')['status'],'ambiguous_inventory')
    def test_success(self):
        expected={('adb','devices','-l'):'List of devices attached\nabc device usb:1 model:Phone\n',('adb','-s','abc','shell','dumpsys','battery'):'level: 80\ntemperature: 285\nvoltage: 4200\nhealth: 2\n',('adb','-s','abc','shell','df','-k','/data'):'Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/block/x 1000 600 400 60% /data\n'}
        r=inspect('adb',True,lambda *a:expected[a]); self.assertEqual(r['status'],'ok'); self.assertEqual(r['battery']['temperature_c'],28.5); self.assertEqual(r['storage']['available_bytes'],409600); self.assertFalse(r['device_modified'])
    def test_invalid_output(self):
        self.assertIsNone(parse_battery('level: 999')['level_percent']);self.assertIsNone(parse_storage('x 1 3 4 90% /data'))
    def test_timeout(self):
        def run(*a): raise subprocess.TimeoutExpired(a,10)
        self.assertEqual(inspect('adb',True,run)['status'],'diagnostic_failed')

class StorageRegressionTests(unittest.TestCase):
    def test_wrapped_row(self):
        r,status=storage_result('Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/block/long-name\n  1000 600 400 60% /data\n')
        self.assertEqual(status,'ok'); self.assertEqual(r['total_bytes'],1024000)
    def test_missing_mount(self):
        self.assertEqual(storage_result('x 1000 600 400 60% /')[1],'data_mount_not_reported')
    def test_invalid_format(self):
        self.assertEqual(storage_result('x 1 3 4 90% /data')[1],'unexpected_data_format')
    def test_ambiguous_rows(self):
        self.assertEqual(storage_result('x 1000 600 400 60% /data\ny 1000 600 400 60% /data')[1],'ambiguous_data_mount')
    def test_storage_timeout_preserves_battery(self):
        def runner(*args):
            if args[1]=='devices': return 'List of devices attached\nabc device usb:1\n'
            if args[-1]=='battery': return 'level: 98\ntemperature: 254\nvoltage: 4171\nhealth: 2\nstatus: 2\n'
            raise subprocess.TimeoutExpired(args,10)
        r=inspect('adb',True,runner)
        self.assertEqual(r['status'],'partial'); self.assertEqual(r['battery']['level_percent'],98); self.assertEqual(r['storage_status'],'query_timeout')
    def test_storage_command_failure(self):
        def runner(*args):
            if args[1]=='devices': return 'List of devices attached\nabc device usb:1\n'
            if args[-1]=='battery': return 'level: 98\n'
            raise subprocess.CalledProcessError(1,args)
        r=inspect('adb',True,runner)
        self.assertEqual(r['status'],'partial'); self.assertEqual(r['storage_status'],'query_failed')

class SamsungMountRegressionTests(unittest.TestCase):
    # Direct-query fixture from technician output. Full-summary KiB row is
    # reconstructed from the supplied exact counters, not a live capture.
    direct = ('Filesystem 1K-blocks Used Available Use% Mounted on\n'
              'volume 22185964 5811848 16243044 27% /storage/emulated/0/Android/obb\n')
    full = ('Filesystem 1K-blocks Used Available Use% Mounted on\n'
            'system 4400000 4390000 10000 100% /\n'
            'volume 22185964 5811848 16243044 27% /data\n'
            'shared 22185964 5811868 16243024 27% /storage/emulated\n')

    def check(self, full):
        calls=[]
        def runner(*args):
            calls.append(args)
            if args[1]=='devices': return 'List of devices attached\nabc device usb:1\n'
            if args[-1]=='battery': return 'level: 100\nhealth: 2\nstatus: 5\n'
            if args[-1]=='/data': return self.direct
            if args[-2:]==('df','-k'):
                if isinstance(full, Exception): raise full
                return full
            self.fail('Unexpected command')
        return inspect('adb',True,runner),calls

    def test_samsung_alias_fallback(self):
        r,calls=self.check(self.full)
        self.assertEqual(r['status'],'ok')
        self.assertEqual(r['storage_source'],'filesystem_summary_data_mount')
        self.assertEqual(r['storage']['total_bytes'],22185964*1024)
        self.assertEqual(r['storage']['used_bytes'],5811848*1024)
        self.assertEqual(r['storage']['available_bytes'],16243044*1024)
        self.assertEqual(calls[-1][-2:],('df','-k'))
        self.assertEqual(len(calls),4)
        self.assertFalse(r['device_modified'])

    def test_fallback_missing_exact_mount(self):
        r,_=self.check(self.direct)
        self.assertEqual(r['status'],'partial')
        self.assertEqual(r['storage_status'],'data_mount_not_reported')
        self.assertIsNone(r['storage'])
        self.assertIsNone(r['storage_source'])

    def test_fallback_ambiguous(self):
        r,_=self.check(self.full+'another 1000 600 400 60% /data\n')
        self.assertEqual(r['storage_status'],'ambiguous_data_mount')
        self.assertIsNone(r['storage'])

    def test_fallback_timeout(self):
        r,_=self.check(subprocess.TimeoutExpired('df',10))
        self.assertEqual(r['status'],'partial')
        self.assertEqual(r['storage_status'],'query_timeout')
        self.assertEqual(r['battery']['level_percent'],100)

if __name__=='__main__': unittest.main()
