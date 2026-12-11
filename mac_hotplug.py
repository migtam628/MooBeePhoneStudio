"""IOKit device-change notifications; no device properties are inspected."""
import ctypes as c
import sys
import threading


class MacHotplug:
    def __init__(self):
        self.lock = threading.Lock()
        self.changed = threading.Event()
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.active = False
        self.thread = None
        if sys.platform == 'darwin':
            self.thread = threading.Thread(target=self._listen, daemon=True)
            self.thread.start()

    @property
    def available(self):
        return self.active and not self.stop.is_set()

    def drain(self):
        if not self.available:
            return False
        # The lock prevents clearing a newly delivered notification.
        with self.lock:
            seen = self.changed.is_set()
            self.changed.clear()
            return seen

    def close(self):
        self.stop.set()
        if self.thread is not None:
            self.thread.join(timeout=1.0)

    def _listen(self):
        port = None
        iterators = []
        io = cf = loop = source = mode = None
        try:
            io = c.CDLL('/System/Library/Frameworks/IOKit.framework/IOKit')
            cf = c.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
            u32, ptr = c.c_uint32, c.c_void_p
            callback_type = c.CFUNCTYPE(None, ptr, u32)
            def bind(lib, name, args, result):
                f = getattr(lib, name)
                f.argtypes, f.restype = args, result
                return f
            create = bind(io, 'IONotificationPortCreate', [u32], ptr)
            destroy = bind(io, 'IONotificationPortDestroy', [ptr], None)
            get_source = bind(io, 'IONotificationPortGetRunLoopSource', [ptr], ptr)
            matching = bind(io, 'IOServiceMatching', [c.c_char_p], ptr)
            register = bind(io, 'IOServiceAddMatchingNotification', [ptr,c.c_char_p,ptr,callback_type,ptr,c.POINTER(u32)], c.c_int)
            next_item = bind(io, 'IOIteratorNext', [u32], u32)
            release = bind(io, 'IOObjectRelease', [u32], c.c_int)
            current = bind(cf, 'CFRunLoopGetCurrent', [], ptr)
            add = bind(cf, 'CFRunLoopAddSource', [ptr,ptr,ptr], None)
            remove = bind(cf, 'CFRunLoopRemoveSource', [ptr,ptr,ptr], None)
            run = bind(cf, 'CFRunLoopRunInMode', [ptr,c.c_double,c.c_ubyte], c.c_int)
            mode = ptr.in_dll(cf, 'kCFRunLoopDefaultMode')
            def consume(iterator):
                while True:
                    item = next_item(iterator)
                    if not item:
                        break
                    release(item)
            @callback_type
            def notify(_context, iterator):
                consume(iterator)
                with self.lock:
                    self.changed.set()
            port = create(0)
            if not port:
                return
            source = get_source(port)
            loop = current()
            if not source or not loop:
                return
            for name in (b'IOServiceFirstMatch', b'IOServiceTerminate'):
                query = matching(b'IOUSBHostDevice')
                if not query:
                    return
                iterator = u32()
                # IOKit consumes the matching dictionary, including on error.
                if register(port,name,query,notify,None,c.byref(iterator)) != 0:
                    return
                iterators.append(iterator.value)
                consume(iterator.value)  # Arm without treating initial inventory as hotplug.
            add(loop,source,mode)
            self.active = True
            self.ready.set()
            while not self.stop.is_set():
                run(mode,0.2,0)
        except (OSError, AttributeError, ValueError):
            pass
        finally:
            self.active = False
            self.ready.set()
            if port:
                if loop and source and mode:
                    remove(loop,source,mode)
                for iterator in iterators:
                    release(iterator)
                destroy(port)
