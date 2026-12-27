"""Проверка сборки: Gestures.exe --check отчёт.txt. Камеру и микрофон не включает."""
import json
import sys
import traceback
from lang import tr


def run(report):
    lines = []

    def step(name, work):
        try:
            lines.append(f"OK {name}: {work()}")
        except Exception:
            lines.append(f"FAIL {name}: {traceback.format_exc()}")

    def body():
        import cv2
        import mediapipe as mp
        import numpy as np
        import store
        from body import joined_hands
        picture = cv2.imdecode(np.fromfile(store.APP_DIR / "assets/selfcheck.webp", np.uint8),
                               cv2.IMREAD_UNCHANGED)
        alpha = picture[..., 3:] / 255                  # рисунок на сером кадре камеры
        picture = (picture[..., :3] * alpha + 170 * (1 - alpha)).astype(np.uint8)
        picture = cv2.resize(picture, (round(picture.shape[1] * 720 / picture.shape[0]), 720),
                             interpolation=cv2.INTER_AREA)
        side = max(0, (1280 - picture.shape[1]) // 2)
        picture = cv2.copyMakeBorder(picture, 0, 0, side, side, cv2.BORDER_CONSTANT,
                                     value=(170, 170, 170))
        with mp.solutions.pose.Pose(static_image_mode=True, model_complexity=1) as model:
            found = model.process(cv2.cvtColor(picture, cv2.COLOR_BGR2RGB)).pose_landmarks
        h, w = picture.shape[:2]
        hands = joined_hands(found.landmark, w, h)
        assert hands and hands["fingers"] < 0.5, hands
        return json.dumps(hands)

    def hands():
        import numpy as np
        import owner
        import poses
        blank = np.zeros((720, 1280, 3), np.uint8)
        for make in (poses.make_hands, lambda: poses.make_hands(count=2), owner.make_faces):
            with make() as model:
                model.process(blank)
        return tr("модели рук и лица загружены")

    def sound():
        import sounddevice as sd
        return tr("устройств звука {0}", len(sd.query_devices()))

    def pictures():
        import skin
        from PySide6.QtGui import QPixmap
        files = sorted(skin.ASSETS.glob("*.webp"))
        assert files and not any(QPixmap(str(f)).isNull() for f in files)
        return tr("картинок {0}", len(files))

    def devices():
        import system
        return f"{system.cameras()} {system.fast_cameras()}"

    for name, work in (("body", body), ("hands", hands), ("sound", sound),
                       ("pictures", pictures), ("cameras", devices)):
        step(name, work)
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return int(any(line.startswith("FAIL") for line in lines)) or int("matplotlib.artist" in sys.modules)
