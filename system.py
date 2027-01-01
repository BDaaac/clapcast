"""Что происходит в Windows: блокировка, полный экран, звонки, список камер."""
import ctypes
import os
import sys
import threading
import winreg
from ctypes import wintypes

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND
user32.MonitorFromWindow.restype = wintypes.HANDLE
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
ole32 = ctypes.windll.ole32


def session_locked():
    """Экран заблокирован?"""
    wts = ctypes.windll.wtsapi32
    data, size = ctypes.c_void_p(), wintypes.DWORD()
    # 25 = WTSSessionInfoEx; -1 = текущий сеанс
    if not wts.WTSQuerySessionInformationW(None, wintypes.DWORD(0xFFFFFFFF), 25,
                                           ctypes.byref(data), ctypes.byref(size)):
        return False
    try:
        if size.value < 20:
            return False
        return ctypes.cast(data, ctypes.POINTER(wintypes.LONG))[4] == 0   # SessionFlags
    finally:
        wts.WTSFreeMemory(data)


def full_screen():
    """Впереди игра, фильм или презентация на весь экран."""
    state = ctypes.c_int()
    ok = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0
    return ok and state.value in (2, 3, 4)


def window_class(hwnd):
    buffer = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(wintypes.HWND(hwnd), buffer, 256)
    return buffer.value


def active_monitor():
    """Левый верхний угол монитора с активным окном."""
    class Info(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("monitor", wintypes.RECT),
                    ("work", wintypes.RECT), ("flags", wintypes.DWORD)]
    info = Info(size=ctypes.sizeof(Info))
    monitor = user32.MonitorFromWindow(user32.GetForegroundWindow(), 1)
    if not user32.GetMonitorInfoW(wintypes.HANDLE(monitor), ctypes.byref(info)):
        return 0, 0
    return info.monitor.left, info.monitor.top


def device_user(device):
    """Имя другой программы, которая сейчас держит 'webcam' или 'microphone', или None."""
    root = ("Software\\Microsoft\\Windows\\CurrentVersion\\CapabilityAccessManager"
            "\\ConsentStore\\" + device)
    for path in (root, root + "\\NonPackaged"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                names = [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
        except OSError:
            continue
        for name in names:
            base = name.rsplit("#", 1)[-1].lower()
            if name == "NonPackaged" or base in ("python.exe", "pythonw.exe", os.path.basename(sys.executable).lower()):
                continue
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path + "\\" + name) as key:
                    started = winreg.QueryValueEx(key, "LastUsedTimeStart")[0]
                    stopped = winreg.QueryValueEx(key, "LastUsedTimeStop")[0]
            except OSError:
                continue
            if started and not stopped:
                return base.removesuffix(".exe").split("_")[0].split(".")[-1].capitalize()
    return None


class _Guid(ctypes.Structure):
    _fields_ = [("data", ctypes.c_ubyte * 16)]

    def __init__(self, text):
        super().__init__()
        ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(self))


class _Variant(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("pad", ctypes.c_ushort * 3),
                ("text", ctypes.c_wchar_p), ("more", ctypes.c_void_p)]


def _call(this, index, *args):
    """Метод COM-объекта по номеру в таблице."""
    table = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    kinds = [ctypes.c_void_p] + [type(a) if isinstance(a, ctypes._SimpleCData)
                                 else ctypes.c_void_p for a in args]
    values = [a if isinstance(a, ctypes._SimpleCData) else ctypes.cast(a, ctypes.c_void_p)
              for a in args]
    return ctypes.WINFUNCTYPE(ctypes.c_long, *kinds)(table[index])(this, *values)


