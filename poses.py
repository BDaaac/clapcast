"""Поза руки: извлечение из кадра, сравнение и поиск цепочек поз."""
import math
from collections import deque
from itertools import combinations

import cv2
import models  # noqa: F401  до mediapipe
import mediapipe as mp
import numpy as np
from lang import tr

MATCH = 0.20          # позы ближе этого расстояния считаются одинаковыми
NEAREST_MARGIN = 0.04  # насколько поза может уступать самой похожей
THUMB_WEIGHT = 1.5     # большой палец один против четырёх, поэтому весит больше

NEAR = 0.30            # позы ближе этого легко перепутать: редактор предупредит
STRICT = 0.16          # строже для команд, которые что-то закрывают

STABLE_FRAMES = 2      # кадров подряд, чтобы поверить в позу
STABLE_SEC = 0.06      # и столько времени: на медленной камере кадров меньше
START_SEC = 0.12       # первая поза должна быть намеренной
SHOW_SEC = 0.4         # с такой первой позы показываем подсказку
WRONG_SEC = 0.35       # столько держат не ту позу, прежде чем подсказать
HOLD_SEC = 0.8         # сколько держать жест из одной позы
LOCK_SEC = 1.0         # блокировка посреди разговора обидна: держать дольше, можно передумать
MAX_GAP_SEC = 1.0      # пауза между позами цепочки
COOLDOWN_SEC = 0.4     # пауза между разными командами
REPEAT_SEC = 1.0       # пауза перед повтором той же команды
FAST = 3.0             # рука движется быстрее (ладоней в секунду): это не начало жеста
MIN_SIZE = 0.03        # ладонь мельче этой доли кадра слишком далеко
MISS_FRAMES = 2        # столько кадров подряд рука может пропасть или смазаться
MAX_SAMPLES = 8        # вариантов одной позы, запомненных при съёмке

BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
         (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15),
         (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]


def make_hands(static=False, count=1):
    return mp.solutions.hands.Hands(
        static_image_mode=static, max_num_hands=count,
        min_detection_confidence=0.6 if count == 1 else 0.4,    # руки ребром видно хуже
        min_tracking_confidence=0.6 if count == 1 else 0.4)


def detect_all(hands, frame):
    """Кадр BGR -> список рук {"points": 21x2 в пикселях, "world": 21x3 в метрах}."""
    result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    if not result.multi_hand_landmarks:
        return []
    h, w = frame.shape[:2]
    return [{"points": [[p.x * w, p.y * h] for p in flat.landmark],
             "world": [[p.x, p.y, p.z] for p in world.landmark],
             "side": side.classification[0].label}
            for flat, world, side in zip(result.multi_hand_landmarks,
                                         result.multi_hand_world_landmarks,
                                         result.multi_handedness)]


def detect(hands, frame):
    """Первая рука в кадре или None."""
    return next(iter(detect_all(hands, frame)), None)


def pose_from_file(path):
    """Поза с фотографии. ValueError с понятным текстом, если не вышло."""
    try:
        image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    except (OSError, cv2.error):
        image = None
    if image is None:
        raise ValueError(tr("Не удалось открыть файл как фото. Подойдут JPG, PNG, WEBP и BMP."))
    scale = 1280 / max(image.shape[:2])
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    with make_hands(static=True) as hands:
        pose = detect(hands, image)
    if pose is None:
        raise ValueError(tr("На фото не видно руки. Нужна вся кисть целиком, крупно и при хорошем свете."))
    return pose


def features(pose):
    """Признаки, не зависящие от размера, места в кадре и того, левая рука или правая."""
    w = np.asarray(pose["world"], float)
    p = np.asarray(pose["points"], float)

    def d(a, b):
        return np.linalg.norm(w[a] - w[b])

    palm = max(np.mean([d(0, i) for i in (5, 9, 13, 17)]), 1e-6)
    lengths = [d(0, tip) for tip in (8, 12, 16, 20)]              # пальцы выпрямлены?
    lengths += [d(4, 17), d(4, 8), d(8, 12), d(12, 16), d(16, 20)]  # большой палец и щели

    # отставлен ли большой палец: без этого кулак и 👍 почти неотличимы
    lengths += [THUMB_WEIGHT * d(4, 6), THUMB_WEIGHT * d(4, 10)]

    def up(a, b):  # направление на экране: отличает 👍 от 👎
        v = p[b] - p[a]
        return v[1] / max(np.linalg.norm(v), 1e-6)

    return np.array([x / palm for x in lengths] + [0.5 * up(0, 9), 0.5 * up(2, 4)])


