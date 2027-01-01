"""Команды, которые можно привязать к жесту."""
import ctypes
import os
import re
from ctypes import wintypes

import system
from lang import LANGUAGES, tr

# (группа, [(id, название, сочетание клавиш)])
GROUPS = [
    ("Окна", [
        ("minimize_all", "Свернуть все окна", "Win+M"),
        ("show_desktop", "Показать рабочий стол / вернуть окна", "Win+D"),
        ("close_window", "Закрыть активное окно", "Alt+F4"),
        ("maximize", "Развернуть окно", "Win+Up"),
        ("snap_left", "Окно на левую половину", "Win+Left"),
        ("snap_right", "Окно на правую половину", "Win+Right"),
        ("switch_window", "Переключиться на прошлое окно", "Alt+Tab"),
        ("task_view", "Показать все открытые окна", "Win+Tab"),
        ("next_desktop", "Следующий рабочий стол", "Ctrl+Win+Right"),
        ("prev_desktop", "Предыдущий рабочий стол", "Ctrl+Win+Left"),
    ]),
    ("Вкладки браузера", [
        ("close_tab", "Закрыть вкладку", "Ctrl+W"),
        ("close_all_tabs", "Закрыть все вкладки (окно браузера)", "Ctrl+Shift+W"),
        ("reopen_tab", "Вернуть закрытую вкладку", "Ctrl+Shift+T"),
        ("new_tab", "Новая вкладка", "Ctrl+T"),
        ("next_tab", "Следующая вкладка", "Ctrl+Tab"),
        ("prev_tab", "Предыдущая вкладка", "Ctrl+Shift+Tab"),
        ("refresh", "Обновить страницу", "F5"),
    ]),
    ("Музыка и видео", [
        ("play_pause", "Пауза / продолжить", "MediaPlay"),
        ("next_track", "Следующий трек", "MediaNext"),
        ("prev_track", "Предыдущий трек", "MediaPrev"),
        ("volume_up", "Громче на 10%", "VolumeUp"),
        ("volume_down", "Тише на 10%", "VolumeDown"),
        ("mute", "Выключить / включить звук", "VolumeMute"),
    ]),
    ("Эта программа", [
        ("sleep", "Уснуть до следующего хлопка", None),
        ("pause", "Пауза: выключить и микрофон", None),
    ]),
    ("Экран и система", [
        ("screenshot_area", "Скриншот области", "Win+Shift+S"),
        ("screenshot_file", "Скриншот экрана в папку «Изображения»", "Win+PrintScreen"),
        ("lock", "Заблокировать компьютер", None),
        ("dictation", "Голосовой ввод текста", "Win+H"),
        ("explorer", "Открыть Проводник", "Win+E"),
        ("page_down", "Страница или слайд вперёд", "PageDown"),
        ("page_up", "Страница или слайд назад", "PageUp"),
    ]),
]
BUILTIN = {i: (title, keys) for _, items in GROUPS for i, title, keys in items}

MODIFIERS = {"Ctrl": 0x11, "Alt": 0x12, "Shift": 0x10, "Win": 0x5B}
KEYS = {
    **{chr(c): c for c in range(0x41, 0x5B)},
    **{str(n): 0x30 + n for n in range(10)},
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
    "Enter": 0x0D, "Esc": 0x1B, "Space": 0x20, "Tab": 0x09, "Backspace": 0x08,
    "Delete": 0x2E, "Insert": 0x2D, "Home": 0x24, "End": 0x23,
    "PageUp": 0x21, "PageDown": 0x22, "PrintScreen": 0x2C,
    "MediaPlay": 0xB3, "MediaNext": 0xB0, "MediaPrev": 0xB1,
    "VolumeUp": 0xAF, "VolumeDown": 0xAE, "VolumeMute": 0xAD,
    "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28,
}
VOLUME_STEPS = 5        # одно нажатие Windows меняет громкость на 2%
EXTENDED = {0xB3, 0xB0, 0xB1, 0xAF, 0xAE, 0xAD, 0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x2C, 0x25, 0x26, 0x27, 0x28, 0x5B}

KEYUP, UNICODE, EXTENDEDKEY = 0x2, 0x4, 0x1


class _Keyboard(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("extra", ctypes.c_size_t)]


class _Mouse(ctypes.Structure):  # нужна только для правильного размера INPUT
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("data", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Union(ctypes.Union):
    _fields_ = [("ki", _Keyboard), ("mi", _Mouse)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _Union)]


def _send(events):
    """events: список (vk, scan, flags)."""
    if not events:
        return
    array = (_Input * len(events))(*[
        _Input(1, _Union(ki=_Keyboard(vk, scan, flags, 0, 0)))
        for vk, scan, flags in events])
    sent = ctypes.windll.user32.SendInput(len(events), array, ctypes.sizeof(_Input))
    if sent != len(events):
        raise OSError(tr("Windows не приняла нажатие клавиш. Возможно, активное окно запущено от "
                         "имени администратора."))


