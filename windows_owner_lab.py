"""Explicit opt-in for an isolated Windows synthetic SQLite lab worker only.

Do not call in the production GUI. Changes the worker token's default owner for
new objects, not existing file owners, DACLs, privileges or group membership.
"""
import os


def use_user_default_owner():
    if os.name != 'nt':
        raise OSError('Windows lab only')
    import ctypes as c
    from ctypes import wintypes as w
    adv = c.WinDLL('advapi32', use_last_error=True)
    kernel = c.WinDLL('kernel32', use_last_error=True)
    def bind(dll, name, result, args):
        f = getattr(dll, name); f.restype = result; f.argtypes = args; return f
    current = bind(kernel, 'GetCurrentProcess', w.HANDLE, [])
    close = bind(kernel, 'CloseHandle', w.BOOL, [w.HANDLE])
    open_token = bind(adv, 'OpenProcessToken', w.BOOL, [w.HANDLE, w.DWORD, c.POINTER(w.HANDLE)])
    get = bind(adv, 'GetTokenInformation', w.BOOL, [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)])
    set_info = bind(adv, 'SetTokenInformation', w.BOOL, [w.HANDLE, c.c_int, c.c_void_p, w.DWORD])
    equal = bind(adv, 'EqualSid', w.BOOL, [c.c_void_p, c.c_void_p])
    token = w.HANDLE()
    if not open_token(current(), 0x0008 | 0x0080, c.byref(token)):
        raise PermissionError('lab_token_open')
    def info(kind):
        size = w.DWORD()
        get(token, kind, None, 0, c.byref(size))
        if not 0 < size.value <= 65536:
            raise PermissionError('lab_token_read')
        buf = c.create_string_buffer(size.value)
        if not get(token, kind, buf, size, c.byref(size)):
            raise PermissionError('lab_token_read')
        return buf
    def sid(buf):
        return c.cast(buf, c.POINTER(c.c_void_p))[0]
    try:
        user, owner = info(1), info(4)  # TokenUser, TokenOwner
        changed = not bool(equal(sid(user), sid(owner)))
        if changed:
            new_owner = c.c_void_p(sid(user))  # TOKEN_OWNER contains one SID pointer
            if not set_info(token, 4, c.byref(new_owner), c.sizeof(new_owner)):
                raise PermissionError('lab_token_owner_set')
        verified = info(4)
        if not equal(sid(user), sid(verified)):
            raise PermissionError('lab_token_owner_verify')
        return changed
    finally:
        close(token)
