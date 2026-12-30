"""Windows backend: the few Gtk, Gdk, GLib and GdkPixbuf calls Labubu uses, on plain Win32 and pycairo.

PyGObject has no Windows wheels. A layered window takes cairo's premultiplied ARGB
pixels as they are, and lets clicks through wherever Labubu is fully transparent.
"""
import ctypes, functools, os, queue, time
from ctypes import wintypes as wt
from pathlib import Path
from types import SimpleNamespace
import cairo

user32 = ctypes.WinDLL('user32', use_last_error=True)
gdi32 = ctypes.WinDLL('gdi32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [('style', wt.UINT), ('proc', WNDPROC), ('clsExtra', ctypes.c_int), ('wndExtra', ctypes.c_int),
                ('instance', wt.HINSTANCE), ('icon', wt.HICON), ('cursor', wt.HANDLE), ('background', wt.HBRUSH),
                ('menu', wt.LPCWSTR), ('name', wt.LPCWSTR)]

class MONITORINFO(ctypes.Structure):
    _fields_ = [('size', wt.DWORD), ('monitor', wt.RECT), ('work', wt.RECT), ('flags', wt.DWORD)]

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('size', wt.DWORD), ('width', wt.LONG), ('height', wt.LONG), ('planes', wt.WORD), ('bits', wt.WORD),
                ('compression', wt.DWORD), ('imageSize', wt.DWORD), ('xppm', wt.LONG), ('yppm', wt.LONG),
                ('used', wt.DWORD), ('important', wt.DWORD)]

class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ubyte) for n in ('op', 'flags', 'alpha', 'format')]

class TOOLINFO(ctypes.Structure):
    _fields_ = [('size', wt.UINT), ('flags', wt.UINT), ('hwnd', wt.HWND), ('id', ctypes.c_size_t), ('rect', wt.RECT),
                ('instance', wt.HINSTANCE), ('text', ctypes.c_void_p), ('param', wt.LPARAM)]

class NMHDR(ctypes.Structure):
    _fields_ = [('hwnd', wt.HWND), ('id', ctypes.c_size_t), ('code', ctypes.c_int)]

class TIPTEXT(ctypes.Structure):
    _fields_ = [('header', NMHDR), ('text', ctypes.c_void_p), ('buffer', wt.WCHAR * 80),
                ('instance', wt.HINSTANCE), ('flags', wt.UINT), ('param', wt.LPARAM)]

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [('size', wt.DWORD), ('load', wt.DWORD)] + [(n, ctypes.c_ulonglong) for n in (
        'total', 'available', 'pageTotal', 'pageAvailable', 'virtualTotal', 'virtualAvailable', 'extended')]

class ADAPTER(ctypes.Structure):  # DXGI_ADAPTER_DESC1
    _fields_ = [('name', wt.WCHAR * 128), ('vendor', wt.UINT), ('device', wt.UINT), ('subsystem', wt.UINT),
                ('revision', wt.UINT), ('dedicated', ctypes.c_size_t), ('system', ctypes.c_size_t),
                ('shared', ctypes.c_size_t), ('luidLow', wt.DWORD), ('luidHigh', wt.DWORD), ('flags', wt.UINT)]

class COUNTER(ctypes.Structure):  # PDH_FMT_COUNTERVALUE_ITEM_W
    _fields_ = [('name', wt.LPWSTR), ('status', wt.DWORD), ('value', ctypes.c_longlong)]


def declare(dll, name, result, *args):
    function = getattr(dll, name)
    function.restype, function.argtypes = result, args

declare(kernel32, 'GetModuleHandleW', wt.HMODULE, wt.LPCWSTR)
declare(kernel32, 'GlobalMemoryStatusEx', wt.BOOL, ctypes.POINTER(MEMORYSTATUSEX))
declare(kernel32, 'CreateWaitableTimerExW', wt.HANDLE, ctypes.c_void_p, wt.LPCWSTR, wt.DWORD, wt.DWORD)
declare(kernel32, 'SetWaitableTimer', wt.BOOL, wt.HANDLE, ctypes.POINTER(ctypes.c_longlong), wt.LONG,
        ctypes.c_void_p, ctypes.c_void_p, wt.BOOL)