def key_codes(combo):
    """'Ctrl+Shift+T' -> [0x11, 0x10, 0x54]. ValueError, если клавиша неизвестна."""
    *mods, key = combo.split("+")
    try:
        return [MODIFIERS[m] for m in mods] + [KEYS[key]]
    except KeyError as e:
        raise ValueError(tr("Неизвестная клавиша: {0}", e.args[0])) from None


def press(combo):
    codes = key_codes(combo)

    def flags(vk):
        return EXTENDEDKEY if vk in EXTENDED else 0

    _send([(vk, 0, flags(vk)) for vk in codes]
          + [(vk, 0, flags(vk) | KEYUP) for vk in reversed(codes)])


def type_text(text):
    data = text.replace("\r\n", "\n").replace("\n", "\r").encode("utf-16-le")
    units = [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]
    _send([(0, u, UNICODE | f) for u in units for f in (0, KEYUP)])


def open_target(target):
    target = os.path.expandvars(target.strip().strip('"'))
    is_site = re.match(r"^[\w-]+(\.[\w-]+)+([/?#:].*)?$", target)
    if is_site and not os.path.exists(target):
        target = "https://" + target
    os.startfile(target)


BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe",
            "browser.exe", "vivaldi.exe", "arc.exe"}  # browser.exe = Яндекс Браузер


def foreground_program():
    """Имя файла программы, окно которой сейчас впереди, например 'chrome.exe'."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.GetForegroundWindow.restype = wintypes.HWND
    kernel32.OpenProcess.restype = wintypes.HANDLE
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(user32.GetForegroundWindow()), ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buffer, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        ok = kernel32.QueryFullProcessImageNameW(
            wintypes.HANDLE(handle), 0, buffer, ctypes.byref(size))
        return os.path.basename(buffer.value).lower() if ok else ""
    finally:
        kernel32.CloseHandle(wintypes.HANDLE(handle))


def _closable_window():
    """Название программы впереди. ValueError, если закрывать нечего."""
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user32.GetForegroundWindow()
    # на рабочем столе Alt+F4 предложил бы выключить компьютер
    if not hwnd or system.window_class(hwnd) in (
            "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        raise ValueError(tr("нет открытого окна, которое можно закрыть"))
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    if pid.value == os.getpid():
        raise ValueError(tr("впереди сама программа жестов, её этим жестом не закрываю"))
    return system.program_title(foreground_program())


def describe(action, code=None):
    """Что делает команда. code: язык, по умолчанию выбранный."""
    kind, value = action["type"], action["value"]
    if kind == "builtin":
        return tr(BUILTIN[value][0], code=code)
    if kind == "open":
        name = value if "://" in value else os.path.basename(value.rstrip("\\/")) or value
        return tr("Открыть {0}", name, code=code)
    if kind == "keys":
        return tr("Нажать {0}", value, code=code)
    return tr("Напечатать «{0}»", value if len(value) <= 30 else value[:30] + "…", code=code)


def title(command):
    """Название для показа. Имя, которое придумала программа, переводится, имя пользователя нет."""
    name, action = command["name"], command.get("action")
    if action and name in [describe(action, code) for code in LANGUAGES]:
        return describe(action)
    return name


def validate(action):
    """Текст ошибки или None."""
    kind, value = action["type"], action["value"]
    if kind == "open" and not value.strip():
        return tr("Укажите программу, файл или сайт.")
    if kind == "text" and not value:
        return tr("Введите текст, который нужно печатать.")
    return None


def _switch_desktop(value):
    """Соседний рабочий стол по кругу: за последним снова первый."""
    place = system.desktops()
    if place and place[1] < 2:
        raise ValueError(tr("рабочий стол пока один, второй создаёт Ctrl+Win+D"))
    times = 1
    if place and place[0] == (0 if value == "prev_desktop" else place[1] - 1):
        value = "next_desktop" if value == "prev_desktop" else "prev_desktop"
        times = place[1] - 1
    for _ in range(times):
        press(BUILTIN[value][1])


def perform(action):
    """Выполняет всё, кроме 'sleep' и 'pause': ими управляет само приложение.

    Возвращает имя закрытой программы, если команда закрывает окно.
    """
    kind, value = action["type"], action["value"]
    if value in ("close_window", "Alt+F4") and kind != "text":
        title = _closable_window()
        press("Alt+F4")
        return title
    if kind == "open":
        open_target(value)
    elif kind == "keys":
        press(value)
    elif kind == "text":
        type_text(value)
    elif value == "close_all_tabs" and foreground_program() not in BROWSERS:
        # в редакторах и других программах то же сочетание закрыло бы их окно
        raise ValueError(tr("сначала откройте окно браузера"))
    elif value in ("next_desktop", "prev_desktop"):
        _switch_desktop(value)
    elif value == "lock":
        if not ctypes.windll.user32.LockWorkStation():
            raise OSError(tr("Windows не дала заблокировать экран"))
    else:
        for _ in range(VOLUME_STEPS if value in ("volume_up", "volume_down") else 1):
            press(BUILTIN[value][1])
