import json
import unittest
from copy import deepcopy
from frp import CHECKS
from recovery_session import RecoverySessions, firmware_evidence
from test_frp import REPORT

class RecoverySessionTests(unittest.TestCase):
    def setUp(self):
        self.r=deepcopy(REPORT); self.s=RecoverySessions()
    def after(self):
        r=deepcopy(self.r); r['technician_observation']='normal_setup_or_unlocked'; r['adb'][0].update(state='device', android='13',build='A135USAMPLE',patch='2024-02-29',baseband='A135USAMPLE'); return r
    def start(self): return self.s.start(self.r,True,epoch=1,route='service',reference_model='SM-A135U')
    def finish(self, r=None, **kwargs):
        args=dict(epoch=2,checks=dict.fromkeys(CHECKS,True),route='service');args.update(kwargs);return self.s.finish(self.after() if r is None else r,True,**args)
    def test_lifecycle(self):
        self.assertEqual(self.start()['status'],'active'); self.assertEqual(self.finish()['status'],'completed'); self.assertIsNone(self.s.active(True)); e=self.s.export(True); self.assertFalse(e['frp_removed']); self.assertEqual(e['frp_status'],'not_determined');self.assertEqual(e['sessions'][0]['outcome'],'technician_reported_setup_complete')
    def test_requires_new_scan(self):
        self.start()
        with self.assertRaises(ValueError): self.finish(epoch=1)
    def test_wrong_route_or_incomplete(self):
        self.start()
        for args in ({'route':'enterprise'},{'checks':{}},{'reference_model':'SM-A135F'}):
            with self.assertRaises(ValueError):self.finish(**args)
        with self.assertRaises(ValueError):self.finish(self.r)
    def test_ambiguous_and_reference(self):
        for ref in ('SM-A135F','garbage'):
            with self.assertRaises(ValueError):self.s.start(self.r,True,epoch=1,reference_model=ref)
        self.r['adb'].append(self.r['adb'][0].copy())
        with self.assertRaises(ValueError):self.start()
    def test_revoke_and_sanitization(self):
        self.r['adb'][0]['serial']='DO_NOT_EXPORT';self.r['email']='secret@example.invalid';self.start();self.assertNotIn('DO_NOT_EXPORT',json.dumps(self.s.export(True)));self.assertNotIn('secret@',json.dumps(self.s.export(True)))
        with self.assertRaises(PermissionError): self.s.export(False)
        self.assertEqual(self.s.export(True)['sessions'],[])
    def test_bound_and_cancel(self):
        for i in range(23):self.start();self.s.cancel(True)
        rows=self.s.export(True)['sessions'];self.assertEqual(len(rows),20);self.assertEqual(rows[-1]['id'],23);self.assertEqual(rows[-1]['status'],'cancelled')
    def test_metadata_formats(self):
        self.assertEqual(set(firmware_evidence(self.r,True).values()),{'unavailable'})
        r=self.after();self.assertEqual(set(firmware_evidence(r,True).values()),{'format_valid'})
        r['adb'][0].update(patch='2023-02-29',android='13 x',baseband='email@example.invalid',build='x'*129)
        self.assertEqual(set(firmware_evidence(r,True).values()),{'invalid_format'})
    def test_metadata_untrusted_connection(self):
        r=self.after();r['adb'][0]['state']='sideload';self.assertEqual(set(firmware_evidence(r,True).values()),{'unavailable'})
