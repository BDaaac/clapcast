"""Рисует картинки для README на двух языках тем же кодом, что и сама программа.

python docs/make_art.py [папка] [en|ru]
"""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QPolygonF, QRegion
from PySide6.QtWidgets import QApplication

import skin
import store
from hand import draw_hand, lerp_pose
from skin import CYAN, INK, NIGHT, PAPER, PINK, WHITE, YELLOW

FPS = 14
MS = round(1000 / FPS)
CRIMSON = "#7d1a1c"
PALM, FIST = json.loads((ROOT / "default_commands.json").read_text(encoding="utf-8"))[0]["steps"]
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
         (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]

TEXT = {
    "en": {
        "wait": "WAITING FOR A CLAP", "active": "SHOW A SIGN", "clap": "CLAP!",
        "wake": ("HEARD YOU!", "Camera is on"), "done": ("DONE!", "All windows minimized"),
        "fail": ("MISSED!", "Open a browser window first"),
        "mic": "MICROPHONE", "cam": "CAMERA",
        "button": ("CLAP HERE", "wake the camera"), "cast": "CAST",
        "signs": {"minimize": ("PALM, THEN FIST", "minimize all windows"),
                  "shot": ("PEACE SIGN", "screenshot an area"),
                  "lock": ("PALMS TOGETHER", "lock the computer"),
                  "miss": ("ONE FINGER", "close all tabs, but no browser is open")},
        "locked": "LOCKED",
        "titles": {"try": "TRY IT RIGHT HERE", "crew": "MEET THE CAST", "spells": "WHAT YOU CAN CAST",
                   "app": "THE REAL THING", "run": "INSTALL", "honest": "THE FINE PRINT"},
        "crew": {"iris": ("IRIS", "HEARS THE CLAP"), "reina": ("REINA", "READS YOUR HANDS"),
                 "akira": ("AKIRA", "PANICS FOR YOU")},
    },
    "ru": {
        "wait": "ЖДУ ХЛОПОК", "active": "ПОКАЖИ ЖЕСТ", "clap": "ХЛОП!",
        "wake": ("СЛЫШУ!", "Включаю камеру"), "done": ("ЕСТЬ!", "Все окна свёрнуты"),
        "fail": ("МИМО!", "Сначала откройте окно браузера"),
        "mic": "МИКРОФОН", "cam": "КАМЕРА",
        "button": ("ХЛОПНИ ЗДЕСЬ", "и камера проснётся"), "cast": "ПОКАЗАТЬ",
        "signs": {"minimize": ("ЛАДОНЬ, ПОТОМ КУЛАК", "свернуть все окна"),
                  "shot": ("ЗНАК V", "скриншот области"),
                  "lock": ("ЛАДОНИ ВМЕСТЕ", "заблокировать компьютер"),
                  "miss": ("ОДИН ПАЛЕЦ", "закрыть вкладки, но браузер не открыт")},
        "locked": "ЗАБЛОКИРОВАНО",
        "titles": {"try": "ПОПРОБУЙ ПРЯМО ЗДЕСЬ", "crew": "ДЕЙСТВУЮЩИЕ ЛИЦА", "spells": "ЧТО МОЖНО НАКОЛДОВАТЬ",
                   "app": "КАК ВЫГЛЯДИТ НА ДЕЛЕ", "run": "УСТАНОВКА", "honest": "ЧЕСТНО О МИНУСАХ"},
        "crew": {"iris": ("ИРИС", "СЛЫШИТ ХЛОПОК"), "reina": ("РЕЙНА", "ЧИТАЕТ ЖЕСТЫ"),
                 "akira": ("АКИРА", "ПАНИКУЕТ ЗА ТЕБЯ")},
    },
}


