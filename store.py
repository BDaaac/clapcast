"""Хранение команд и настроек, автозапуск."""
import ctypes
import json
import os
import sys
import time
import winreg
from pathlib import Path

from lang import tr

FROZEN = getattr(sys, "frozen", False)      # запущены из .exe
APP_DIR = Path(sys._MEIPASS if FROZEN else __file__).resolve()
APP_DIR = APP_DIR if FROZEN else APP_DIR.parent
DATA_DIR = Path(os.environ.get("GESTURE_HOME") or Path.home() / ".gesture-control")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "GestureControl"

DEFAULTS = {
    "language": "",      # ru | en, пусто: как в Windows
    "camera": 0,
    "clap_peak": 0.20,   # громкость хлопка 0..1
    "sleep_after": 30,   # секунд без руки до выключения камеры
    "camera_name": "",   # номер камеры меняется при переподключении, имя нет
    "double_clap": False,
    "hotkey": "Ctrl+Alt+G",
    "help_hotkey": "Ctrl+Alt+H",
    "banners": "full",   # full | quiet | errors
    "hide_from_share": True,   # баннеров нет на демонстрации экрана и снимках
    "quiet_calls": True,       # во время звонков хлопки не будят камеру
}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(name, data):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = DATA_DIR / (name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DATA_DIR / name)  # сбой при записи не испортит старый файл


COPIES = 5              # столько прошлых версий жестов храним
notices = []            # что рассказать пользователю после загрузки


def _copies():
    return sorted((DATA_DIR / "backups").glob("commands-*.json"))


def _load(name, fallback):
    path = DATA_DIR / name
    if not path.exists():
        return fallback()
    try:
        return _read(path)
    except (OSError, ValueError):
        # испорченный файл не затираем, а откладываем
        os.replace(path, path.with_suffix(".broken.json"))
        return fallback()


def palms_step():
    """Поза «ладони вместе». Точки нужны только для рисунка."""
    palm = _read(APP_DIR / "default_commands.json")[0]["steps"][0]
    return {"kind": "palms", "points": palm["points"], "world": palm["world"]}


def _last_good_commands():
    """Жесты из свежей копии, а если копий нет, то начальные."""
    for path in reversed(_copies()):
        try:
            commands = _read(path)
        except (OSError, ValueError):
            continue
        notices.append(tr("Файл с жестами был повреждён, взял последнюю копию."))
        return commands
    return _read(APP_DIR / "default_commands.json")


def load_commands():
    if not (DATA_DIR / "commands.json").exists():
        return _read(APP_DIR / "default_commands.json")
    return _load("commands.json", _last_good_commands)


def save_commands(commands):
    path = DATA_DIR / "commands.json"
    if path.exists():
        before = path.read_bytes()
        copies = _copies()
        if not copies or copies[-1].read_bytes() != before:
            folder = DATA_DIR / "backups"
            folder.mkdir(exist_ok=True)
            (folder / f"commands-{time.time_ns()}.json").write_bytes(before)
            for old in _copies()[:-COPIES]:
                old.unlink()
    _write("commands.json", commands)


def load_settings():
    saved = _load("settings.json", dict)
    if saved.pop("overlay", True) is False:     # старая галочка «показывать врезки»
        saved.setdefault("banners", "errors")
    return {**DEFAULTS, **saved}


def save_settings(settings):
    _write("settings.json", settings)


def _short(path):
    """Короткое имя 8.3: MediaPipe не понимает кириллицу, а длина команды ограничена."""
    buffer = ctypes.create_unicode_buffer(1024)
    size = ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, 1024)
    return buffer.value if size else str(path)


def autostart_command():
    if FROZEN:
        return f'"{sys.executable}" --hidden'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{_short(pythonw)}" "{_short(APP_DIR / "app.py")}" --hidden'


def autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, RUN_NAME)
        return True
    except FileNotFoundError:
        return False


def set_autostart(enabled):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, autostart_command())
        elif autostart_enabled():
            winreg.DeleteValue(key, RUN_NAME)
