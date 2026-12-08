"""Optional Tk integration tests. Run with an actual or virtual display."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
try:
    import tkinter
    from app import App
    from cases import Cases
except ImportError:
    tkinter = None


@unittest.skipIf(tkinter is None, 'Tk unavailable')
class GuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.app = App()
        except tkinter.TclError as exc:
            self.skipTest(str(exc))
        self.app.withdraw()
        self.addCleanup(self.app.close_app)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app.cases = Cases(Path(tmp.name) / 'private')
        self.app.auth.set(True)
        self.app.result = dict(os='Darwin',usb_status='ok',adb_status='ok',usb=[dict(manufacturer='Google',descriptor_vendor='Samsung',vid='18d1',pid='d001',driver_health='unknown')],adb=[dict(state='sideload',model='SM_A135U')])
        self.app.refresh()

    def test_bilingual_case_lifecycle(self):
        a=self.app
        self.assertEqual(len(a.usb.get_children()),1)
        self.assertEqual(len(a.adb.get_children()),1)
        a.case_action('create')
        a.case_tree.selection_set(a.case_tree.get_children()[0]);a.case_action('close')
        a.lang.set('es');a.render();a.case_action('list')
        self.assertEqual(a.case_tree.item(a.case_tree.get_children()[0])['values'][2],'Cerrado')
        a.case_tree.selection_set(a.case_tree.get_children()[0])
        with patch('app.messagebox.askyesno',return_value=True):a.case_action('delete')
        self.assertEqual(a.cases.list(),[])

    def test_revocation_clears_scan(self):
        a=self.app;a.auto.set(True);a.auth.set(False)
        self.assertIsNone(a.result)
        self.assertFalse(a.auto.get())
        self.assertFalse(a.usb.get_children())
        self.assertFalse(a.adb.get_children())

    def test_event_and_poll_counters_are_separate(self):
        a=self.app; a.auto.set(True)
        with patch.object(a.hotplug,'drain',return_value=True), patch.object(a,'start') as start:
            a.event_tick()
            start.assert_called_once()
            self.assertEqual(a.usb_event_batches,1)
            self.assertEqual(a.poll_requests,0)
        with patch.object(a,'start') as start:
            a.auto_tick()
            start.assert_called_once()
            self.assertEqual(a.poll_requests,1)
        a.auth.set(False)
        self.assertEqual((a.usb_event_batches,a.poll_requests),(0,0))

    def test_frp_dashboard(self):
        a=self.app
        a.set_observation(1)
        p=a.frp_panel
        self.assertEqual(p.data()['recovery_outcome'],'verification_observed')
        self.assertIn('SM-A135U',p.summary.cget('text'))
        for value in p.checks.values(): value.set(True)
        self.assertEqual(p.data()['recovery_outcome'],'verification_observed')
        a.set_observation(2)
        self.assertFalse(any(v.get() for v in p.checks.values()))
        a.lang.set('es'); a.render()
        self.assertIn('Modelo detectado',a.frp_panel.summary.cget('text'))
        a.auth.set(False)
        self.assertIsNone(a.frp_panel.data())
        self.assertFalse(any(v.get() for v in a.frp_panel.checks.values()))

    def test_frp_session_language_and_revocation(self):
        a=self.app;a.set_observation(1);p=a.frp_panel;p.route.current(1);p.session_action('start')
        self.assertEqual(a.recovery_sessions.active(True)['route'],'service')
        a.lang.set('es');a.render();p=a.frp_panel
        self.assertEqual(p.route.current(),1);self.assertIn('Activa',p.session_status.cget('text'))
        a.result['adb'][0]['state']='device';a.set_observation(2)
        for v in p.checks.values():v.set(True)
        with patch('frp_panel.messagebox.showwarning') as warn:p.session_action('finish');warn.assert_called_once()
        a.scan_epoch+=1;p.session_action('finish');self.assertEqual(a.recovery_sessions.export(True)['sessions'][0]['status'],'completed')
        a.auth.set(False);self.assertEqual(a.recovery_sessions.export(True)['sessions'],[])

    def test_export_retains_scan_time_and_revocation(self):
        a=self.app
        a.scan_completed_utc='2026-12-06T07:00:00+00:00'
        first=a.diagnostic_report()
        a.set_observation(1)
        second=a.diagnostic_report()
        self.assertEqual(first['scan_completed_utc'],second['scan_completed_utc'])
        self.assertEqual(second['version'],'0.26.0')
        a.auth.set(False)
        self.assertIsNone(a.scan_completed_utc)
        with self.assertRaises(ValueError):a.diagnostic_report()

    def test_simulated_lab_revocation_and_language(self):
        a=self.app
        p=a.lab_panel
        p.run()
        self.assertEqual(p.result.outcome,'simulated_success')
        self.assertIn('SIMULATED SUCCESS',p.output.get())
        p.scenario.current(4);p.run()
        self.assertEqual(p.result.outcome,'simulated_recovery_incomplete')
        a.auth.set(False)
        self.assertIsNone(p.result)
        p.run(); self.assertIsNone(p.result)
        a.auth.set(True);a.lang.set('es');a.render()
        a.lab_panel.run()
        self.assertIn('ÉXITO SIMULADO',a.lab_panel.output.get())