NOTES = {
    "en": {
        "pick": 'Your move. Pick a sign:',
        "minimize": 'The boss-is-coming classic. This one is set up out of the box.',
        "shot": 'In the real app Windows opens its snipping tool and you choose the area.',
        "lock": 'Open both palms, bring them together, walk away.',
        "miss": 'Elsewhere that could close the whole window. So Akira panics, and nothing gets closed.',
        "after": 'After a command the camera waits 10 seconds for another sign, then turns itself off.',
    },
    "ru": {
        "pick": 'Твой ход. Выбирай жест:',
        "minimize": 'Классика на случай «начальник идёт». Этот жест настроен сразу.',
        "shot": 'В самой программе откроются «Ножницы» Windows, и область ты выберешь сам.',
        "lock": 'Раскрыл ладони, сложил, ушёл за чаем.',
        "miss": 'В другой программе это закрыло бы всё окно. Акира паникует, но ничего не трогает.',
        "after": 'После команды камера ещё 10 секунд ждёт следующий жест, потом выключается сама.',
    },
}


def fold(pose, fingers):
    """Ладонь с согнутыми пальцами: 2 = указательный ... 5 = мизинец."""
    out = {k: [list(p) for p in pose[k]] for k in ("points", "world")}
    for f in fingers:
        base = 4 * f - 3
        for pts in out.values():
            root, knuckle = pts[base], pts[base + 1]
            tip = [b - a for a, b in zip(root, knuckle)]
            for j, k in ((1, 0.5), (2, 0.2), (3, -0.3)):
                pts[base + j] = [a + k * d for a, d in zip(root, tip)]
    return out


VICTORY, POINT, PALMS = fold(PALM, [4, 5]), fold(PALM, [3, 4, 5]), store.palms_step()
POSES = {"minimize": [PALM, FIST], "shot": [VICTORY], "lock": [PALMS], "miss": [POINT]}


def ease(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def canvas(w, h, color=None):
    image = QImage(w, h, QImage.Format_ARGB32)
    image.fill(QColor(color) if color else Qt.transparent)
    p = QPainter(image)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
    return image, p


def pil(image):
    image = image.convertToFormat(QImage.Format_RGBA8888)
    return Image.frombytes("RGBA", (image.width(), image.height()), bytes(image.constBits()))


def poly(*points):
    return QPolygonF([QPointF(*q) for q in points])


def label(p, text, x, y, px, color=WHITE, shadow=None, width=9999, center=False, offset=4):
    p.setFont(skin.fitted(text, px, width))
    if center:
        x -= QFontMetricsF(p.font()).horizontalAdvance(text) / 2
    if shadow:
        p.setPen(QColor(shadow))
        p.drawText(QPointF(x + offset, y + offset), text)
    p.setPen(QColor(color))
    p.drawText(QPointF(x, y), text)
    return QFontMetricsF(p.font()).horizontalAdvance(text)


def rounded(p, w, h, r=22):
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), r, r)
    p.setClipPath(path)


def rays(p, w, h, focus, a, b):
    p.fillRect(QRectF(0, 0, w, h), QColor(a))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(b))
    for i in range(0, 360, 20):
        s, e = math.radians(i + 4 * math.sin(i)), math.radians(i + 9)
        p.drawPolygon(poly(focus, (focus[0] + 2200 * math.cos(s), focus[1] + 2200 * math.sin(s)),
                           (focus[0] + 2200 * math.cos(e), focus[1] + 2200 * math.sin(e))))


