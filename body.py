"""Сложенные ладони по модели тела: она видит кисти, даже когда они закрывают друг друга."""
import threading

import cv2
import models  # noqa: F401  до mediapipe
import mediapipe as mp
import numpy as np

WIDTH = 640         # модели хватает уменьшенного кадра
NEAR_SEC = 0.06     # кисти видны: не реже 10 проверок в секунду, иначе ладони срабатывают позже
FAR_SEC = 0.15      # кистей нет: модель дорогая, проверяем реже


def joined_hands(marks, width, height):
    """Положение кистей в ширинах плеч. {}: человек есть, кистей не видно. None: не видно и его."""
    def at(i):
        return np.array([marks[i].x * width, marks[i].y * height])

    # плечи 11 и 12, запястья 15 и 16, указательные пальцы 19 и 20
    if min(marks[11].visibility, marks[12].visibility) < 0.5:
        return None
    if min(marks[19].visibility, marks[20].visibility) < 0.5 or max(marks[19].y, marks[20].y) > 1.02:
        return {}
    shoulders = max(np.linalg.norm(at(11) - at(12)), 1e-6)
    up = min(at(15)[1] - at(19)[1], at(16)[1] - at(20)[1]) / shoulders
    return {"fingers": float(np.linalg.norm(at(19) - at(20)) / shoulders),
            "wrists": float(np.linalg.norm(at(15) - at(16)) / shoulders),
            "up": float(up)}


class BodyWatcher(threading.Thread):
    """Считает в своём потоке, чтобы не замедлять распознавание рук."""

    def __init__(self):
        super().__init__(daemon=True)
        self.wake = threading.Event()
        self.frame = None       # (кадр, время)
        self.result = None      # (время кадра, joined_hands или None)
        self.asked = float("-inf")
        self.running = True
        self.start()

    def sees_hands(self):
        result = self.result
        return bool(result and result[1])

    def look(self, image, now, near=False):
        """Отдаёт кадр, если пора, и возвращает последний готовый ответ. near: руки в кадре."""
        if now - self.asked >= (NEAR_SEC if near or self.sees_hands() else FAR_SEC):
            self.asked = now
            self.frame = (image, now)
            self.wake.set()
        return self.result

    def reset(self):
        self.frame = self.result = None
        self.asked = float("-inf")

    def run(self):
        # каждый кадр заново: слежение сглаживает движение и опаздывает на секунды
        with mp.solutions.pose.Pose(static_image_mode=True, model_complexity=1) as model:
            while self.running:
                self.wake.wait()
                self.wake.clear()
                frame, self.frame = self.frame, None
                if frame is None or not self.running:
                    continue
                image, now = frame
                h, w = image.shape[:2]
                small = cv2.resize(image, (WIDTH, round(WIDTH * h / w)), interpolation=cv2.INTER_AREA)
                found = model.process(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)).pose_landmarks
                self.result = (now, joined_hands(found.landmark, w, h) if found else None)

    def close(self):
        self.running = False
        self.wake.set()
        self.join(3)