class Speakers:
    """Громкость того, что сейчас играют динамики. Сам звук не читаем.

    Устройство ищем в своём потоке: это до 20 мс, а поток микрофона столько ждать не может.
    """
    FRESH_SEC = 5.0         # так часто узнаём, не сменилось ли устройство вывода

    def __init__(self):
        self.now = None         # (чтение, счётчик громкости)
        self.stopped = None
        self.value = ctypes.c_float()

    def start(self):
        self.stop()
        self.stopped = threading.Event()
        threading.Thread(target=self._follow, args=(self.stopped,), daemon=True).start()

    def stop(self):
        """Вызывать, когда level() уже никто не зовёт."""
        self.now = None
        if self.stopped:
            self.stopped.set()

    def level(self):
        """0..1. Если узнать не вышло, 0: тогда хлопки проверяются только по микрофону."""
        now = self.now
        try:
            if now and now[0](now[1], ctypes.byref(self.value)) == 0:
                return self.value.value
        except OSError:
            self.now = None
        return 0.0

    def _follow(self, stopped):
        ole32.CoInitializeEx(None, 0)
        old = None
        while True:
            try:
                fresh = self._open()
            except OSError:
                fresh = None
            if not stopped.is_set():
                self.now = fresh
            done = stopped.wait(self.FRESH_SEC)
            for meter in (old, fresh if done else None):    # прежний счётчик уже никто не читает
                if meter:
                    _call(meter[1], 2)
            old = fresh
            if done:
                break
        ole32.CoUninitialize()

    @staticmethod
    def _open():
        maker, device, meter = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        ole32.CoCreateInstance(
            ctypes.byref(_Guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")), None, 1,
            ctypes.byref(_Guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")), ctypes.byref(maker))
        if not maker:
            return None
        _call(maker, 4, ctypes.c_int(0), ctypes.c_int(0), ctypes.pointer(device))
        _call(maker, 2)
        if not device:
            return None
        _call(device, 3, ctypes.pointer(_Guid("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")),
              wintypes.DWORD(1), ctypes.c_void_p(), ctypes.pointer(meter))
        _call(device, 2)
        if not meter:
            return None
        table = ctypes.cast(meter, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p,
                                  ctypes.POINTER(ctypes.c_float))(table[3]), meter


# --- камеры: тот же порядок DirectShow, что и у OpenCV ---
def cameras():
    """Названия камер по порядку номеров. Пустой список, если узнать не вышло."""
    names = []
    ole32.CoInitialize(None)
    maker, listing = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ole32.CoCreateInstance(
            ctypes.byref(_Guid("{62BE5D10-60EB-11d0-BD3B-00A0C911CE86}")), None, 1,
            ctypes.byref(_Guid("{29840822-5B84-11D0-BD3B-00A0C911CE86}")), ctypes.byref(maker))
        if not maker:
            return names
        kind = _Guid("{860BB310-5D01-11d0-BD3B-00A0C911CE86}")
        _call(maker, 3, ctypes.pointer(kind), ctypes.pointer(listing), wintypes.DWORD(0))
        while listing:
            item, bag = ctypes.c_void_p(), ctypes.c_void_p()
            if _call(listing, 3, wintypes.ULONG(1), ctypes.pointer(item), ctypes.c_void_p()) != 0:
                break
            name = f"Camera {len(names) + 1}"
            bag_id = _Guid("{55272A00-42CB-11CE-8135-00AA004BB851}")
            if _call(item, 9, ctypes.c_void_p(), ctypes.c_void_p(), ctypes.pointer(bag_id),
                     ctypes.pointer(bag)) == 0:
                value = _Variant()
                field = ctypes.create_unicode_buffer("FriendlyName")
                if _call(bag, 3, field, ctypes.pointer(value), ctypes.c_void_p()) == 0 and value.text:
                    name = value.text
                    ctypes.windll.oleaut32.VariantClear(ctypes.byref(value))
                _call(bag, 2)
            _call(item, 2)
            names.append(name)
    except OSError:
        pass
    finally:
        for thing in (listing, maker):
            if thing:
                _call(thing, 2)
        ole32.CoUninitialize()
    # камеры, которых DirectShow не видит, идут в конце: номера остальных не сдвигаются
    return names + [n for n in fast_cameras() if n and n not in names]


PHONE_APPS = ("iriun", "camo", "droidcam")


def is_virtual(name):
    name = name.lower()
    return "virtual" in name or "виртуал" in name or any(a in name for a in PHONE_APPS)


def is_phone(name):
    """Камера телефона от другой программы или Windows: пока телефон не готов, там чёрная заставка."""
    low = name.lower()
    return is_virtual(name) and ("windows" in low or any(a in low for a in PHONE_APPS))


def spare_camera(names):
    """Номер обычной камеры на случай, когда выбранной нет. None, если обычных нет."""
    return next((i for i, n in enumerate(names) if not is_virtual(n)), None)


def pick_camera(index, name, names):
    """(номер, пропала ли выбранная камера). Номера меняются при переподключении, имена нет."""
    if not names:
        return index, False
    if name:
        same = [i for i, n in enumerate(names) if n == name]
        if same:
            return (index if index in same else same[0]), False
        return spare_camera(names) or 0, True
    return (index, False) if index < len(names) else (spare_camera(names) or 0, True)


def desktops():
    """(номер открытого рабочего стола, сколько их) или None, если Windows не сказала."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion"
                            r"\Explorer\VirtualDesktops") as key:
            every = winreg.QueryValueEx(key, "VirtualDesktopIDs")[0]
            current = winreg.QueryValueEx(key, "CurrentVirtualDesktop")[0]
        ids = [every[i:i + 16] for i in range(0, len(every), 16)]
        return ids.index(current), len(ids)
    except (OSError, ValueError, TypeError):
        return None


def on_top(hwnd, x, y):
    """Видна ли эта точка окна (в его пикселях) или её закрывает другое окно."""
    user32 = ctypes.windll.user32
    user32.WindowFromPoint.argtypes, user32.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    user32.GetAncestor.argtypes, user32.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    point = wintypes.POINT(x, y)
    user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(point))
    return user32.GetAncestor(user32.WindowFromPoint(point), 2) == hwnd


def program_title(path):
    """'chrome.exe' -> 'Chrome'."""
    return os.path.splitext(os.path.basename(path))[0].capitalize()


def fast_cameras():
    """Названия камер в порядке Media Foundation: через неё камера стартует втрое быстрее."""
    names = []
    try:
        mfplat, mf = ctypes.windll.mfplat, ctypes.windll.mf
    except OSError:
        return names
    attributes, devices, count = ctypes.c_void_p(), ctypes.POINTER(ctypes.c_void_p)(), wintypes.UINT()
    ole32.CoInitialize(None)
    if mfplat.MFStartup(0x20070, 1) != 0:
        ole32.CoUninitialize()
        return names
    try:
        if mfplat.MFCreateAttributes(ctypes.byref(attributes), 1) != 0:
            return names
        # тип источника: видеокамера
        _call(attributes, 24, ctypes.pointer(_Guid("{C60AC5FE-252A-478F-A0EF-BC8FA5F7CAD3}")),
              ctypes.pointer(_Guid("{8AC3587A-4AE7-42D8-99E0-0A6013EEF90F}")))
        if mf.MFEnumDeviceSources(attributes, ctypes.byref(devices), ctypes.byref(count)) != 0:
            return names
        for i in range(count.value):
            item, text, size = ctypes.c_void_p(devices[i]), ctypes.c_void_p(), wintypes.UINT()
            ok = _call(item, 13, ctypes.pointer(_Guid("{60D0E559-52F8-4FA2-BBCE-ACDB34A8EC01}")),
                       ctypes.pointer(text), ctypes.pointer(size)) == 0
            names.append(ctypes.wstring_at(text) if ok else "")
            if ok:
                ole32.CoTaskMemFree(text)
            _call(item, 2)
        ole32.CoTaskMemFree(devices)
    except OSError:
        pass
    finally:
        if attributes:
            _call(attributes, 2)
        mfplat.MFShutdown()
        ole32.CoUninitialize()
    return names