def desktop(p, x, y, w, h, away=0.0):
    """Маленький рабочий стол. away 0..1: окна уходят в панель задач."""
    skin.polygon(p, poly((x - 6, y - 6), (x + w + 6, y - 6), (x + w + 6, y + h + 6), (x - 6, y + h + 6)), INK, None)
    p.save()
    p.setClipRect(QRectF(x, y, w, h), Qt.IntersectClip)
    p.fillRect(QRectF(x, y, w, h), QColor("#27405c"))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#34587a"))
    p.drawPolygon(poly((x, y + h), (x + w * .34, y + h * .42), (x + w * .6, y + h * .78), (x + w * .8, y + h * .55), (x + w, y + h)))
    p.setBrush(QColor("#d8c789"))
    p.drawEllipse(QPointF(x + w * .82, y + h * .24), h * .08, h * .08)
    for i, (rx, ry, rw, rh, c) in enumerate(((.06, .08, .52, .56, CYAN), (.36, .2, .55, .56, YELLOW), (.16, .34, .5, .48, PINK))):
        t = ease(away * 1.5 - i * .22)
        if t >= 1:
            continue
        gx, gy = x + w * (.42 + .08 * i), y + h * .95
        k = 1 - t
        r = QRectF(gx + (x + w * rx - gx) * k, gy + (y + h * ry - gy) * k, w * rw * k, h * rh * k)
        p.setPen(QPen(QColor(INK), 3))
        p.setBrush(QColor(PAPER))
        p.drawRect(r)
        p.fillRect(QRectF(r.x(), r.y(), r.width(), r.height() * .15), QColor(c))
        for n in range(4):
            p.fillRect(QRectF(r.x() + r.width() * .07, r.y() + r.height() * (.28 + n * .15), r.width() * (.8 - .13 * (n % 3)), r.height() * .055), QColor("#c9c1b0"))
    p.fillRect(QRectF(x, y + h * .9, w, h * .1), QColor("#12151d"))
    for i, c in enumerate((WHITE, CYAN, YELLOW, PINK)):
        p.fillRect(QRectF(x + w * (.36 + .08 * i), y + h * .925, h * .05, h * .05), QColor(c))
    p.restore()


def television(p, x, y, w, h, title, levels=None, pose=None, channel="CH 01"):
    p.setPen(QPen(QColor("#2c2a33"), 4))
    p.setBrush(QColor("#050507"))
    p.drawRoundedRect(QRectF(x, y, w, h), 16, 16)
    p.setFont(skin.tv_font(24))
    p.setPen(QColor(skin.TV_RED))
    p.drawText(QPointF(x + 20, y + 34), channel)
    p.setPen(QColor(WHITE))
    p.drawText(QPointF(x + 90, y + 34), title)
    if levels:
        step = (w - 40) / len(levels)
        for i, v in enumerate(levels):
            tall = 5 + v * (h - 85)
            p.fillRect(QRectF(x + 20 + i * step, y + h - 20 - tall, step - 3, tall), QColor(YELLOW if v > .5 else skin.TV_RED))
    if pose:
        size = h - 78
        pts = [QPointF(x + w / 2 + (.5 - a) * size * .8, y + 50 + b * size) for a, b in pose["points"]]
        p.setPen(QPen(QColor(WHITE), 6, Qt.SolidLine, Qt.RoundCap))
        for a, b in BONES:
            p.drawLine(pts[a], pts[b])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(PINK))
        for q in pts:
            p.drawEllipse(q, 5, 5)
    p.setPen(QPen(QColor(0, 0, 0, 60), 1))
    for line in range(int(y) + 6, int(y + h) - 4, 4):
        p.drawLine(QPointF(x + 4, line), QPointF(x + w - 4, line))


def sprite(p, name, right, top, height):
    image = skin.art(name).scaledToHeight(height, Qt.SmoothTransformation)
    p.drawImage(QPointF(right - image.width(), top), image)


@lru_cache(None)
def banner(kind, shout, text, scale):
    """Настоящий баннер программы с нужным текстом."""
    w = skin.CutIn()
    look = skin.CutIn.LOOKS[kind]
    w.LOOKS = {**skin.CutIn.LOOKS, kind: (*look[:3], shout)}
    w.kind, w.text, w.t = kind, text, 1.0
    w.setAttribute(Qt.WA_DontShowOnScreen)
    image, q = canvas(round(820 * scale), round(282 * scale))
    q.scale(scale, scale)
    w.render(q, QPoint(), QRegion(), w.RenderFlag.DrawChildren)
    q.end()
    return image


def cut_in(p, tr, kind, t, center, scale, out=0.0):
    image = banner(kind, *tr[kind], scale)
    p.save()
    p.setOpacity(min(1.0, t * 1.5) * (1 - out))
    p.drawImage(QPointF(center[0] - image.width() / 2 - (1 - t) * 260 + out * 260, center[1] - image.height() / 2), image)
    p.restore()


