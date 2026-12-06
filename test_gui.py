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
