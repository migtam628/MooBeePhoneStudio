import unittest
from copy import deepcopy
from frp import assess, CHECKS, RESOURCES

REPORT={'authorization_attested':True,'frp_removed':False,'device_modified':False,'frp_status':'not_determined','usb_status':'ok','adb_status':'ok','usb':[{'manufacturer':'Google','descriptor_vendor':'Samsung','vid':'18d1','pid':'d001'}],'adb':[{'state':'sideload','model':'SM_A135U'}],'technician_observation':'google_verification'}

class FrpTests(unittest.TestCase):
    def setUp(self): self.r=deepcopy(REPORT)
    def test_samsung_report(self):
        d=assess(self.r,True,reference_model='SM-A135U')
        self.assertEqual(d['detected_model'],'SM-A135U'); self.assertEqual(d['connection'],'sideload'); self.assertEqual(d['recovery_outcome'],'verification_observed'); self.assertEqual(d['reference_model_comparison'],'model_match_only'); self.assertEqual(d['firmware_compatibility'],'not_verified'); self.assertFalse(d['firmware_build_available'])
    def test_authorization(self):
        for value in (False,1,None):
            with self.assertRaises(PermissionError): assess(self.r,value)
        self.r['authorization_attested']=False
        with self.assertRaises(ValueError): assess(self.r,True)
    def test_ambiguous(self):
        self.r['adb'].append({'state':'device','model':'SM_A135U'})
        self.assertIsNone(assess(self.r,True)['detected_model'])
    def test_model_mismatch(self): self.assertEqual(assess(self.r,True,reference_model='SM-A135F')['reference_model_comparison'],'model_mismatch')
    def test_no_recovery_from_sideload(self):
        self.r['technician_observation']='normal_setup_or_unlocked'
        self.assertEqual(assess(self.r,True,checks=dict.fromkeys(CHECKS,True))['recovery_outcome'],'pending')
    def test_post_recovery(self):
        self.r['adb'][0].update(state='device',build='sample'); self.r['technician_observation']='normal_setup_or_unlocked'
        self.assertEqual(assess(self.r,True)['recovery_outcome'],'pending')
        d=assess(self.r,True,checks=dict.fromkeys(CHECKS,True)); self.assertEqual(d['recovery_outcome'],'technician_reported_setup_complete'); self.assertEqual(d['frp_status'],'not_determined'); self.assertFalse(d['frp_removed']); self.assertTrue(d['firmware_build_available'])
    def test_screen_overrides_checklist(self):
        self.r['adb'][0]['state']='device'
        self.assertEqual(assess(self.r,True,checks=dict.fromkeys(CHECKS,True))['recovery_outcome'],'verification_observed')
    def test_invalid_checklist_and_route(self):
        for checks in ({'home_screen':'yes'},{'secret':True}):
            with self.assertRaises(ValueError): assess(self.r,True,checks=checks)
        with self.assertRaises(ValueError): assess(self.r,True,route='other')
    def test_no_secret_export(self):
        self.r['adb'][0]['serial']='SENSITIVE'; self.r['email']='test@example.invalid'
        self.assertNotIn('SENSITIVE',str(assess(self.r,True))); self.assertNotIn('example.invalid',str(assess(self.r,True)))
    def test_official_links(self):
        self.assertEqual(set(RESOURCES),{'account','protection','samsung','service','enterprise'})
        self.assertTrue(all(u.startswith('https://') for u in RESOURCES.values()))

    def test_reference_mismatch_blocks_completion(self):
        self.r['adb'][0]['state']='device'
        self.r['technician_observation']='normal_setup_or_unlocked'
        for ref in ('SM-A135F','invalid'):
            self.assertEqual(assess(self.r,True,reference_model=ref,checks=dict.fromkeys(CHECKS,True))['recovery_outcome'],'pending')
