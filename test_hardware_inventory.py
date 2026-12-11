import unittest
from unittest.mock import patch
import json
import hardware_inventory as h


class HardwareInventoryTests(unittest.TestCase):
    def test_udev_classification(self):
        raw = ('P: /private/one\nE: SUBSYSTEM=usb\nE: DEVTYPE=usb_device\nE: ID_MTP_DEVICE=1\n'
               'E: ID_SERIAL=private\n\nP: /private/two\nE: SUBSYSTEM=usb\nE: DEVTYPE=usb_device\n'
               '\nP: /private/interface\nE: SUBSYSTEM=usb\nE: DEVTYPE=usb_interface\nE: ID_MTP_DEVICE=1\n')
        self.assertEqual(h.linux_mtp_count(raw), 1)
        self.assertIsNone(h.linux_mtp_count('unrecognized output'))
        self.assertEqual(h.linux_mtp_count('E: SUBSYSTEM=usb\nE: DEVTYPE=usb_device\n'), 0)

    @patch('hardware_inventory.run', return_value='0\n')
    @patch('hardware_inventory.shutil.which', return_value='powershell.exe')
    def test_windows_wpd_is_not_mtp_proof(self, which, run):
        result = h.portable_inventory('Windows')
        self.assertEqual(result['source'], 'windows_wpd')
        self.assertEqual(result['count'], 0)
        self.assertFalse(result['mtp_session_verified'])
        self.assertIn('Get-PnpDevice -PresentOnly', run.call_args.args[0][-1])
        run.return_value = 'unexpected'
        self.assertIsNone(h.portable_inventory('Windows')['count'])

    @patch('hardware_inventory.run')
    def test_mac_does_not_open_devices(self, run):
        run.return_value = json.dumps({'SPUSBDataType': [{'_name':'USB bus', '_items':[
            {'_name':'Example MTP', 'vendor_id':'0x1234', 'product_id':'0x5678', 'serial_num':'secret'},
            {'_name':'Other device', 'vendor_id':'0x1234', 'product_id':'0x1234'},
        ]}]})
        result = h.portable_inventory('Darwin')
        self.assertEqual(result['status'], 'label_hints')
        self.assertEqual(result['count'], 1)
        self.assertFalse(result['mtp_session_verified'])
        self.assertNotIn('secret', json.dumps(result))
        run.assert_called_once_with(['/usr/sbin/system_profiler', '-json', 'SPUSBDataType'], 30)
        run.return_value = None
        self.assertEqual(h.portable_inventory('Darwin')['status'], 'unavailable')

    def test_mac_label_parser_rejects_malformed(self):
        for raw in ('not json', '{}', '{"SPUSBDataType":{}}', '{"SPUSBDataType":[null]}',
                    '{"SPUSBDataType":[{"_items":3}]}'):
            self.assertIsNone(h.mac_mtp_label_count(raw))
        self.assertEqual(h.mac_mtp_label_count('{"SPUSBDataType":[]}'), 0)
        self.assertEqual(h.mac_mtp_label_count('{"SPUSBDataType":[{"_name":"MTP bus"}]}'), 0)

    @patch('hardware_inventory.portable_inventory', return_value=h.portable('label_hints','test',0))
    @patch('hardware_inventory.usb_scan', return_value=([], 'ok'))
    @patch('hardware_inventory.adb_inventory', return_value=([], 'ok'))
    def test_empty_normal_listing_and_bilingual_summary(self, adb, usb, portable):
        result = h.collect(True, 'normal_unlocked')
        self.assertEqual(result['android']['connection'], 'no_recognized_device')
        self.assertIn('No recognized device', h.summary_text(result))
        self.assertIn('Sin dispositivo reconocido', h.summary_text(result, 'es'))
        self.assertIn('no verifican una sesión MTP', h.summary_text(result, 'es'))

    @patch('hardware_inventory.run', return_value='List of devices attached\nprivate device model:SM_A135U\n')
    @patch('hardware_inventory.shutil.which', return_value='adb')
    def test_adb_listing_only(self, which, run):
        rows, status = h.adb_inventory()
        self.assertEqual(status, 'ok')
        self.assertEqual(rows[0]['model'], 'SM_A135U')
        run.assert_called_once_with(['adb','devices','-l'], 15)
        run.return_value = 'unexpected'
        self.assertEqual(h.adb_inventory(), ([], 'unavailable'))

    @patch('hardware_inventory.usb_scan')
    @patch('hardware_inventory.adb_inventory')
    def test_authorization_required(self, adb, usb):
        with self.assertRaises(PermissionError):
            h.collect(False)
        adb.assert_not_called()
        usb.assert_not_called()

    @patch('hardware_inventory.portable_inventory', return_value=h.portable('unsupported','test'))
    @patch('hardware_inventory.usb_scan', return_value=([{'serial':'secret'}], 'ok'))
    @patch('hardware_inventory.adb_inventory')
    def test_locked_or_recovery_does_not_request_adb(self, adb, usb, portable):
        for state in ('unknown','verification_screen','recovery_screen'):
            result = h.collect(True,state)
            self.assertEqual(result['android']['status'], 'not_requested')
            self.assertEqual(result['frp_status'], 'not_determined')
            self.assertNotIn('secret', json.dumps(result))
        adb.assert_not_called()

    @patch('hardware_inventory.portable_inventory', return_value=h.portable('unsupported','test'))
    @patch('hardware_inventory.usb_scan', return_value=([], 'unavailable'))
    @patch('hardware_inventory.adb_inventory', return_value=([{'id':'secret','state':'device','model':'SM_A135U','build':'private'}], 'ok'))
    def test_normal_authorized_model_only(self, adb, usb, portable):
        result = h.collect(True,'normal_unlocked')
        self.assertEqual(result['android']['model'], 'SM-A135U')
        self.assertTrue(result['android']['model_reference_match'])
        self.assertIsNone(result['usb']['count'])
        self.assertNotIn('secret', json.dumps(result))
        self.assertNotIn('private', json.dumps(result))
        self.assertFalse(result['device_identity_verified'])
        adb.return_value = ([{'state':'device','model':'SM_A135U'}]*2,'ok')
        self.assertEqual(h.collect(True,'normal_unlocked')['android']['connection'],'ambiguous')
        adb.return_value = ([{'state':'sideload','model':'SM_A135U'}],'ok')
        self.assertIsNone(h.collect(True,'normal_unlocked')['android']['model'])


if __name__ == '__main__':
    unittest.main()