declare(user32, 'DefWindowProcW', LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
declare(user32, 'RegisterClassW', wt.ATOM, ctypes.POINTER(WNDCLASS))
declare(user32, 'CreateWindowExW', wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID)
declare(user32, 'DestroyWindow', wt.BOOL, wt.HWND)
declare(user32, 'ShowWindow', wt.BOOL, wt.HWND, ctypes.c_int)
declare(user32, 'SetCapture', wt.HWND, wt.HWND)
declare(user32, 'LoadCursorW', wt.HANDLE, wt.HINSTANCE, ctypes.c_void_p)
declare(user32, 'SendMessageW', LRESULT, wt.HWND, wt.UINT, wt.WPARAM, ctypes.c_void_p)
declare(user32, 'PeekMessageW', wt.BOOL, ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT)
declare(user32, 'TranslateMessage', wt.BOOL, ctypes.POINTER(wt.MSG))
declare(user32, 'DispatchMessageW', LRESULT, ctypes.POINTER(wt.MSG))
declare(user32, 'MsgWaitForMultipleObjects', wt.DWORD, wt.DWORD, ctypes.POINTER(wt.HANDLE), wt.BOOL, wt.DWORD, wt.DWORD)
declare(user32, 'MonitorFromPoint', wt.HANDLE, wt.POINT, wt.DWORD)
declare(user32, 'GetMonitorInfoW', wt.BOOL, wt.HANDLE, ctypes.POINTER(MONITORINFO))
declare(user32, 'SetProcessDpiAwarenessContext', wt.BOOL, wt.HANDLE)
declare(user32, 'GetDpiForSystem', wt.UINT)
declare(user32, 'UpdateLayeredWindow', wt.BOOL, wt.HWND, wt.HDC, ctypes.POINTER(wt.POINT), ctypes.POINTER(wt.SIZE),
        wt.HDC, ctypes.POINTER(wt.POINT), wt.COLORREF, ctypes.POINTER(BLENDFUNCTION), wt.DWORD)
declare(gdi32, 'CreateCompatibleDC', wt.HDC, wt.HDC)
declare(gdi32, 'CreateDIBSection', wt.HBITMAP, wt.HDC, ctypes.POINTER(BITMAPINFOHEADER), wt.UINT,
        ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD)
declare(gdi32, 'SelectObject', wt.HGDIOBJ, wt.HDC, wt.HGDIOBJ)
declare(gdi32, 'DeleteObject', wt.BOOL, wt.HGDIOBJ)
declare(gdi32, 'DeleteDC', wt.BOOL, wt.HDC)

# --- Main loop ---

FRAME = 1/60
calls = queue.SimpleQueue()  # filled by worker threads
timers = []
windows = []
running = False

def idle_add(function, *args):
    calls.put((function, args))

def timeout_add(ms, function):
    timers.append([time.monotonic()+ms/1000, ms/1000, function])

def main():
    global running
    running = True
    # The default timers tick every 15.6 ms, too coarse for 60 FPS. 2 = high resolution (Windows 10 1803+).
    timer = kernel32.CreateWaitableTimerExW(None, None, 2, 0x1F0003)
    if not timer: raise ctypes.WinError(ctypes.get_last_error())
    handles = (wt.HANDLE*1)(timer)
    msg = wt.MSG()
    frame = time.monotonic()
    while running:
        while running and user32.PeekMessageW(msg, None, 0, 0, 1):
            user32.TranslateMessage(msg)
            user32.DispatchMessageW(msg)
        now = time.monotonic()
        if running and now >= frame:
            frame = max(frame+FRAME, now)  # do not replay frames missed during sleep
            while not calls.empty():
                function, args = calls.get()
                function(*args)
            for item in timers[:]:
                if now >= item[0]:
                    item[0] = now+item[1]
                    if not item[2](): timers.remove(item)
            for window in windows[:]: window.frame()
        wait = ctypes.c_longlong(-max(1, int((frame-time.monotonic())*1e7)))  # negative = relative, 100 ns
        kernel32.SetWaitableTimer(timer, wait, 0, None, None, False)
        user32.MsgWaitForMultipleObjects(1, handles, False, 1000, 0x4FF)  # any input

def main_quit(*_):
    global running
    running = False

# --- Window ---

def signed(value):
    return ctypes.c_short(value & 0xFFFF).value

class Window:
    def __init__(self):
        self.x = self.y = 0
        self.width = self.height = 1
        self.handlers, self.ticks = {}, []
        self.title, self.hwnd, self.dc, self.bitmap = 'Labubu', None, None, None
        self.dirty = self.pressed = False
        self.tip = ''

    # Settings that the window styles in show_all() already cover, or that Windows does not need.
    def ignore(self, *_): pass
    set_decorated = set_keep_above = set_skip_taskbar_hint = set_app_paintable = ignore
    set_visual = set_has_tooltip = add_events = ignore
    # Windows hit-tests a layered window by its pixels, so there is no input shape to set.
    input_shape_combine_region = ignore

    # One object stands in for the Gdk display, screen, monitor and window.
    def itself(self, *_): return self
    get_screen = get_display = get_window = get_monitor_at_window = itself
    def get_rgba_visual(self): return None
    def get_primary_monitor(self): return SimpleNamespace(get_workarea=lambda: workarea(0, 0))
    def get_workarea(self): return workarea(self.x+self.width//2, self.y+self.height//2)

    def set_title(self, title): self.title = title
    def connect(self, name, handler): self.handlers[name] = handler
    def add_tick_callback(self, function): self.ticks.append(function)
    def get_position(self): return self.x, self.y
    def queue_draw(self): self.dirty = True
    def move(self, x, y):
        self.x, self.y, self.dirty = x, y, True
    def resize(self, width, height):
        self.width, self.height, self.dirty = width, height, True
    set_default_size = resize
    def destroy(self): user32.DestroyWindow(self.hwnd)

    def show_all(self):
        instance = kernel32.GetModuleHandleW(None)
        self.proc = WNDPROC(self.message)  # keep a reference: Windows does not
        user32.RegisterClassW(WNDCLASS(proc=self.proc, instance=instance, name='Labubu',
                                       cursor=user32.LoadCursorW(None, 32512)))
        # Layered, topmost, absent from the taskbar and Alt+Tab, and never takes the keyboard focus.
        self.hwnd = user32.CreateWindowExW(0x80000 | 0x8 | 0x80 | 0x8000000, 'Labubu', self.title, 0x80000000,
                                           self.x, self.y, self.width, self.height, None, None, instance, None)
        if not self.hwnd: raise ctypes.WinError(ctypes.get_last_error())
        self.dc = gdi32.CreateCompatibleDC(None)
        self.add_tooltip(instance)
        windows.append(self)
        self.paint()
        user32.ShowWindow(self.hwnd, 4)  # without activating

    def add_tooltip(self, instance):
        ctypes.WinDLL('comctl32').InitCommonControls()
        tooltip = user32.CreateWindowExW(0x8, 'tooltips_class32', None, 0x80000000 | 0x3, 0, 0, 0, 0,
                                         self.hwnd, None, instance, None)
        # Subclass the window and ask it for the text (TTN_GETDISPINFO) each time the tip opens.
        info = TOOLINFO(size=ctypes.sizeof(TOOLINFO), flags=0x1 | 0x10, hwnd=self.hwnd, id=self.hwnd,
                        text=ctypes.c_void_p(-1).value)
        user32.SendMessageW(tooltip, 0x432, 0, ctypes.addressof(info))  # TTM_ADDTOOLW
        user32.SendMessageW(tooltip, 0x418, 0, 600)                     # TTM_SETMAXTIPWIDTH allows line breaks
        user32.SendMessageW(tooltip, 0x403, 2, 30000)                   # TTM_SETDELAYTIME, time shown

    def frame(self):
        clock = SimpleNamespace(get_frame_time=lambda: time.monotonic()*1_000_000)
        for function in self.ticks: function(self, clock)
        if self.dirty: self.paint()

    def paint(self):
        self.dirty = False
        size = self.width, self.height
        if not self.bitmap or size != self.bitmap_size:
            header = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), self.width, -self.height, 1, 32)
            bits = ctypes.c_void_p()
            bitmap = gdi32.CreateDIBSection(None, header, 0, bits, None, 0)
            if not bitmap: raise MemoryError('CreateDIBSection failed')
            gdi32.SelectObject(self.dc, bitmap)
            if self.bitmap: gdi32.DeleteObject(self.bitmap)
            self.bitmap, self.bitmap_size = bitmap, size
            pixels = (ctypes.c_ubyte*(self.width*self.height*4)).from_address(bits.value)
            self.surface = cairo.ImageSurface.create_for_data(pixels, cairo.FORMAT_ARGB32, *size)
        self.handlers['draw'](self, cairo.Context(self.surface))
        self.surface.flush()
        # Position, size and pixels change together, so nothing flickers.
        user32.UpdateLayeredWindow(self.hwnd, None, wt.POINT(self.x, self.y), wt.SIZE(*size), self.dc,
                                   wt.POINT(0, 0), 0, BLENDFUNCTION(0, 0, 255, 1), 2)

    def message(self, hwnd, msg, wparam, lparam):
        def send(name, x, y, **fields):
            self.handlers[name](self, SimpleNamespace(x=x, y=y, x_root=self.x+x, y_root=self.y+y, **fields))
        x, y = signed(lparam), signed(lparam >> 16)
        if msg == 0x201:    # WM_LBUTTONDOWN
            self.pressed = True
            user32.SetCapture(hwnd)
            send('button-press-event', x, y, button=1)
        elif msg == 0x200:  # WM_MOUSEMOVE
            # The window may have moved since this message was posted: use the screen position stored with it.
            spot = user32.GetMessagePos()
            send('motion-notify-event', signed(spot)-self.x, signed(spot >> 16)-self.y)
        elif msg in (0x202, 0x215):  # WM_LBUTTONUP, WM_CAPTURECHANGED
            if self.pressed:
                self.pressed = False
                if msg == 0x202: user32.ReleaseCapture()
                else: x = y = 0
                send('button-release-event', x, y, button=1)
        elif msg == 0x204:  # WM_RBUTTONDOWN
            send('button-press-event', x, y, button=3)
        elif msg == 0x20A:  # WM_MOUSEWHEEL carries screen coordinates
            delta = -signed(wparam >> 16)/120
            send('scroll-event', x-self.x, y-self.y, direction=ScrollDirection.SMOOTH,
                 get_scroll_deltas=lambda: (True, 0, delta))
        elif msg == 0x4E and ctypes.cast(lparam, ctypes.POINTER(NMHDR))[0].code == -530:  # TTN_GETDISPINFOW
            self.tip = ''
            self.handlers['query-tooltip'](self, 0, 0, False, SimpleNamespace(set_text=self.set_tip))
            self.tip_buffer = ctypes.create_unicode_buffer(self.tip)
            ctypes.cast(lparam, ctypes.POINTER(TIPTEXT))[0].text = ctypes.addressof(self.tip_buffer)
        elif msg == 0x2:    # WM_DESTROY
            windows.remove(self)
            self.surface = None
            gdi32.DeleteDC(self.dc)
            gdi32.DeleteObject(self.bitmap)
            self.handlers['destroy'](self)
        else:
            if msg == 0x3: self.x, self.y = x, y  # WM_MOVE, e.g. after a monitor was unplugged
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
        return 0

    def set_tip(self, text): self.tip = text