def distance(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


def is_palms(step):
    """Особая поза «ладони вместе»: её узнаёт PalmsTogether, а не сравнение точек."""
    return step.get("kind") == "palms"


def same_pose(a, b):
    if is_palms(a) or is_palms(b):
        return is_palms(a) and is_palms(b)
    return distance(features(a), features(b)) < MATCH


def step_features(step):
    """Все запомненные варианты позы: сама поза и кадры, снятые вместе с ней."""
    return np.array([features(p) for p in [step] + step.get("samples", [])])


def step_distance(a, b):
    """Насколько похожи две сохранённые позы. «Ладони вместе» похожи только на себя."""
    if is_palms(a) or is_palms(b):
        return 0.0 if is_palms(a) and is_palms(b) else 1.0
    return _features_distance(step_features(a), step_features(b))


def _features_distance(a, b):
    return float(np.sqrt(np.mean((a[:, None] - b[None]) ** 2, axis=2)).min())


def closes_something(command):
    """Команда закрывает окно: случайное срабатывание обиднее всего."""
    action = command.get("action") or {}
    return action.get("value") in ("close_window", "close_all_tabs", "close_tab", "Alt+F4")


def needs_hold(command):
    """Команда выбрасывает из работы: срабатывает, только если жест подержать."""
    return (command.get("action") or {}).get("value") == "lock"


def conflict(command, others):
    """С каким сохранённым жестом легко перепутать новый: (команда, пояснение) или None."""
    new = command["steps"]
    for other in others:
        old = other["steps"]
        if not other["enabled"] or not old or not new:
            continue
        table = [step_distance(a, b) for a, b in zip(new, old)]
        if len(new) != len(old):
            if max(table) < MATCH:
                return other, tr("один жест начинается так же, как другой целиком")
        elif max(table) < NEAR:
            return other, tr("все позы почти одинаковые")
    return None


def quality(pose, width, height):
    """Годится ли рука для начала жеста: None, "far" (далеко) или "edge" (за краем кадра)."""
    p = np.asarray(pose["points"], float)
    size = np.mean([np.linalg.norm(p[i] - p[0]) for i in (5, 9, 13, 17)])
    if size < MIN_SIZE * width:
        return "far"
    if p.min() < 0 or p[:, 0].max() > width or p[:, 1].max() > height:
        return "edge"
    return None


def build_step(poses):
    """Собирает позу из нескольких кадров съёмки. None, если рука двигалась или пропадала."""
    if len(poses) < 5:
        return None
    f = np.array([features(p) for p in poses])
    table = np.sqrt(np.mean((f[:, None] - f[None]) ** 2, axis=2))
    center = int(np.argmin(table.sum(axis=1)))        # самый типичный кадр
    good = [i for i in range(len(poses)) if i != center and table[center, i] < MATCH / 2]
    if len(good) + 1 < 0.7 * len(poses):
        return None
    picks = [good[i] for i in np.linspace(0, len(good) - 1, min(MAX_SAMPLES, len(good))).astype(int)]
    return {**poses[center], "samples": [poses[i] for i in picks]}


class _Track:
    """Прогресс одного жеста."""

    def __init__(self, command):
        self.id = command["id"]
        self.strict = closes_something(command)
        self.hold = LOCK_SEC if needs_hold(command) else HOLD_SEC
        self.steps = [step_features(s) for s in command["steps"]]
        self.armed = True
        self.quiet_until = float("-inf")
        self.reset()

    def reset(self):
        self.index = 0
        self.count = 0
        self.misses = 0
        self.since = 0.0
        self.started = 0.0      # когда показали первую позу
        self.last_seen = None
        self.progress = 0.0
        self.best = 9.0         # самое точное совпадение текущей позы
        self.score = 0.0        # сумма совпадений: спор решает более точный жест

    def distances(self, f):
        return [float(np.sqrt(np.mean((s - f) ** 2, axis=1)).min()) for s in self.steps]

    @property
    def shown_sec(self):
        """Сколько уже держат начатый жест."""
        return self.last_seen - self.started if self.index else 0.0

    def update(self, matched, dist, now, can_start=True):
        """matched[i]: похожа ли рука сейчас на позу i. True = жест завершён."""
        if not self.armed:
            # после команды жест нужно отпустить, прежде чем начинать заново
            self.armed = not matched[0]
            return False
        if now < self.quiet_until:
            return False

        if self.index and matched[self.index - 1] and not matched[self.index]:
            self.last_seen = now
        here = matched[self.index] and (can_start or self.index)
        if here:
            if self.count == 0:
                self.since = now
                self.best = 9.0
            self.count += 1
            self.misses = 0
            self.best = min(self.best, dist[self.index])
        elif self.count and self.misses < MISS_FRAMES:
            self.misses += 1      # смазанный кадр не обрывает жест
            return False
        else:
            self.count = self.misses = 0
            if self.index and now - self.last_seen > MAX_GAP_SEC:
                self.reset()
            self.progress = self.index / len(self.steps)
            return False

        if self.index and self.since - self.last_seen > MAX_GAP_SEC:
            self.reset()
            return False
        held = now - self.since
        if len(self.steps) == 1:
            self.progress = min(held / self.hold, 1.0)
            self.score = self.best
            return self.count >= STABLE_FRAMES and self.progress >= 1
        if self.count >= STABLE_FRAMES and held >= (STABLE_SEC if self.index else START_SEC) - 1e-6:
            if self.index == 0:
                self.started = self.since
            self.score += self.best
            self.index += 1
            self.count = 0
            self.last_seen = now
        self.progress = self.index / len(self.steps)
        return self.index == len(self.steps)


class PalmsTogether:
    """Две открытые ладони сошлись: срабатывает почти сразу.

    С hold команда ждёт столько секунд от касания, и если руки развести, она отменяется.

    Сложенные руки закрывают друг друга, и камера видит одну руку или ни одной.
    Поэтому есть два пути: руки сближались и сошлись (или пропали рядом друг с другом)
    либо камера прямо видит левую и правую ладонь вплотную.
    Все расстояния в длинах ладони. Третий путь надёжнее всех: модель тела видит,
    что кисти рядом, даже когда ладони повёрнуты к камере ребром (расстояния в ширинах плеч).
    """

    APART = 1.1        # дальше этого руки врозь
    TOUCH = 0.9        # ближе этого руки вместе
    PRESSED = 0.6      # так близко ладони бывают, только если сложены
    LOST_ONE = 2.0     # с такого расстояния руки могли сойтись между кадрами
    LOST_BOTH = 1.25
    MIDDLE = 0.55      # одна видимая рука должна быть там, где ладони сошлись
    SAME_SIZE = 1.6    # руки одного человека примерно на одном расстоянии от камеры
    CLOSING = 0.3      # на сколько руки должны сблизиться
    MEMORY_SEC = 2.5   # за какое время
    STAY_SEC = 0.2     # хлопок отскакивает раньше, сложенные ладони остаются
    STAY_DIRECT = 0.3  # то же, если камера не видела, как руки сходились
    CLAP_SEC = 0.5     # после звука хлопка ждём столько
    BODY_JOINED = 0.5  # пальцы рядом: модель ошибается на полширины кисти
    BODY_WRISTS = 0.85 # запястья при сложенных ладонях чуть шире пальцев
    BODY_APART = 0.65  # пальцы врозь
    BODY_UP = 0.08     # пальцы смотрят вверх, а не лежат на столе
    BODY_SEC = 0.6     # столько ладони остаются сложенными
    SPREAD_SEC = 3.0   # за столько до этого руки должны быть подняты и разведены
    BODY_GAP_SEC = 0.25   # один неудачный кадр не обрывает жест
    REARM_SEC = 0.5    # руки убраны: жест снова готов

    def __init__(self, hold=0.0):
        self.hold = hold
        self.armed = True
        self.clap_until = float("-inf")
        self.seen_at = float("-inf")    # когда руки последний раз были вместе
        self.body_time = None       # какой ответ модели тела уже учтён
        self.spread_at = float("-inf")     # когда руки последний раз были подняты и разведены
        self.early = None           # с какого времени сложены, хотя не расходились
        self.reset()

    def reset(self):
        self.gaps = deque()     # (время, расстояние) для открытых ладоней
        self.last = None        # (середина, длина ладони, расстояние)
        self.count = 0
        self.since = 0.0
        self.progress = 0.0
        self.body_count = 0
        self.body_since = self.body_seen = 0.0
        self.held_from = None   # ладони сложены, ждём, не передумает ли человек
        self.held_seen = 0.0

    def spread(self, now):
        """Руки недавно развели. Без этого телефон в руках или руки у подбородка похожи на жест."""
        return now - self.spread_at < self.SPREAD_SEC

    @property
    def busy(self):
        """Ладони складываются: другие жесты пока не ищем."""
        return bool(self.count or self.body_count or not self.armed)

    def _body(self, body, separate):
        """Новый ответ модели тела. True: ладони сложены достаточно долго.

        separate: модель рук прямо видит две кисти не вместе, ей верим больше.
        """
        if body is None or body[0] == self.body_time:
            return False
        now, hands = self.body_time, _ = body
        if (hands and not separate and hands["fingers"] < self.BODY_JOINED and hands["wrists"] < self.BODY_WRISTS
                and hands["up"] > self.BODY_UP):
            if not self.armed:
                self.seen_at = now
            if not self.body_count and not self.spread(now):
                self.early = self.early or now
                return False
            if not self.body_count:
                self.body_since = now
            self.body_count += 1
            self.body_seen = now
            return self.body_count >= 4 and now - self.body_since >= self.BODY_SEC
        self.early = None
        # пропавшие из кадра или лежащие на столе кисти разведёнными не считаем
        if hands and hands["fingers"] > self.BODY_APART and hands["up"] > self.BODY_UP:
            self.spread_at = now
        if now - self.body_seen > self.BODY_GAP_SEC:
            self.body_count = 0
        return False

    def waits_apart(self, now):
        """Ладони сложены сразу после хлопка: подсказываем, что их нужно развести."""
        return self.armed and self.early is not None and now - self.early > 1.5

    def heard_clap(self, now):
        self.clap_until = now + self.CLAP_SEC

    @staticmethod
    def _measure(pose):
        p, w = np.asarray(pose["points"], float), np.asarray(pose["world"], float)
        size = np.mean([np.linalg.norm(p[i] - p[0]) for i in (5, 9, 13, 17)])
        palm = np.mean([np.linalg.norm(w[i] - w[0]) for i in (5, 9, 13, 17)])
        reach = np.mean([np.linalg.norm(w[i] - w[0]) for i in (8, 12, 16)])
        return p[[0, 5, 9, 13, 17]].mean(axis=0), max(size, 1e-6), reach > 1.15 * palm

    def _together(self, hands):
        """(вместе ли руки, видна ли пара напрямую, расстояние между открытыми ладонями)."""
        if len(hands) > 2:      # одна рука иногда находится дважды: берём самые далёкие
            hands = max(combinations(hands, 2),
                        key=lambda two: math.dist(two[0]["points"][9], two[1]["points"][9]))
        seen = [self._measure(h) for h in hands]
        if len(seen) == 2:
            (a, size_a, open_a), (b, size_b, open_b) = seen
            size = max(size_a, size_b)
            if size > self.SAME_SIZE * min(size_a, size_b):
                return False, False, None       # руки разных людей
            gap = float(np.linalg.norm(a - b) / size)
            self.last = ((a + b) / 2, size, gap)
            sides = {h.get("side") for h in hands}
            both = open_a and open_b
            direct = both and sides == {"Left", "Right"} and 0.1 < gap < self.PRESSED
            return gap < self.TOUCH, direct, gap if both else None
        if self.last is None:
            return False, False, None
        middle, size, gap = self.last
        if seen:
            near = np.linalg.norm(seen[0][0] - middle) < self.MIDDLE * size
            return bool(near and gap < self.LOST_ONE), False, None
        return gap < self.LOST_BOTH, False, None

    def update(self, hands, now, body=None):
        together, direct, gap = self._together(hands)
        if gap is not None and gap > self.APART:
            self.spread_at = now
        if self.held_from is not None:
            return self._holding(hands, together, body, now)
        if self._body(body, len(hands) > 1 and not together) and self.armed:
            return self._joined(self.body_since, now)
        if gap is not None:
            self.gaps.append((now, gap))
        while self.gaps and now - self.gaps[0][0] > self.MEMORY_SEC:
            self.gaps.popleft()
        if not self.armed:
            # одно сложение = одна команда: руки нужно развести или убрать
            if hands and together:
                self.seen_at = now
            if (gap is not None and gap > self.APART) or now - self.seen_at > self.REARM_SEC:
                self.armed = True
                self.reset()
                if gap is not None:
                    self.gaps.append((now, gap))
            return False
        widest = max((g for _, g in self.gaps), default=0.0)
        closed = (together and widest > self.APART
                  and widest - self.last[2] > self.CLOSING)
        if not (closed or (direct and (self.count or self.spread(now)))):
            self.count, self.progress = 0, 0.0
            if not self.gaps and not hands:
                self.last = None
            return False
        if not self.count:
            self.since = now
        self.count += 1
        need = self.STAY_SEC if closed else self.STAY_DIRECT
        self.progress = min((now - self.since) / need, 1.0)
        if self.count < 3 or self.progress < 1 or now < self.clap_until:
            return False
        return self._joined(self.since, now)

    def _joined(self, since, now):
        """Ладони точно сложены, с момента since."""
        if now - since >= self.hold:
            return self._fire(now)
        self.held_from, self.held_seen = since, now
        self.progress = (now - since) / self.hold
        return False

    def _holding(self, hands, together, body, now):
        marks = body[1] if body else None
        if len(hands) > 1 or marks is None:
            still = together
        elif marks:
            still = marks["fingers"] < self.BODY_APART and (bool(hands) or marks["up"] > self.BODY_UP)
        else:                       # человек виден, а кистей нет: руки опустил
            still = bool(hands) and together
        if still:
            self.held_seen = now
        elif now - self.held_seen > self.BODY_GAP_SEC:
            self.reset()            # передумал
            return False
        self.progress = min((now - self.held_from) / self.hold, 1.0)
        return still and self.progress >= 1 and self._fire(now)

    def _fire(self, now):
        self.reset()
        self.armed, self.spread_at = False, float("-inf")
        self.seen_at = now
        return True


# candidates: [(id, пройдено поз)] начатых жестов; shown: пора ли их показывать; wrong: не та поза
IDLE = {"command": None, "step": 0, "progress": 0.0,
        "candidates": [], "shown": False, "wrong": False}


class Matcher:
    """Получает позу каждого кадра и сообщает, какая команда сработала."""

    def __init__(self, commands):
        active = [c for c in commands if c["enabled"] and c["steps"]]
        usual = [c for c in active if not is_palms(c["steps"][0])]
        self.tracks = [_Track(c) for c in usual]
        palms = next((c for c in active if is_palms(c["steps"][0])), None)
        self.palms_id = palms["id"] if palms else None
        self.palms = PalmsTogether(LOCK_SEC if palms and needs_hold(palms) else 0.0)
        self.quiet_until = float("-inf")
        self.status = IDLE     # самый продвинувшийся жест, для подсказок на экране
        self.known = False     # видна знакомая поза: камеру не выключаем
        self.before = None     # (x, y, длина ладони, время)
        self.wrong_since = None
        # почти одинаковые позы разных жестов не соперничают: оба жеста продолжаются
        # признаки каждой позы считаем один раз: пар поз много
        steps = [None if is_palms(s) else step_features(s) for c in usual for s in c["steps"]]
        self.rivals = np.array([[(a is not b) if a is None or b is None else _features_distance(a, b) >= MATCH
                                 for b in steps] for a in steps]).reshape(len(steps), len(steps))

    @property
    def needs_two_hands(self):
        return self.palms_id is not None

    def reset(self):
        """Начатые жесты забыты, например когда рука сменилась на чужую."""
        for track in self.tracks:
            track.reset()
        self.palms.reset()
        self.palms.spread_at, self.palms.early = float("-inf"), None
        self.status, self.before, self.wrong_since = IDLE, None, None

    def _is_calm(self, pose, now):
        """Рука не летит через кадр."""
        p = np.asarray(pose["points"], float)
        x, y = p[[0, 5, 9, 13, 17]].mean(axis=0)
        size = max(np.mean([np.linalg.norm(p[i] - p[0]) for i in (5, 9, 13, 17)]), 1e-6)
        before, self.before = self.before, (x, y, size, now)
        if before is None or not 0 < now - before[3] < 0.3:
            return True
        return np.hypot(x - before[0], y - before[1]) / size / (now - before[3]) < FAST

    def update(self, pose, now, hands=(), clean=True, body=None):
        """Возвращает id сработавшей команды или None.

        body: (время, положение кистей) от модели тела. hands: все руки хозяина. clean: рука целиком в кадре, близко и не у лица.
        """
        done = []
        if self.needs_two_hands:
            if self.palms.update(hands, now, body):
                done.append((False, 0.0, self.palms_id))
            if self.palms.busy:
                pose = None     # сложенные руки легко принять за другую позу
        if pose is None:
            dist = [[9.0] * len(t.steps) for t in self.tracks]
            can_start = False
        else:
            f = features(pose)
            dist = [t.distances(f) for t in self.tracks]
            can_start = self._is_calm(pose, now) and clean
        flat = np.array([x for row in dist for x in row])
        matches, i = [], 0
        for track, row in zip(self.tracks, dist):
            found = []
            for x in row:
                rival = flat[self.rivals[i]].min(initial=9.0)
                found.append(x <= (min(STRICT, rival) if track.strict
                                   else min(MATCH, rival + NEAREST_MARGIN)))
                i += 1
            matches.append(found)

        for track, matched, row in zip(self.tracks, matches, dist):
            if track.update(matched, row, now, can_start):
                done.append((track.strict, track.score, track.id))
        if now < self.quiet_until:
            done = []
            for track in self.tracks:
                track.reset()
        # из двух похожих жестов выбираем безобидный, потом более точный
        fired = min(done)[2] if done else None

        self._describe(pose, matches, hands, now)
        if fired:
            self.status = {**IDLE, "command": fired, "progress": 1.0}
            self.quiet_until = now + COOLDOWN_SEC
            for track, matched in zip(self.tracks, matches):
                track.reset()
                track.armed = not matched[0]
                if track.id == fired:
                    track.quiet_until = now + REPEAT_SEC
        self.known = bool(fired or self.palms.count or self.palms.body_count
                          or (clean and any(m for row in matches for m in row)))
        return fired

    def _describe(self, pose, matches, hands, now):
        lead = max(self.tracks, key=lambda t: (t.progress, t.index), default=None)
        if self.palms.progress:
            self.status = {**IDLE, "command": self.palms_id, "progress": self.palms.progress}
            self.wrong_since = None
            return
        if lead is None or not lead.progress:
            self.status, self.wrong_since = IDLE, None
            return
        started = [(t, m) for t, m in zip(self.tracks, matches) if 0 < t.index < len(t.steps)]
        familiar = pose is None or not started or any(
            m[t.index] or m[t.index - 1] for t, m in started)
        if familiar:
            self.wrong_since = None
        elif self.wrong_since is None:
            self.wrong_since = now
        two = self.needs_two_hands and len(hands) > 1     # возможно, это ладони вместе
        self.status = {
            "command": lead.id, "step": lead.index, "progress": lead.progress,
            "candidates": [] if two else [(t.id, t.index) for t, _ in started],
            "shown": not two and any(t.shown_sec >= SHOW_SEC for t, _ in started),
            "wrong": self.wrong_since is not None and now - self.wrong_since >= WRONG_SEC}
