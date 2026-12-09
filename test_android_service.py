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
        if cmd==('getprop','ro.product.cpu.abi'): return 'arm64-v8a\n'
        if cmd==('cat','/proc/meminfo'): return 'MemTotal: 4096000 kB\nMemAvailable: 2048000 kB\n'
        if cmd[0]=='getprop' and cmd[1] in PROPERTIES.values(): return 'sample\n'
        if cmd==('pm','list','packages','-3'): return 'package:com.example.app\n'
        if cmd==('pm','list','packages','-3','--show-versioncode'): return 'package:com.example.app versionCode:42\n'
        if cmd in (('dumpsys','thermalservice'),('cat','/proc/net/dev'),('pm','list','packages','-3','-d')):
            return 'unsupported'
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

    def test_optional_battery_fields_from_existing_query(self):
        calls=[]
        def runner(*args):
            calls.append(args)
            if args[-2:]==('dumpsys','battery'):
                return 'level: 55\ncycle count: 42\nCharge counter: 3200000\nUSB powered: true\nAC powered: false\n'
            return self.runner(*args)
        report=inspect('adb',True,runner)
        self.assertEqual(report['battery_detail'],{'cycle_count':42,'charge_counter_uah':3200000,'usb_powered':True,'ac_powered':False})
        self.assertEqual(sum(a[-2:]==('dumpsys','battery') for a in calls),1)
    def test_ambiguous_or_simulated_battery_details_not_reported(self):
        from android_service import battery_detail
        self.assertEqual(battery_detail('cycle count: 1\ncycle count: 2\nUSB powered: maybe\nCharge counter: -1'),{})
        self.assertEqual(battery_detail('(UPDATES STOPPED)\ncycle count: 42'),{})
    def test_device_change_discards_optional_battery_detail(self):
        calls=[]
        def runner(*args):
            if args[-2:]==('dumpsys','battery'):
                calls.append(True); return 'level: 55\ncycle count: 42'
            if calls and args[1:]==('devices','-l'): return 'xyz device usb:2\n'
            return self.runner(*args)
        r=inspect('adb',True,runner)
        self.assertEqual(r['status'],'device_changed_or_failed');self.assertNotIn('battery_detail',r)

    def test_reported_performance_only(self):
        r = inspect('adb', True, self.runner)
        self.assertEqual(r['performance'], {'cpu_abi':'arm64-v8a','ram_total_bytes':4194304000,'ram_available_bytes':2097152000})

    def test_swap_from_existing_native_query(self):
        from android_service import parse_swap
        for raw in ('SwapTotal: 1 kB', 'SwapTotal: 1 kB\nSwapFree: 2 kB', 'SwapTotal: 1 kB\nSwapTotal: 2 kB\nSwapFree: 0 kB'):
            self.assertEqual(parse_swap(raw), {})
        self.assertEqual(parse_swap('SwapTotal: 0 kB\nSwapFree: 0 kB'), {'swap_total_bytes':0,'swap_free_bytes':0})
        def runner(*args):
            if args[-2:] == ('cat','/proc/meminfo'):
                return 'MemTotal: 4096 kB\nMemAvailable: 2048 kB\nSwapTotal: 1024 kB\nSwapFree: 512 kB'
            return self.runner(*args)
        self.assertEqual(inspect('adb',True,runner)['performance']['swap_free_bytes'],524288)

    def test_bad_memory_fails_closed(self):
        from android_service import parse_memory
        for text in ('MemAvailable: 1 kB','MemTotal: 2 kB\nMemAvailable: 3 kB','MemTotal: 1 kB\nMemTotal: 2 kB','MemTotal: 3 MB'):
            self.assertEqual(parse_memory(text), {})

    def test_performance_query_device_change_discards_report(self):
        switched=[]
        def runner(*args):
            if args[-2:]==('cat','/proc/meminfo'):
                switched.append(True)
            if switched and args[1:]==('devices','-l'):
                return 'other device usb:2\n'
            return self.runner(*args)
        r=inspect('adb',True,runner)
        self.assertEqual(r['status'],'device_changed_or_failed')
        self.assertNotIn('performance',r)

    def test_app_versions_match_exact_inventory(self):
        from android_service import parse_app_versions
        self.assertEqual(inspect('adb',True,self.runner)['app_versions'],{'com.example.app':42})
        for raw in ('package:com.other.app versionCode:2','package:com.example.app versionCode:-1','package:com.example.app versionCode:2\npackage:com.example.app versionCode:3',''):
            self.assertIsNone(parse_app_versions(raw,['com.example.app']))

    def test_extended_read_only_report(self):
        def runner(*args):
            command=args[4:]
            if command==('getprop','ro.product.manufacturer'): return 'samsung'
            if command==('getprop','ro.product.model'): return 'SM-A135U'
            if command==('getprop','ro.product.device'): return 'a13'
            if command==('getprop','ro.board.platform'): return 'example_board'
            if command==('dumpsys','thermalservice'): return 'IsStatusOverride: false\nThermal Status: 2\n'
            if command==('cat','/proc/net/dev'): return 'Inter-| Receive | Transmit\n face |bytes |bytes\n lo: 9 0 0 0 0 0 0 0 9 0 0 0 0 0 0 0\n wlan0: 100 0 0 0 0 0 0 0 200 0 0 0 0 0 0 0\n'
            if command==('pm','list','packages','-3','-d'): return 'package:com.example.app\n'
            return self.runner(*args)
        report=inspect('adb',True,runner)
        self.assertEqual(report['thermal_status'],2)
        self.assertEqual(report['network_counters'],{'rx_bytes':100,'tx_bytes':200,'interface_count':1})
        self.assertEqual(report['reported_disabled_apps'],['com.example.app'])
        self.assertEqual(report['samsung_profile'],{'product_device':'a13','board_platform':'example_board'})
        self.assertNotIn('wlan0',str(report))

    def test_extended_parsers_reject_ambiguous_output(self):
        from android_service import parse_network,parse_thermal,parse_disabled
        for v in ['Thermal Status: 8','Thermal Status: 1\nThermal Status: 2','IsStatusOverride: true\nThermal Status: 0']:
            self.assertIsNone(parse_thermal(v))
        self.assertIsNone(parse_network('permission denied'))
        self.assertIsNone(parse_network('Receive Transmit\nbytes\nwlan0: 1 2'))
        self.assertIsNone(parse_disabled('package:com.other.app',['com.example.app']))
        self.assertIsNone(parse_disabled('package:com.example.app\npackage:com.example.app',['com.example.app']))

    def test_disconnect_during_extra_queries_discards_all(self):
        switched=[]
        def runner(*args):
            if args[-2:]==('dumpsys','thermalservice'):
                switched.append(True); return 'Thermal Status: 1'
            if switched and args[1:]==('devices','-l'): return 'other device usb:2\n'
            return self.runner(*args)
        report=inspect('adb',True,runner)
        self.assertEqual(report['status'],'device_changed_or_failed')
        for key in ('thermal_status','network_counters','reported_disabled_apps','samsung_profile','performance','app_versions'):
            self.assertNotIn(key,report)

if __name__=='__main__': unittest.main()
