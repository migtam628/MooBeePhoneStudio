import unittest
from acceptance import review


def sample():
    return dict(authorization_attested=True, frp_removed=False,
                device_modified=False, frp_status='not_determined',
                usb_status='ok', adb_status='missing', usb=[], adb=[])


class AcceptanceTests(unittest.TestCase):
    def test_empty_inventory(self):
        self.assertEqual(review(sample())['usb_inventory'], 'empty')

    def test_observed_not_verified(self):
        r = sample()
        r['usb'] = [{'manufacturer': 'Samsung', 'serial': 'PRIVATE'}]
        result = review(r)
        self.assertEqual(result['usb_inventory'], 'observed')
        self.assertEqual(result['physical_acceptance'], 'requires_technician_verification')
        self.assertNotIn('PRIVATE', str(result))

    def test_missing_authorization(self):
        r = sample(); r['authorization_attested'] = False
        with self.assertRaises(ValueError): review(r)

    def test_false_success(self):
        for key, value in [('frp_removed', True), ('device_modified', True), ('frp_status', 'unlocked')]:
            r = sample(); r[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): review(r)

    def test_inconsistent_inventory(self):
        r = sample(); r['adb'] = [{}]
        with self.assertRaises(ValueError): review(r)

    def test_bad_schema(self):
        for obj in (None, [], {}, {**sample(), 'usb': [None]}, {**sample(), 'usb_status': 'fake'}):
            with self.subTest(obj=obj), self.assertRaises(ValueError): review(obj)


if __name__ == '__main__':
    unittest.main()
