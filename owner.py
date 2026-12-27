"""Кто управляет, если в кадре несколько людей: следим за лицом хозяина."""
import cv2
import models  # noqa: F401  до mediapipe
import mediapipe as mp
import numpy as np

SIMILAR = 0.75        # второе лицо почти такое же крупное: непонятно, кто главный
KEEP_SEC = 3.0        # столько помним хозяина, которого не видно
CROWD_SEC = 3.0       # столько считаем, что рядом есть кто-то ещё
RAISE_SEC = 0.3       # поднятая ладонь выбирает хозяина
REACH = 3.4           # докуда достаёт рука, в ширинах лица
HAND_REACH = 4.0      # то же в длинах ладони, если лица не видно


def make_faces():
    return mp.solutions.face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.5)


def find_faces(faces, frame):
    """Кадр BGR -> [(x середины, y середины, ширина)] в пикселях."""
    h, w = frame.shape[:2]
    small = cv2.resize(frame, (640, round(640 * h / w)), interpolation=cv2.INTER_AREA)
    result = faces.process(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
    boxes = [d.location_data.relative_bounding_box for d in result.detections or []]
    return [((b.xmin + b.width / 2) * w, (b.ymin + b.height / 2) * h, b.width * w)
            for b in boxes if b.width > 0]


def hand_place(pose):
    """(x, y, длина ладони) в пикселях."""
    p = np.asarray(pose["points"], float)
    size = np.mean([np.linalg.norm(p[i] - p[0]) for i in (5, 9, 13, 17)])
    x, y = p[[0, 5, 9, 13, 17]].mean(axis=0)
    return x, y, max(size, 1e-6)


def _is_raised_palm(pose):
    p, w = np.asarray(pose["points"], float), np.asarray(pose["world"], float)
    palm = np.mean([np.linalg.norm(w[i] - w[0]) for i in (5, 9, 13, 17)])
    reach = np.mean([np.linalg.norm(w[i] - w[0]) for i in (8, 12, 16, 20)])
    return reach > 1.5 * palm and p[12][1] < p[0][1]


class Owner:
    def __init__(self):
        self.reset()

    def reset(self):
        self.face = None          # лицо хозяина
        self.others = []          # остальные лица
        self.unclear = False      # два человека, хозяин не выбран
        self.changed = False      # хозяин сменился в этом кадре: начатый жест сбросить
        self.anchor = None        # место руки, если лица не видно
        self._seen = self._anchor_seen = self._crowd = float("-inf")
        self._raised = None       # (номер лица, с какого времени)

    @property
    def crowded(self):
        return bool(self.others)

    def look(self, faces, now):
        """Новые лица в кадре."""
        self.changed = False
        faces = sorted(faces, key=lambda f: -f[2])
        if self.face:
            x, y, w = self.face
            same = [f for f in faces if np.hypot(f[0] - x, f[1] - y) < 1.2 * w
                    and 1 / 1.7 < f[2] / w < 1.7]
            if same:
                self.face = min(same, key=lambda f: np.hypot(f[0] - x, f[1] - y))
                self._seen = now
            elif now - self._seen > KEEP_SEC:
                self.face, self.changed = None, True
            rest = [f for f in faces if f is not self.face]
            if rest:
                self.others, self._crowd = rest, now
            elif now - self._crowd > CROWD_SEC:
                self.others = []
        if self.face is None:
            self.unclear = len(faces) > 1 and faces[1][2] >= SIMILAR * faces[0][2]
            if self.unclear:
                self.others, self._crowd = faces, now
            elif faces:
                self._choose(faces[0], faces, now)
            else:
                self.others = []

    def _choose(self, face, faces, now):
        self.face, self._seen, self.changed = face, now, True
        self.others = [f for f in faces if f is not face]
        self._crowd = now
        self.unclear, self._raised, self.anchor = False, None, None

    def area(self, width):
        """Полоса кадра (слева, справа), где ищем руки. None: весь кадр."""
        if self.unclear or not self.crowded or self.face is None:
            return None
        x, _, w = self.face
        left, right = x - REACH * w, x + REACH * w
        for ox, _, _ in self.others:        # дальше середины между лицами чужое место
            if ox < x:
                left = max(left, (ox + x) / 2)
            else:
                right = min(right, (ox + x) / 2)
        return max(0, int(left)), min(width, int(right))

    def mine(self, hands, width, now):
        """Руки, которые вправе управлять."""
        if self.unclear:
            self._wait_for_palm(hands, now)
            return []
        if self.face:
            area = self.area(width)
            return [h for h in hands if area is None or area[0] <= hand_place(h)[0] <= area[1]]
        # лица нет: держимся первой крупной руки и места вокруг неё
        if self.anchor and now - self._anchor_seen > KEEP_SEC:
            self.anchor = None
        if not hands:
            return []
        places = [hand_place(h) for h in hands]
        if self.anchor is None:
            self.anchor = max(places, key=lambda p: p[2])
        x, y, size = self.anchor
        near = [i for i, p in enumerate(places)
                if np.hypot(p[0] - x, p[1] - y) < HAND_REACH * size and p[2] > size / 2]
        if near:
            best = min(near, key=lambda i: np.hypot(places[i][0] - x, places[i][1] - y))
            self.anchor, self._anchor_seen = places[best], now
        return [hands[i] for i in near]

    def _wait_for_palm(self, hands, now):
        raised = next((h for h in hands if _is_raised_palm(h)), None)
        if raised is None:
            self._raised = None
            return
        x, y, _ = hand_place(raised)
        i = min(range(len(self.others)),
                key=lambda i: np.hypot(self.others[i][0] - x, self.others[i][1] - y))
        if self._raised is None or self._raised[0] != i:
            self._raised = (i, now)
        elif now - self._raised[1] >= RAISE_SEC:
            faces = self.others
            self._choose(faces[i], faces, now)

    def touches_face(self, pose):
        """Рука у самого лица (пьёт, чешется), а не перед камерой."""
        if not self.face:
            return False
        x, y, size = hand_place(pose)
        fx, fy, w = self.face
        return size < 0.8 * w and abs(x - fx) < 0.6 * w and abs(y - fy) < 0.75 * w
