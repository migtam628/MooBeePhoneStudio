import unittest
from unittest.mock import Mock
from windows_acl import failure_stage
from probe_usb_events import wait_event


class Sprint010(unittest.TestCase):
    def test_acl_stage_allowlist(self):
        for stage in ('drive','create_directory','acl_policy','entries'):
            self.assertEqual(failure_stage('MPS_PRIVATE_FAIL:'+stage+'\n'),stage)
        for raw in (None,'C:/private/file','MPS_PRIVATE_FAIL:private','MPS_PRIVATE_FAIL:drive\nextra'):
            self.assertEqual(failure_stage(raw),'subprocess')

    def test_probe_detects_event_without_inventory(self):
        watcher=Mock(available=True)
        watcher.drain.return_value=True
        self.assertTrue(wait_event(watcher,clock=lambda:0))
        watcher.drain.assert_called_once_with()

    def test_probe_times_out_or_watcher_stops(self):
        watcher=Mock(available=True)
        watcher.drain.return_value=False
        self.assertFalse(wait_event(watcher,timeout=1,clock=iter([0,0,2]).__next__,sleep=lambda _:None))
        watcher.available=False
        self.assertFalse(wait_event(watcher,clock=lambda:0))


if __name__=='__main__': unittest.main()