def workarea(x, y):
    info = MONITORINFO(size=ctypes.sizeof(MONITORINFO))
    user32.GetMonitorInfoW(user32.MonitorFromPoint(wt.POINT(x, y), 2), info)  # nearest monitor
    r = info.work
    return SimpleNamespace(x=r.left, y=r.top, width=r.right-r.left, height=r.bottom-r.top)

# --- Images ---

# One row per alpha: looking values up keeps startup fast without NumPy.
PREMULTIPLY = [bytes(v*a//255 for v in range(256)) for a in range(256)]
UNPREMULTIPLY = [bytes(min(255, v*255//max(a, 1)) for v in range(256)) for a in range(256)]

class Pixbuf:
    def __init__(self, surface): self.surface = surface

    @staticmethod
    def new_from_file(name):
        with open(name, 'rb') as f: return Pixbuf(cairo.ImageSurface.create_from_png(f))

    @staticmethod
    def new_from_file_at_scale(name, width, height, _keep_aspect):
        sheet = Pixbuf.new_from_file(name).surface
        scaled = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        c = cairo.Context(scaled)
        c.scale(width/sheet.get_width(), height/sheet.get_height())
        c.set_source_surface(sheet)
        c.paint()
        return Pixbuf(scaled)

    @staticmethod
    def new_from_bytes(rgba, _colorspace, _alpha, _bits, width, height, _stride):
        data = bytearray(rgba)
        for i, a in enumerate(data[3::4]):
            if a < 255:
                j, row = 4*i, PREMULTIPLY[a]
                data[j], data[j+1], data[j+2] = row[data[j]], row[data[j+1]], row[data[j+2]]
        data[0::4], data[2::4] = data[2::4], data[0::4]  # RGBA to cairo's BGRA
        return Pixbuf(cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, width, height))

    def get_pixels(self):
        self.surface.flush()
        data = bytearray(self.surface.get_data())
        for i, a in enumerate(data[3::4]):
            if 0 < a < 255:
                j, row = 4*i, UNPREMULTIPLY[a]
                data[j], data[j+1], data[j+2] = row[data[j]], row[data[j+1]], row[data[j+2]]
        data[0::4], data[2::4] = data[2::4], data[0::4]  # cairo's BGRA to RGBA
        return bytes(data)

    def new_subpixbuf(self, x, y, width, height):
        # Copy, so scaling a frame never blends in its neighbors on the sheet.
        part = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        c = cairo.Context(part)
        c.set_source_surface(self.surface, -x, -y)
        c.paint()
        return Pixbuf(part)

def set_source_pixbuf(c, pixbuf, x, y):
    c.set_source_surface(pixbuf.surface, x, y)

@functools.lru_cache(256)
def scaled_font(size, bold, zoom):
    options = cairo.FontOptions()
    options.set_antialias(cairo.ANTIALIAS_GRAY)
    return cairo.ScaledFont(cairo.ToyFontFace('Segoe UI', 0, int(bold)), cairo.Matrix(size, 0, 0, size),
                            cairo.Matrix(zoom, 0, 0, zoom), options)

def set_font(c, size, bold):
    # Looking a font up by name for every label takes most of the frame while the panel is open.
    c.set_scaled_font(scaled_font(size, bold, c.get_matrix().xx))

# --- Hardware ---

def ram_usage():
    status = MEMORYSTATUSEX(size=ctypes.sizeof(MEMORYSTATUSEX))
    if not kernel32.GlobalMemoryStatusEx(status): raise ctypes.WinError(ctypes.get_last_error())
    return status.total-status.available, status.total

def adapters():
    """Describe each hardware GPU through DXGI."""
    def method(this, index, *args):
        table = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        return lambda *values: ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *args)(table[index])(this, *values)
    iid = (ctypes.c_ubyte*16).from_buffer_copy(bytes.fromhex('78ae0a776ff2ba4da829253c83d1b387'))  # IDXGIFactory1
    factory, found = ctypes.c_void_p(), []
    if ctypes.WinDLL('dxgi').CreateDXGIFactory1(iid, ctypes.byref(factory)): raise OSError('DXGI is unavailable')
    adapter = ctypes.c_void_p()
    while not method(factory, 12, wt.UINT, ctypes.c_void_p)(len(found), ctypes.byref(adapter)):  # EnumAdapters1
        found.append(ADAPTER())
        method(adapter, 10, ctypes.c_void_p)(ctypes.byref(found[-1]))  # GetDesc1
        method(adapter, 2)()  # Release
    method(factory, 2)()
    return [a for a in found if not a.flags & 2]  # 2 = software renderer

def vram_usage():
    """Return used and total bytes for the GPU with the most dedicated memory, as Task Manager shows them."""
    gpu = max(adapters(), key=lambda a: a.dedicated)
    pdh = ctypes.WinDLL('pdh')
    query, counter = wt.HANDLE(), wt.HANDLE()
    if pdh.PdhOpenQueryW(None, ctypes.c_size_t(0), ctypes.byref(query)): raise OSError('PDH is unavailable')
    try:
        size, count = wt.DWORD(0), wt.DWORD(0)
        def read(buffer):
            return pdh.PdhGetFormattedCounterArrayW(counter, 0x400, ctypes.byref(size), ctypes.byref(count), buffer)
        if (pdh.PdhAddEnglishCounterW(query, r'\GPU Adapter Memory(*)\Dedicated Usage', ctypes.c_size_t(0), ctypes.byref(counter))
                or pdh.PdhCollectQueryData(query)): raise OSError('No GPU memory counter')
        read(None)
        buffer = ctypes.create_string_buffer(size.value)
        if read(buffer): raise OSError('No GPU memory reading')
        items = ctypes.cast(buffer, ctypes.POINTER(COUNTER))
        luid = f'luid_0x{gpu.luidHigh:08x}_0x{gpu.luidLow:08x}_'
        used = [items[i].value for i in range(count.value) if items[i].name.lower().startswith(luid)]
        if not used: raise OSError('No reading for this GPU')
        return sum(used), gpu.dedicated
    finally:
        pdh.PdhCloseQuery(query)

# --- The names labubu.py imports from gi.repository on Linux ---

user32.SetProcessDpiAwarenessContext(-4)  # per monitor, so Windows never blurs her
default_size = round(10*user32.GetDpiForSystem()/96)

ScrollDirection = SimpleNamespace(UP=0, DOWN=1, SMOOTH=4)
Gtk = SimpleNamespace(Window=Window, main=main, main_quit=main_quit)
Gdk = SimpleNamespace(ScrollDirection=ScrollDirection, cairo_set_source_pixbuf=set_source_pixbuf, EventMask=SimpleNamespace(
    BUTTON_PRESS_MASK=0, BUTTON_RELEASE_MASK=0, BUTTON1_MOTION_MASK=0, SCROLL_MASK=0, SMOOTH_SCROLL_MASK=0))
GLib = SimpleNamespace(idle_add=idle_add, timeout_add=timeout_add, Bytes=SimpleNamespace(new=bytes),
                       timeout_add_seconds=lambda seconds, function: timeout_add(seconds*1000, function),
                       get_user_config_dir=lambda: os.getenv('LOCALAPPDATA') or str(Path.home()/'AppData/Local'))
GdkPixbuf = SimpleNamespace(Pixbuf=Pixbuf, Colorspace=SimpleNamespace(RGB=0))