class Movie:
    def __init__(self):
        self.frames, self.times = [], []

    def add(self, image, ms=MS):
        self.frames.append(pil(image))
        self.times.append(ms)

    def save(self, path, quality=72):
        self.frames[0].save(path, save_all=True, append_images=self.frames[1:], duration=self.times,
                            loop=0, quality=quality, method=4, minimize_size=False)
        print(path.name, len(self.frames), f"{sum(self.times) / 1000:.1f}s", path.stat().st_size >> 10, "KB")


def still(image, path):
    pil(image).save(path, quality=90, method=6)


def hero(tr, path):
    W, H = 1200, 600
    movie = Movie()
    looks = {"wait": (NIGHT, "#2f2560", "iris-listen", PINK), "active": ("#2a0f2b", "#4b1a48", "reina-show", YELLOW),
             "done": ("#33270f", "#574419", "iris-win", PINK)}
    bases = {}

    def base(state, title):
        if state not in bases:
            image, p = canvas(W, H)
            rounded(p, W, H)
            a, b, who, accent = looks[state]
            rays(p, W, H, (930, 250), a, b)
            sprite(p, who, W + 45, 22, 900)
            skin.polygon(p, poly((0, 34), (640, 6), (664, 60), (622, 74), (668, 116), (0, 176)), INK, None)
            p.setPen(QPen(QColor(accent), 7))
            p.drawLine(QPointF(0, 190), QPointF(690, 126))
            p.save()
            p.translate(44, 146)
            p.rotate(-3)
            label(p, "CLAPCAST", 0, 0, 128, PAPER, accent, 560, offset=7)
            p.restore()
            label(p, title, 46, 238, 38, WHITE, INK, 600)
            p.end()
            bases[state] = image
        return bases[state]

    def shot(state, title, away=0.0, levels=None, pose=None, extra=None, ms=MS):
        image, p = canvas(W, H)
        p.drawImage(0, 0, base(state, title))
        rounded(p, W, H)
        desktop(p, 46, 268, 500, 290, away)
        television(p, 576, 372, 300, 186, tr["cam"] if pose else tr["mic"], levels, pose, "CH 02" if pose else "CH 01")
        if extra:
            extra(p)
        p.end()
        movie.add(image, ms)

    noise = [.06 + .05 * abs(math.sin(i * 1.7)) for i in range(64)]

    def wave(i, spike=None):
        v = noise[i:i + 26]
        if spike is not None and 0 <= 25 - spike < 26:
            v[25 - spike] = 1.0
            if spike:
                v[26 - spike] = .45
        return v

    def burst(k):
        def draw(p):
            p.translate(726, 330)
            p.rotate(-6)
            r = [(130 if i % 2 else 200) * k for i in range(22)]
            skin.polygon(p, QPolygonF([QPointF(v * math.cos(i * math.pi / 11), v * .52 * math.sin(i * math.pi / 11)) for i, v in enumerate(r)]), YELLOW, INK, 6)
            label(p, tr["clap"], 0, 20 * k, 62 * k, INK, center=True)
        return draw

    shot("wait", tr["wait"], levels=wave(0), ms=900)
    for i in range(1, 11):
        shot("wait", tr["wait"], levels=wave(i))
    for i, k in enumerate((.6, 1.12, 1.0)):
        shot("wait", tr["wait"], levels=wave(11 + i, i), extra=burst(k))
    shot("wait", tr["wait"], levels=wave(14, 3), extra=burst(1.0), ms=420)
    for t in (.3, .7, .92):
        shot("wait", tr["wait"], levels=wave(15, 4), extra=lambda p, t=t: cut_in(p, tr, "wake", t, (600, 330), 1.38))
    shot("wait", tr["wait"], levels=wave(15, 4), extra=lambda p: cut_in(p, tr, "wake", 1, (600, 330), 1.38), ms=1300)
    for o in (.35, .75):
        shot("active", tr["active"], pose=PALM, extra=lambda p, o=o: cut_in(p, tr, "wake", 1, (600, 330), 1.38, o))
    shot("active", tr["active"], pose=PALM, ms=1100)
    for i in range(1, 8):
        shot("active", tr["active"], pose=lerp_pose(PALM, FIST, i / 7))
    shot("active", tr["active"], pose=FIST, ms=380)
    for i in range(1, 11):
        shot("active", tr["active"], i / 10, pose=FIST)
    for t in (.3, .7, .92):
        shot("done", tr["done"][1].upper(), 1, pose=FIST, extra=lambda p, t=t: cut_in(p, tr, "done", t, (600, 330), 1.38))
    shot("done", tr["done"][1].upper(), 1, pose=FIST, extra=lambda p: cut_in(p, tr, "done", 1, (600, 330), 1.38), ms=1300)
    for o in (.35, .75):
        shot("done", tr["done"][1].upper(), 1, pose=FIST, extra=lambda p, o=o: cut_in(p, tr, "done", 1, (600, 330), 1.38, o))
    shot("done", tr["done"][1].upper(), 1, pose=FIST, ms=1700)
    movie.save(path)


