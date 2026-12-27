"""Экономия памяти. Импортировать раньше numpy и mediapipe."""
import ctypes
import os
import sys
import types

# математическая библиотека иначе резервирует по 30 МБ на каждое ядро процессора
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


def _skip_plotting():
    """MediaPipe тянет за собой matplotlib ради графиков, которые нам не нужны."""
    if "matplotlib" not in sys.modules:
        package = types.ModuleType("matplotlib")
        package.__path__ = []
        package.pyplot = types.ModuleType("matplotlib.pyplot")
        sys.modules["matplotlib"] = package
        sys.modules["matplotlib.pyplot"] = package.pyplot


_skip_plotting()


def release():
    """Отдаёт Windows память, которая до следующего хлопка не понадобится."""
    kernel32 = ctypes.windll.kernel32
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.EmptyWorkingSet(ctypes.c_void_p(kernel32.GetCurrentProcess()))
