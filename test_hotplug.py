import unittest
from unittest.mock import Mock
from hotplug import is_usb_change, LinuxHotplug


class HotplugTests(unittest.TestCase):
    def test_usb_add_remove(self):
        for action in (b'add', b'remove'):
            self.assertTrue(is_usb_change(b'ACTION='+action+b'\0SUBSYSTEM=usb\0DEVTYPE=usb_device\0', (0, 1)))

    def test_ignore_other_events(self):
        for event in (b'ACTION=change\0SUBSYSTEM=usb\0DEVTYPE=usb_device', b'ACTION=add\0SUBSYSTEM=usb\0DEVTYPE=usb_interface', b'ACTION=add\0SUBSYSTEM=block\0DEVTYPE=usb_device'):
            self.assertFalse(is_usb_change(event, (0, 1)))
        self.assertFalse(is_usb_change(b'ACTION=add\0SUBSYSTEM=usb\0DEVTYPE=usb_device', (123, 1)))

    def test_coalesce_and_close(self):
        watcher = LinuxHotplug.__new__(LinuxHotplug)
        watcher.sock = Mock()
        watcher.sock.recvfrom.side_effect = [(b'ACTION=add\0SUBSYSTEM=usb\0DEVTYPE=usb_device',(0,1)), BlockingIOError()]
        self.assertTrue(watcher.drain())
        watcher.close()
        self.assertFalse(watcher.available)

    def test_socket_failure_falls_back(self):
        watcher = LinuxHotplug.__new__(LinuxHotplug)
        watcher.sock = Mock()
        watcher.sock.recvfrom.side_effect = OSError()
        self.assertFalse(watcher.drain())
        self.assertFalse(watcher.available)
