"""Linux kernel USB change notifications; no device paths or IDs retained."""
import socket
import sys


def is_usb_change(payload, sender):
    if not isinstance(sender, tuple) or not sender or sender[0] != 0:
        return False
    if not isinstance(payload, bytes) or len(payload) > 65536:
        return False
    fields = set(payload.split(b'\0'))
    return (b'SUBSYSTEM=usb' in fields and b'DEVTYPE=usb_device' in fields
            and bool(fields & {b'ACTION=add', b'ACTION=remove'}))


class LinuxHotplug:
    def __init__(self):
        self.sock = None
        if not sys.platform.startswith('linux'):
            return
        try:
            sock = socket.socket(socket.AF_NETLINK, socket.SOCK_DGRAM, 15)
            try:
                sock.bind((0, 1))
                sock.setblocking(False)
            except OSError:
                sock.close()
                raise
            self.sock = sock
        except (OSError, AttributeError):
            pass

    @property
    def available(self):
        return self.sock is not None

    def drain(self):
        changed = False
        if self.sock is None:
            return changed
        for _ in range(32):
            try:
                data, sender = self.sock.recvfrom(65536)
            except BlockingIOError:
                break
            except OSError:
                self.close()
                break
            changed |= is_usb_change(data, sender)
        return changed

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None
