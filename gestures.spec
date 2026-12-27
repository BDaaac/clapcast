# Сборка: build.bat. Папка, а не один файл: так быстрее старт и меньше памяти.
from PyInstaller.utils.hooks import collect_data_files

KEEP = ("hand_landmark", "palm_detection", "pose_detection", "pose_landmark", "face_detection")
models = [d for d in collect_data_files("mediapipe", includes=["modules/**/*.tflite", "modules/**/*.binarypb",
                                                         "modules/**/*.txt"])
          if any(k in d[0] for k in KEEP)]

a = Analysis(
    ["app.py"],
    datas=models + [("assets", "assets"), ("default_commands.json", ".")],
    hiddenimports=["selfcheck"],
    excludes=["matplotlib", "scipy", "jax", "jaxlib", "tkinter", "pytest", "PIL", "IPython",
              "tensorflow", "pandas"],
)
a.binaries = [b for b in a.binaries if "opencv_videoio_ffmpeg" not in b[0]]   # видеофайлы не читаем
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Gestures", console=False,
          icon="launcher/icon.ico", upx=False)
COLLECT(exe, a.binaries, a.datas, name="Gestures", upx=False)