def result(tr, kind, path):
    """Что будет после жеста: слева рука, справа рабочий стол."""
    W, H = 1200, 470
    movie = Movie()
    poses = POSES[kind]
    sign, does = tr["signs"][kind]
    colors = {"minimize": ("#2a0f2b", "#4b1a48"), "shot": ("#0f2b31", "#17434b"), "lock": (NIGHT, "#2f2560"), "miss": ("#2a0c0d", "#4a1415")}[kind]

    def shot(pose, away=0.0, over=None, ms=MS):
        image, p = canvas(W, H)
        rounded(p, W, H)
        rays(p, W, H, (210, 200), *colors)
        if pose is PALMS:
            skin.paint_hand(p, 80, 40, 270, PALMS, WHITE, INK, PINK)
        else:
            skin.polygon(p, poly((92, 34), (366, 34), (340, 312), (66, 312)), INK, None)
            draw_hand(p, pose, QRectF(104, 50, 224, 246), ink=INK, paper=INK, fill=WHITE, cuff=PINK)
        label(p, sign, 214, 372, 40, WHITE, INK, 370, center=True)
        label(p, does, 214, 416, 27, YELLOW, INK, 380, center=True, offset=2)
        desktop(p, 440, 36, 720, 398, away)
        if over:
            p.setClipRect(QRectF(440, 36, 720, 398), Qt.IntersectClip)
            over(p)
        p.end()
        movie.add(image, ms)

    first, last = poses[0], poses[-1]
    shot(first, ms=1000)
    if first is not last:
        for i in range(1, 8):
            shot(lerp_pose(first, last, i / 7))
        shot(last, ms=250)
    if kind == "minimize":
        for i in range(1, 13):
            shot(last, i / 12)
        shot(last, 1, ms=1900)
    elif kind == "shot":
        def select(t, taken=0.0):
            def draw(p):
                area = QRectF(560, 90, 60 + 400 * t, 40 + 220 * t)
                dim = QPainterPath()
                dim.addRect(QRectF(440, 36, 720, 398))
                hole = QPainterPath()
                hole.addRect(area)
                p.fillPath(dim.subtracted(hole), QColor(5, 6, 10, 150))
                p.setPen(QPen(QColor(WHITE), 4, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawRect(area)
                if taken:
                    x = 1160 - 230 * taken
                    p.fillRect(QRectF(x - 6, 270, 222, 128), QColor(INK))
                    desktop(p, x + 4, 280, 202, 108)
            return draw
        for i in range(0, 13):
            shot(last, over=select(ease(i / 12)))
        for i in range(1, 6):
            shot(last, over=select(1, ease(i / 5)))
        shot(last, over=select(1, 1), ms=1900)
    elif kind == "lock":
        def lock(t):
            def draw(p):
                p.translate(0, -398 * (1 - t))
                p.fillRect(QRectF(440, 36, 720, 398), QColor("#0d1020"))
                p.setPen(QPen(QColor(WHITE), 13))
                p.setBrush(Qt.NoBrush)
                p.drawArc(QRectF(768, 112, 64, 84), 0, 180 * 16)
                p.drawLine(QPointF(768, 154), QPointF(768, 180))
                p.drawLine(QPointF(832, 154), QPointF(832, 180))
                p.fillRect(QRectF(748, 176, 104, 80), QColor(PINK))
                label(p, tr["locked"], 800, 340, 52, WHITE, PINK, 600, center=True)
            return draw
        for i in range(1, 9):
            shot(last, over=lock(ease(i / 8)))
        shot(last, over=lock(1), ms=2100)
    else:
        for t in (.3, .7, .92):
            shot(last, over=lambda p, t=t: cut_in(p, tr, "fail", t, (800, 236), .86))
        shot(last, over=lambda p: cut_in(p, tr, "fail", 1, (800, 236), .86), ms=2300)
    movie.save(path)


def button(tr, path):
    image, p = canvas(1200, 190)
    skin.polygon(p, poly((44, 26), (1184, 14), (1160, 172), (20, 184)), INK, None)
    skin.polygon(p, poly((34, 16), (1174, 4), (1150, 160), (10, 172)), PINK, INK, 5)
    skin.paint_hand(p, 62, 24, 134, PALMS, WHITE, INK, YELLOW)
    big, small = tr["button"]
    label(p, big, 236, 108, 86, PAPER, INK, 640, offset=5)
    label(p, small, 240, 148, 30, WHITE, None, 600)
    skin.polygon(p, poly((1010, 44), (1100, 88), (1002, 134)), YELLOW, INK, 5)
    p.end()
    still(image, path)


def sign(tr, kind, path):
    image, p = canvas(1200, 136)
    color = {"minimize": YELLOW, "shot": CYAN, "lock": PINK, "miss": "#c33a3a"}[kind]
    skin.polygon(p, poly((32, 16), (1190, 16), (1170, 130), (12, 130)), INK, None)
    skin.polygon(p, poly((24, 6), (1180, 6), (1160, 118), (4, 118)), PAPER, INK, 5)
    skin.polygon(p, poly((24, 6), (52, 6), (32, 118), (4, 118)), color, INK, 5)
    x = 70
    for pose in POSES[kind]:
        skin.paint_hand(p, x, 16, 92, pose, WHITE, INK, color)
        x += 108
    title, does = tr["signs"][kind]
    label(p, title, 306, 66, 46, INK, None, 560)
    label(p, does, 306, 102, 27, skin.MUTED, None, 560)
    skin.polygon(p, poly((916, 28), (1140, 28), (1126, 96), (902, 96)), color, INK, 4)
    label(p, tr["cast"], 1021, 76, 38, INK, None, 180, center=True)
    p.end()
    still(image, path)


def title(tr, kind, path):
    art, color, middle = {"try": ("cut-wake", YELLOW, .54), "crew": ("cut-step", CYAN, .45), "spells": ("cut-done", PINK, .5),
                          "app": ("cut-step", CYAN, .45), "run": ("cut-wake", YELLOW, .54), "honest": ("cut-fail", "#d44545", .5)}[kind]
    image, p = canvas(1200, 150)
    shape = poly((22, 22), (1186, 6), (1168, 124), (4, 138))
    skin.polygon(p, shape.translated(7, 8), INK, None)
    path_ = QPainterPath()
    path_.addPolygon(shape)
    p.save()
    p.setClipPath(path_)
    p.fillRect(0, 0, 1200, 150, QColor(NIGHT))
    side = QPainterPath()
    side.addPolygon(poly((800, 0), (1200, 0), (1200, 150), (760, 150)))
    p.setClipPath(side, Qt.IntersectClip)
    p.drawPixmap(760, 0, skin.frame(art, 440, 150, 300, 1.0, middle))
    p.restore()
    p.setPen(QPen(QColor(color), 9))
    p.drawLine(QPointF(799, 12), QPointF(765, 128))
    skin.polygon(p, shape, Qt.transparent, INK, 5)
    p.save()
    p.translate(48, 100)
    p.rotate(-.8)
    label(p, tr["titles"][kind], 0, 0, 68, WHITE, color, 690, offset=4)
    p.restore()
    p.end()
    still(image, path)


def note(text, path, loud=False):
    """Подпись картинкой: текст внутри раскрывающихся блоков на странице сжат вместе с треугольником."""
    image, p = canvas(1130, 78)
    skin.polygon(p, poly((14, 6), (1126, 2), (1116, 72), (4, 76)), YELLOW if loud else "#17142a", None)
    if loud:
        label(p, text, 40, 57, 50, INK, None, 1040)
    else:
        font = QFont("Segoe UI")
        font.setWeight(QFont.DemiBold)
        size = 32
        font.setPixelSize(size)
        while QFontMetricsF(font).horizontalAdvance(text) > 1050:
            size -= 1
            font.setPixelSize(size)
        p.setFont(font)
        p.setPen(QColor(PAPER))
        p.drawText(QRectF(36, 2, 1060, 72), Qt.AlignVCenter | Qt.AlignLeft, text)
    p.end()
    still(image, path)


def language(text, active, path):
    """Половинка переключателя языка."""
    image, p = canvas(330, 92)
    shape = poly((26, 8), (322, 8), (302, 80), (6, 80))
    skin.polygon(p, shape.translated(6, 7), INK, None)
    skin.polygon(p, shape, PINK if active else "#241d47", INK, 5)
    label(p, text, 164, 62, 48, WHITE if active else "#b9b3cf", INK if active else None, 250, center=True)
    p.end()
    still(image, path)


def crew(tr, who, path):
    art, a, b, color = {"iris": ("iris-clap", "#5a4512", "#7a6020", YELLOW), "reina": ("reina-show", "#12333a", "#1b4b54", CYAN),
                        "akira": ("akira-tangle", "#3a0f11", "#5a181a", "#d44545")}[who]
    W, H = 600, 860
    image, p = canvas(W, H)
    shape = poly((34, 14), (586, 14), (566, 838), (14, 838))
    skin.polygon(p, shape.translated(8, 10), INK, None)
    clip = QPainterPath()
    clip.addPolygon(shape)
    p.save()
    p.setClipPath(clip)
    rays(p, W, H, (300, 300), a, b)
    figure = skin.art(art).scaledToHeight(960, Qt.SmoothTransformation)
    p.drawImage(QPointF(300 - figure.width() / 2, 34), figure)
    p.restore()
    skin.polygon(p, shape, Qt.transparent, INK, 7)
    skin.polygon(p, poly((0, 672), (600, 636), (592, 806), (8, 836)), INK, None)
    p.save()
    p.translate(300, 748)
    p.rotate(-3.2)
    name, role = tr["crew"][who]
    label(p, name, 0, 0, 92, WHITE, color, 500, center=True, offset=6)
    label(p, role, 0, 56, 42, color, None, 530, center=True)
    p.restore()
    p.end()
    still(image, path)


def main():
    app = QApplication(sys.argv)
    skin.apply_style(app)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "images"
    for lang in sys.argv[2:] or TEXT:
        tr, folder = TEXT[lang], out / lang
        folder.mkdir(parents=True, exist_ok=True)
        button(tr, folder / "clap.webp")
        for kind in POSES:
            sign(tr, kind, folder / f"sign-{kind}.webp")
            result(tr, kind, folder / f"cast-{kind}.webp")
        for kind in tr["titles"]:
            title(tr, kind, folder / f"title-{kind}.webp")
        for kind, text in NOTES[lang].items():
            note(text, folder / f"note-{kind}.webp", kind == "pick")
        for code, text in (("en", "ENGLISH"), ("ru", "РУССКИЙ")):
            language(text, code == lang, folder / f"lang-{code}.webp")
        for who in tr["crew"]:
            crew(tr, who, folder / f"crew-{who}.webp")
        image, p = canvas(1130, 390)
        cut_in(p, tr, "wake", 1, (565, 195), 1.37)
        p.end()
        still(image, folder / "awake.webp")
        hero(tr, folder / "hero.webp")


if __name__ == "__main__":
    main()
