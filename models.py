"""MediaPipe не открывает свои модели по пути с русскими буквами. Даём ему путь без них."""
import ctypes
import os
import shutil

import light  # noqa: F401  до mediapipe
from mediapipe.python import solution_base


def ascii_root(root, spare=None):
    """root, его короткое имя 8.3 или копия моделей в общей папке Windows."""
    if root.isascii():
        return root
    buffer = ctypes.create_unicode_buffer(1024)
    size = ctypes.windll.kernel32.GetShortPathNameW(root, buffer, 1024)
    if 0 < size < 1024 and buffer.value.isascii():
        return buffer.value
    # на этом диске коротких имён нет
    spare = spare or os.path.join(os.environ.get("PROGRAMDATA", "C:\\ProgramData"), "Gestures")
    shutil.copytree(os.path.join(root, "mediapipe", "modules"),
                    os.path.join(spare, "mediapipe", "modules"), dirs_exist_ok=True)
    return spare


_here = os.path.abspath(solution_base.__file__)
_root = os.sep.join(_here.split(os.sep)[:-3])
# отсюда MediaPipe отсчитывает папку с моделями
solution_base.__file__ = os.path.join(ascii_root(_root), "mediapipe", "python", "solution_base.py")
