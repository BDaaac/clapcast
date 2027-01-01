"""Аниме-оформление: фон, герои, наклонные плиты, телевизор камеры, врезка поверх окон."""
import ctypes
import math
import random
from functools import lru_cache

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPainterPath,
    QPalette, QPen, QPixmap, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton, QSizePolicy, QWidget

import store
import system
from hand import draw_hand
from poses import is_palms
from lang import tr

ASSETS = store.APP_DIR / "assets"
INK, PAPER, WHITE = "#08090d", "#f5f0e6", "#ffffff"
PINK, PINK_DEEP, YELLOW, CYAN = "#cf2468", "#a01850", "#eebf45", "#58b9c9"
NIGHT, SKY, SKY_DEEP, SPATTER = "#1b1236", "#2f2560", "#4a3d92", "#2b1c66"
MUTED, ERROR = "#5a5348", "#b3002d"
TV_RED = "#e0705f"

STYLE = f"""
* {{ font-family: "Segoe UI"; font-size: 14px; color: {INK}; }}
QDialog, QMessageBox, QWidget#paper {{ background: {PAPER}; }}
QWidget#clear {{ background: transparent; }}
QScrollArea {{ border: none; background: transparent; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#name {{ font-family: Impact; font-style: italic; font-size: 19px; }}
QLabel#title {{ font-family: Impact; font-style: italic; font-size: 24px; }}
QLabel#error {{ color: {ERROR}; font-weight: 600; }}
QLabel#video {{ background: {INK}; color: {PAPER}; border: 3px solid {INK}; }}
QToolButton, QMessageBox QPushButton {{ background: white; border: 2px solid {INK};
    padding: 3px 10px; font-weight: 600; }}
QMessageBox QPushButton {{ padding: 7px 18px; }}
QToolButton:hover, QMessageBox QPushButton:hover {{ background: {YELLOW}; }}
QToolButton:focus, QMessageBox QPushButton:focus {{ border-color: {PINK}; }}
QToolButton:disabled {{ color: #a39c8e; border-color: #a39c8e; }}
QLineEdit, QPlainTextEdit, QComboBox {{ background: white;
    border: 2px solid {INK}; padding: 6px 8px; min-height: 20px;
    selection-background-color: {PINK}; selection-color: white; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{ border-color: {PINK}; }}
QSpinBox {{ min-height: 32px; }}
QComboBox QAbstractItemView {{ background: white; border: 2px solid {INK};
    selection-background-color: {PINK}; selection-color: white; }}
QProgressBar {{ background: #d8d0c0; border: 2px solid {INK}; }}
QProgressBar::chunk {{ background: {PINK}; }}
QScrollBar:vertical {{ background: transparent; width: 12px; }}
QScrollBar::handle:vertical {{ background: {PINK}; min-height: 40px; border: 2px solid {INK}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    background: transparent; height: 0; }}
QMenu {{ background: {PAPER}; border: 2px solid {INK}; }}
QMenu::item {{ padding: 7px 26px; }}
QMenu::item:selected {{ background: {PINK}; color: white; }}
"""


def apply_style(app):
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    palette = app.palette()
    for role in (QPalette.Highlight, QPalette.Accent):
        palette.setColor(role, QColor(PINK))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)


def motion_enabled():
    """Настройка Windows «Эффекты анимации»."""
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
    return bool(on.value)


def display_font(px):
    font = QFont("Impact")
    font.setPixelSize(max(1, round(px)))
    font.setItalic(True)
    return font


@lru_cache(None)
def _tv_family():
    i = QFontDatabase.addApplicationFont(str(ASSETS / "handjet.ttf"))
    names = QFontDatabase.applicationFontFamilies(i) if i >= 0 else []
    return names[0] if names else "Consolas"


def tv_font(px):
    font = QFont(_tv_family())
    font.setPixelSize(px)
    font.setWeight(QFont.DemiBold)
    return font


def fitted(text, px, width):
    """Крупный шрифт, уменьшенный так, чтобы текст влез в ширину."""
    font = display_font(px)
    need = QFontMetricsF(font).horizontalAdvance(text)
    return display_font(px * min(1.0, width / need)) if need else font


def elided(font, text, width):
    return QFontMetricsF(font).elidedText(text, Qt.ElideRight, width)


@lru_cache(None)
def art(name):
    return QImage(str(ASSETS / f"{name}.webp"))


@lru_cache(48)
def art_scaled(name, width, height):
    """Рисунок, вписанный по высоте (width=0) или обрезанный под размер."""
    image = art(name)
    if image.isNull():
        return QPixmap()
    if not width:
        return QPixmap.fromImage(image.scaledToHeight(height, Qt.SmoothTransformation))
    big = image.scaled(QSize(width, height), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    x, y = (big.width() - width) // 2, (big.height() - height) // 2
    return QPixmap.fromImage(big.copy(x, y, width, height))


# что на кадре главное, лицо и рука: центр по x и y, ширина (доли рисунка)
FRAMES = {
    "cut-wake": (0.47, 0.50, 0.56),
    "cut-step": (0.62, 0.45, 0.62),
    "cut-done": (0.40, 0.50, 0.62),
    "cut-fail": (0.52, 0.47, 0.50),
}


@lru_cache(24)
def frame(name, width, height, main, ratio=1.0, middle=None):
    """Кусок рисунка width x height, где главное занимает main по ширине."""
    image = art(name)
    if image.isNull():
        return QPixmap()
    cx, cy, span = FRAMES[name]
    cy = middle or cy
    scale = max(main / (span * image.width()), width / image.width(), height / image.height())
    w, h = width / scale, height / scale
    x = min(max(cx * image.width() - w / 2, 0), image.width() - w)
    y = min(max(cy * image.height() - h / 2, 0), image.height() - h)
    part = image.copy(int(x), int(y), int(w), int(h))
    pixmap = QPixmap.fromImage(part.scaled(round(width * ratio), round(height * ratio),
                                           Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def slant(rect, d):
    """Параллелограмм: верх сдвинут вправо на d."""
    return QPolygonF([QPointF(rect.left() + d, rect.top()), rect.topRight(),
                      QPointF(rect.right() - d, rect.bottom()), rect.bottomLeft()])


def polygon(p, shape, fill, line=INK, width=2.0):
    p.setPen(QPen(QColor(line), width, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin) if line else Qt.NoPen)
    p.setBrush(QColor(fill))
    p.drawPolygon(shape)


# --- фон ---
def paint_rays(p, rect, focus, colors, seed):
    rnd = random.Random(seed)
    p.fillRect(rect, QColor(colors[0]))
    reach = rect.width() + rect.height()
    p.setPen(Qt.NoPen)
    angle = 0.0
    while angle < 360:
        span = rnd.uniform(3, 9)
        a, b = math.radians(angle), math.radians(angle + span)
        p.setBrush(QColor(colors[1]))
        p.drawPolygon(QPolygonF([focus, focus + QPointF(math.cos(a), math.sin(a)) * reach,
                                 focus + QPointF(math.cos(b), math.sin(b)) * reach]))
        angle += span + rnd.uniform(4, 11)
    glow = QRadialGradient(focus, rect.height() * 0.75)
    light = QColor(colors[2])
    light.setAlpha(190)
    glow.setColorAt(0, light)
    light.setAlpha(0)
    glow.setColorAt(1, light)
    p.fillRect(rect, glow)


def paint_dots(p, rect, color):
    """Полутон в нижнем левом углу."""
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    step = 14
    for row in range(int(rect.height() // step)):
        for col in range(int(rect.width() // step)):
            x = rect.left() + col * step + (step / 2 if row % 2 else 0)
            y = rect.bottom() - row * step
            r = 5.2 * (1 - math.hypot((x - rect.left()) / rect.width(),
                                      (rect.bottom() - y) / rect.height()))
            if r > 0.6:
                p.drawEllipse(QPointF(x, y), r, r)


def paint_spatter(p, center, size, color, seed):
    rnd = random.Random(seed)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    for _ in range(46):
        a, d = rnd.uniform(0, math.tau), size * rnd.random() ** 1.6
        r = size * 0.13 * rnd.random() ** 3 + 1
        p.drawEllipse(center + QPointF(math.cos(a), math.sin(a)) * d, r * rnd.uniform(1, 1.7), r)


def paint_brush(p, rect, color, seed=3):
    """Широкий сухой мазок с рваными краями."""
    rnd = random.Random(seed)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    rows = max(8, int(rect.height() / 7))
    h = rect.height() / rows
    left = right = 0.0
    for i in range(rows):
        edge = abs(i / (rows - 1) - 0.5) * 2        # 1 у верхнего и нижнего края
        left = 0.5 * left + rnd.uniform(0, 26 + 90 * edge ** 4)
        right = 0.5 * right + rnd.uniform(0, 40 + 150 * edge ** 3)
        y = rect.top() + i * h
        p.drawPolygon(QPolygonF([
            QPointF(rect.left() + left, y), QPointF(rect.right() - right, y - h * 0.3),
            QPointF(rect.right() - right - rnd.uniform(8, 50), y + h * 1.15),
            QPointF(rect.left() + left + rnd.uniform(-14, 14), y + h * 1.15)]))
        if rnd.random() < 0.5:                      # отдельные волоски кисти
            x = rect.right() - right + rnd.uniform(6, 30)
            p.drawRect(QRectF(x, y, rnd.uniform(14, 70), h * 0.35))


class Backdrop:
    """Ночной фон с лучами. Дорогой рисунок хранится готовым для каждого размера."""
    TONES = {
        "night": (NIGHT, SKY, SKY_DEEP),
        "pink": ("#2c1230", "#431a45", "#6d2a5c"),
        "yellow": ("#2a1d4a", "#3d2d70", "#8a7030"),
        "grey": ("#17161f", "#25242f", "#474556"),
        "red": ("#2f0d18", "#481422", "#7a2636"),
    }

    def __init__(self):
        self.cache = {}

    def draw(self, p, size, tone, ratio):
        key = (size.width(), size.height(), tone, ratio)
        if key not in self.cache:
            if len(self.cache) > 6:
                self.cache.clear()
            pixmap = QPixmap(size * ratio)
            pixmap.setDevicePixelRatio(ratio)
            q = QPainter(pixmap)
            q.setRenderHint(QPainter.Antialiasing)
            rect = QRectF(0, 0, size.width(), size.height())
            focus = QPointF(rect.width() * 0.78, rect.height() * 0.30)
            paint_rays(q, rect, focus, self.TONES[tone], 10)
            paint_dots(q, QRectF(0, rect.height() * 0.5, rect.width() * 0.6, rect.height() * 0.5),
                       QColor(8, 9, 13, 70))
            for i, (x, y, s) in enumerate(((0.60, 0.10, 90), (0.97, 0.55, 120), (0.02, 0.6, 90))):
                paint_spatter(q, QPointF(rect.width() * x, rect.height() * y), s,
                              QColor(8, 9, 13, 170), i)
            q.end()
            self.cache[key] = pixmap
        p.drawPixmap(0, 0, self.cache[key])


# --- кнопки ---
class SlantButton(QPushButton):
    """Наклонная плита с жёсткой тенью. Вид: primary, yellow, ink или бумага."""
    COLORS = {"primary": (PINK, WHITE), "yellow": (YELLOW, INK), "ink": (INK, WHITE)}

    def __init__(self, text, kind=None, px=17):
        super().__init__(text)
        self.setObjectName(kind or "plain")
        self.px = px
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def sizeHint(self):
        m = QFontMetricsF(display_font(self.px))
        return QSize(round(m.horizontalAdvance(self.text().upper()) + self.px * 3.0),
                     round(self.px * 2.2 + 6))

    minimumSizeHint = sizeHint

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fill, color = self.COLORS.get(self.objectName(), (PAPER, INK))
        if not self.isEnabled():
            fill, color = "#c9bfa9", "#6b6353"
        elif self.underMouse():
            fill, color = (INK, YELLOW) if fill == YELLOW else (YELLOW, INK)
        body = QRectF(2, 2, self.width() - 8, self.height() - 8)
        d = body.height() * 0.24
        polygon(p, slant(body.translated(5, 5), d), INK)
        if self.isDown():
            body.translate(3, 3)
        polygon(p, slant(body, d), fill, INK, 2.5)
        if self.hasFocus():
            polygon(p, slant(body.adjusted(4, 4, -4, -4), d * 0.8), fill, color, 2)
        p.setFont(display_font(self.px))
        p.setPen(QColor(color))
        p.drawText(body, Qt.AlignCenter, self.text().upper())


class Switch(QCheckBox):
    """Переключатель команды: и цвет, и слово."""

    def __init__(self, name):
        super().__init__()
        self.setAccessibleName(name)
        self.setToolTip(tr("Включить или выключить команду"))
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(76, 30)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        body = QRectF(2, 2, self.width() - 4, self.height() - 4)
        polygon(p, slant(body, 7), PINK if on else "#d8d0c0", INK, 3 if self.hasFocus() else 2)
        knob = QRectF(body.right() - 21 if on else body.left() + 3, 5, 18, body.height() - 6)
        polygon(p, slant(knob, 5), WHITE)
        p.setFont(display_font(13))
        p.setPen(QColor(WHITE if on else INK))
        p.drawText(body.adjusted(5, 0, -20, 0) if on else body.adjusted(20, 0, -5, 0),
                   Qt.AlignCenter, tr("ВКЛ") if on else tr("ВЫКЛ"))


@lru_cache(128)
def _hand_pixmap(key, size, ratio, ink, tile, cuff):
    pixmap = QPixmap(QSize(size, size) * ratio)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    m = size * 0.12
    pose = {"points": key[0], "world": key[1]}
    if key[2]:      # ладони вместе: рука и её отражение
        half = QRectF(size * 0.09, size * 0.2, size * 0.41, size * 0.6)
        for _ in range(2):
            draw_hand(p, pose, half, ink=ink, paper=tile, cuff=cuff)
            p.translate(size, 0)
            p.scale(-1, 1)
    else:
        draw_hand(p, pose, QRectF(m, m, size - 2 * m, size - 2 * m), ink=ink, paper=tile, cuff=cuff)
    p.end()
    return pixmap


def paint_hand(p, x, y, size, pose, ink=WHITE, tile=INK, cuff=PINK):
    key = tuple(tuple(map(tuple, pose[k])) for k in ("points", "world")) + (is_palms(pose),)
    ratio = p.device().devicePixelRatioF()
    p.drawPixmap(QPointF(x, y), _hand_pixmap(key, int(size), ratio, ink, tile, cuff))


class HandIcon(QWidget):
    """Рисунок позы по точкам руки. Сами фото не сохраняются."""

    def __init__(self, pose, size=64):
        super().__init__()
        self.pose = pose
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        polygon(p, slant(QRectF(self.rect()).adjusted(1, 1, -1, -1), self.width() * 0.1), INK)
        paint_hand(p, 0, 0, self.width(), self.pose)


class CommandPlate(QWidget):
    """Плита команды. Пока жест узнаётся, она заливается жёлтым."""

    def __init__(self, command, what, name=None):
        super().__init__()
        self.command, self.what = command, what
        self.name = name or command["name"]
        self.progress, self.step = 0.0, 0
        self.setFixedHeight(86)
        self.right_pad = 240     # место под переключатель и кнопки

    def set_tracking(self, progress, step):
        if abs(progress - self.progress) > 0.02 or step != self.step or (
                not progress and self.progress):
            self.progress, self.step = progress, step
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.command["enabled"]
        body = QRectF(2, 2, self.width() - 10, self.height() - 10)
        d = 14
        shape = slant(body, d)
        polygon(p, slant(body.translated(6, 6), d), INK)
        polygon(p, shape, PAPER if on else "#c9bfa9")
        path = QPainterPath()
        path.addPolygon(shape)
        p.save()
        p.setClipPath(path)
        if not on:                # штриховка выключенной команды
            p.setPen(QPen(QColor(90, 83, 72, 60), 3))
            for x in range(0, self.width() + 80, 12):
                p.drawLine(x, 0, x - 40, self.height())
        if self.progress > 0:
            bar = QRectF(body.left() - d, body.top(), (body.width() + d) * self.progress, body.height())
            polygon(p, slant(bar, d), YELLOW, None)
        p.restore()
        polygon(p, shape, Qt.transparent, INK, 2.5)

        x, tile = body.left() + 20, 58
        y = body.center().y() - tile / 2
        for i, pose in enumerate(self.command["steps"]):
            done = self.progress > 0 and i < self.step
            back = PINK if done else INK if on else "#6b6353"
            polygon(p, slant(QRectF(x, y, tile, tile), 7), back)
            paint_hand(p, x, y, tile, pose, WHITE, back, YELLOW if done else PINK if on else "#c9bfa9")
            x += tile + 5
        x += 12
        width = body.right() - self.right_pad - x
        name = self.name.upper()
        font = fitted(name, 22, max(width, 1))
        if font.pixelSize() < 16:
            font = display_font(16)
        p.setPen(QColor(INK if on else "#4d473b"))
        p.setFont(font)
        two = self.what != self.name
        p.drawText(QRectF(x, body.top() + (10 if two else 0), width + 4, 32 if two else body.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, elided(font, name, width))
        if two:
            small = self.font()
            small.setPixelSize(13)
            p.setFont(small)
            p.setPen(QColor("#3d382f"))
            p.drawText(QRectF(x, body.top() + 42, width, 20), Qt.AlignVCenter | Qt.AlignLeft,
                       elided(small, self.what, width))


class IconButton(QPushButton):
    """Вопрос, карандаш и крестик на плите команды."""

    def __init__(self, kind, tip):
        super().__init__()
        self.kind = kind
        self.setToolTip(tip)
        self.setAccessibleName(tip)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(34, 34)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        hot = self.underMouse() or self.hasFocus()
        polygon(p, slant(QRectF(2, 2, 30, 30), 5), INK if hot else WHITE)
        p.setPen(QPen(QColor(YELLOW if hot else INK), 3, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin))
        p.setBrush(Qt.NoBrush)
        if self.kind == "delete":
            p.drawLine(12, 11, 22, 23)
            p.drawLine(22, 11, 12, 23)
        elif self.kind == "help":
            p.setFont(display_font(20))
            p.drawText(QRectF(0, 0, 33, 33), Qt.AlignCenter, "?")
        else:
            p.drawLine(QPointF(13.5, 20.5), QPointF(22, 12))
            p.setPen(QPen(p.pen().color(), 2))
            p.drawLine(QPointF(10.5, 24), QPointF(13, 21))


class Headline(QWidget):
    """Крупное состояние белым по чёрному мазку и плашка с подсказкой."""

    def __init__(self):
        super().__init__()
        self.title = self.hint = ""
        self.accent = PINK
        self.setFixedHeight(208)

    def set_text(self, title, hint, accent=PINK):
        if (title, hint, accent) == (self.title, self.hint, self.accent):
            return
        self.title, self.hint, self.accent = title, hint, accent
        self.setAccessibleName(f"{title}. {hint}")
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        p.save()
        p.translate(0, 34)
        p.rotate(-3.5)
        paint_brush(p, QRectF(-50, 2, w + 20, 122), INK)
        text = self.title.upper()
        font = fitted(text, 84, w - 90)
        p.setFont(font)
        box = QRectF(22, 4, w, 112)
        p.setPen(QColor(self.accent))
        p.drawText(box.translated(3, 3), Qt.AlignVCenter | Qt.AlignLeft, text)
        p.setPen(QColor(PAPER))
        p.drawText(box, Qt.AlignVCenter | Qt.AlignLeft, text)
        y = 126                                    # росчерк-молния
        polygon(p, QPolygonF([QPointF(-10, y + 8), QPointF(w * 0.46, y - 4), QPointF(w * 0.44, y + 3),
                              QPointF(w * 0.86, y - 9), QPointF(w * 0.41, y + 13),
                              QPointF(w * 0.43, y + 5)]), self.accent, None)
        p.restore()
        font = self.font()
        font.setPixelSize(15)
        font.setBold(True)
        m = QFontMetricsF(font)
        limit = w - 40
        flags = Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap
        need = m.boundingRect(QRectF(0, 0, limit - 34, 200), flags, self.hint)
        h = min(need.height(), 42) + 12
        plate = QRectF(14, self.height() - h - 6, need.width() + 36, h)
        polygon(p, slant(plate, 8), INK, WHITE, 2)
        p.setFont(font)
        p.setPen(QColor(WHITE))
        p.drawText(plate.adjusted(18, 0, -10, 0), flags, self.hint)


class Television(QWidget):
    """Старый телевизор из README: пока ждём хлопок, показывает звук, потом камеру."""

    def __init__(self):
        super().__init__()
        self.image = None
        self.levels = [0.0] * 40
        self.limit = 0.2
        self.mode = "sleep"      # sleep | starting | active | off
        self.setFixedSize(344, 214)

    def set_mode(self, mode):
        self.mode = mode
        if mode != "active":
            self.image = None
        self.setAccessibleName({"sleep": tr("Микрофон слушает"), "starting": tr("Камера включается"),
                                "active": tr("Изображение с камеры")}.get(mode, tr("Пауза")))
        self.update()

    def set_frame(self, image):
        self.image = image
        self.update()

    def set_level(self, value, limit):
        self.levels = self.levels[1:] + [value]
        self.limit = limit
        if self.mode == "sleep":
            self.update()

    def _text(self, p, x, y, text, px, color=WHITE):
        p.setFont(tv_font(px))
        for dx, c in ((-1.5, "#ff2d2d"), (1.5, "#19c8ff"), (0, color)):   # разъехавшиеся цвета
            c = QColor(c)
            c.setAlpha(255 if dx == 0 else 150)
            p.setPen(c)
            p.drawText(QPointF(x + dx, y), text)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        outer = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        p.setPen(QPen(QColor("#3a3a40"), 2))
        p.setBrush(QColor("#050507"))
        p.drawRoundedRect(outer, 18, 18)
        screen = outer.adjusted(8, 8, -8, -8)
        clip = QPainterPath()
        clip.addRoundedRect(screen, 12, 12)
        p.setClipPath(clip)
        if self.mode == "active" and self.image:
            k = max(screen.width() / self.image.width(), screen.height() / self.image.height())
            w, h = screen.width() / k, screen.height() / k
            p.drawImage(screen, self.image, QRectF((self.image.width() - w) / 2,
                                                   (self.image.height() - h) / 2, w, h))
            p.fillRect(QRectF(screen.left(), screen.top(), screen.width(), 30), QColor(0, 0, 0, 120))
            self._text(p, 24, 32, "CH 02  " + tr("КАМЕРА"), 20)
        elif self.mode == "sleep":
            self._text(p, 24, 40, "CH 01", 20, TV_RED)
            self._text(p, 24, 72, tr("МИКРОФОН"), 34)
            base, top, step = screen.bottom() - 22, 74, (screen.width() - 32) / 40
            p.setPen(Qt.NoPen)
            for i, v in enumerate(self.levels):
                loud = v >= self.limit
                p.setBrush(QColor(YELLOW if loud else TV_RED))
                h = max(3, min(v, 1) ** 0.6 * top)
                p.drawRect(QRectF(24 + i * step, base - h, step - 2.5, h))
            y = base - min(self.limit, 1) ** 0.6 * top
            p.setPen(QPen(QColor(255, 255, 255, 130), 1, Qt.DashLine))
            p.drawLine(QPointF(24, y), QPointF(screen.right() - 16, y))
        else:
            title, note = ((tr("НАСТРОЙКА"), tr("камера включается")) if self.mode != "off"
                           else (tr("ПАУЗА"), tr("хлопки не слушаю")))
            self._text(p, 24, 40, "CH 00", 20, TV_RED)
            self._text(p, 24, 112, title, 46)
            self._text(p, 24, 140, note, 20)
        p.setPen(QPen(QColor(0, 0, 0, 70), 1))
        for y in range(int(screen.top()), int(screen.bottom()), 3):
            p.drawLine(int(screen.left()), y, int(screen.right()), y)


class DialogBanner(QWidget):
    """Шапка окна: ночной фон, лицо героя и заголовок."""

    def __init__(self, title, art, color, middle):
        super().__init__()
        self.title, self.art, self.color, self.middle = title, art, color, middle
        self.setFixedHeight(92)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(NIGHT))
        shape = QPolygonF([QPointF(w * 0.52, 0), QPointF(w, 0), QPointF(w, h), QPointF(w * 0.44, h)])
        path = QPainterPath()
        path.addPolygon(shape)
        p.save()
        p.setClipPath(path)
        p.drawPixmap(int(w * 0.44), 0, frame(self.art, int(w * 0.56) + 2, h, 0,
                                             self.devicePixelRatioF(), self.middle))
        p.restore()
        p.setPen(QPen(QColor(self.color), 7))
        p.drawLine(QPointF(w * 0.52, -4), QPointF(w * 0.44, h + 4))
        p.fillRect(0, h - 5, w, 5, QColor(INK))
        p.setFont(fitted(self.title.upper(), 44, w * 0.42 - 24))
        p.setPen(QColor(self.color))
        box = QRectF(20, 0, w * 0.45, h - 5)
        p.drawText(box.translated(3, 3), Qt.AlignVCenter, self.title.upper())
        p.setPen(QColor(WHITE))
        p.drawText(box, Qt.AlignVCenter, self.title.upper())


class Overlay(QWidget):
    """Окно поверх всех остальных. Не берёт фокус и пропускает мышь."""
    def __init__(self, width, height):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
                         | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(width, height)
        self.private = True      # не показывать на демонстрации экрана и снимках

    def appear(self):
        """Внизу того монитора, где активное окно."""
        corner = system.active_monitor()
        screens = QApplication.screens()
        screen = next((s for s in screens
                       if (s.geometry().x(), s.geometry().y()) == corner), screens[0])
        area = screen.availableGeometry()
        self.move(self._spot(area))
        self.show()
        self._protect()

    def _spot(self, area):
        return QPoint(area.center().x() - self.width() // 2, area.bottom() - self.height() - 16)

    def _protect(self):
        # 0x11: окно видно на экране, но не в захвате
        ctypes.windll.user32.SetWindowDisplayAffinity(
            ctypes.c_void_p(int(self.winId())), 0x11 if self.private else 0)

    def vanish(self):
        """Убирает окно и ждёт, пока оно исчезнет с экрана: перед скриншотом."""
        if self.isVisible():
            self.hide()
            ctypes.windll.dwmapi.DwmFlush()


class CutIn(Overlay):
    """Большой баннер с героем: только для начала, успеха и ошибки."""
    LOOKS = {   # кадр, цвет плиты, цвет текста, возглас
        "wake": ("cut-wake", YELLOW, INK, "СЛЫШУ!"),
        "done": ("cut-done", "#d9447c", INK, "ЕСТЬ!"),
        "fail": ("cut-fail", WHITE, ERROR, "МИМО!"),
    }

    def __init__(self):
        super().__init__(820, 282)
        self.kind, self.text = "done", ""
        self.t = 1.0
        self.slide = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=170)
        self.slide.setEasingCurve(QEasingCurve.OutCubic)
        self.slide.valueChanged.connect(self._step)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.hide)

    def _step(self, value):
        self.t = value
        self.update()

    def play(self, kind, text, ms=1500):
        fresh = not self.isVisible()
        self.kind, self.text = kind, text
        self.slide.stop()
        self.t = 1.0
        if fresh and motion_enabled():
            self.t = 0.0
            self.slide.start()
        self.update()
        self.appear()
        self.timer.start(ms)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        art_name, color, ink, shout = self.LOOKS[self.kind]
        w, h = self.width(), self.height()
        p.setOpacity(min(1.0, self.t * 1.6))
        p.translate((1 - self.t) * -120, 0)
        # полоса с кадром
        strip = QPolygonF([QPointF(34, 46), QPointF(w - 8, 14), QPointF(w - 34, 200), QPointF(8, 228)])
        polygon(p, strip.translated(6, 7), INK, None)
        path = QPainterPath()
        path.addPolygon(strip)
        p.save()
        p.setClipPath(path)
        # слева место под плиту, справа герой: лицо и рука ничем не закрыты
        p.fillRect(self.rect(), QColor(color))
        p.setPen(QPen(QColor(8, 9, 13, 45), 5))
        for x in range(-200, 400, 15):
            p.drawLine(x, h, x + 90, 0)
        top, low = w * 0.445, w * 0.385
        side = QPainterPath()
        side.addPolygon(QPolygonF([QPointF(top, 0), QPointF(w, 0), QPointF(w, h), QPointF(low, h)]))
        p.setClipPath(side, Qt.IntersectClip)
        p.save()
        p.translate(w * 0.705, 121)
        p.rotate(-2.2)
        p.drawPixmap(-270, -120, frame(art_name, 540, 240, 430, self.devicePixelRatioF()))
        p.restore()
        p.setPen(QPen(QColor(INK), 9))
        p.drawLine(QPointF(top, 0), QPointF(low, h))
        p.restore()
        polygon(p, strip, Qt.transparent, INK, 5)
        p.setPen(QPen(QColor(color), 5))
        p.drawLine(QPointF(38, 40), QPointF(w - 6, 8))
        # рваная плита с возгласом
        p.save()
        p.translate(-(1 - self.t) * 90, 0)
        p.translate(w * 0.207, 137)
        p.rotate(-5)
        bw = 286
        slab = QPolygonF([QPointF(x, y) for x, y in (
            (-bw / 2 + 14, -48), (bw / 2 + 8, -52), (bw / 2 - 6, -18), (bw / 2 + 12, -22),
            (bw / 2 - 12, 48), (-bw / 2 - 8, 52), (-bw / 2 + 6, 16), (-bw / 2 - 12, 20))])
        polygon(p, slab.translated(8, 9), INK)
        polygon(p, slab, color, INK, 5)
        p.setFont(fitted(tr(shout), 74, bw - 46))
        p.setPen(QColor(ink))
        p.drawText(QRectF(-bw / 2, -50, bw, 100), Qt.AlignCenter, tr(shout))
        p.restore()
        # что происходит: подпись под полосой
        font = fitted(self.text, 23, w - 120)
        if font.pixelSize() < 15:
            font = display_font(15)
        text = elided(font, self.text, w - 90)
        width = QFontMetricsF(font).horizontalAdvance(text) + 44
        plate = QRectF(w - width - 26, 214, width, 40)
        polygon(p, slant(plate, 9), INK, WHITE, 2.5)
        p.setFont(font)
        p.setPen(QColor(WHITE))
        p.drawText(plate, Qt.AlignCenter, text)


class Chip(Overlay):
    """Маленькая плашка о ходе жеста: что показать дальше и что тогда случится."""
    TILE, NAME, EDGE = 58, 225, 26

    def __init__(self):
        super().__init__(200, 96)
        self.title, self.options, self.passed, self.fill = "", [], None, 0.0
        self.key = None
        self.shift = 0.0
        self.shaken = False
        self.wobble = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=320)
        self.wobble.valueChanged.connect(self._wobble)
        self.leave = QVariantAnimation(self, startValue=1.0, endValue=0.0, duration=160)
        self.leave.valueChanged.connect(self.setWindowOpacity)
        self.leave.finished.connect(self.hide)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.fade)

    def _wobble(self, t):
        self.shift = 9 * math.sin(t * math.tau * 3) * (1 - t)
        self.update()

    def tell(self, title, options=(), passed=None, fill=0.0, ms=0):
        """options: [(поза, название)]. passed: уже показанная поза. ms=0: пока не уберут."""
        key = (title, tuple(name for _, name in options), passed is not None)
        fresh = key != self.key or not self.isVisible() or self.leave.state() != self.leave.State.Stopped
        if fresh:
            self.key, self.shaken = key, False
            self.title, self.options, self.passed = title, list(options), passed
            self.leave.stop()
            self.setWindowOpacity(1.0)
            self.setFixedSize(self._measure(), 96)
            self.appear()
        if fresh or abs(fill - self.fill) > 0.02:
            self.fill = fill
            self.update()
        self.timer.stop()
        if ms:
            self.timer.start(ms)

    def shake(self):
        """Один раз за жест: показали не ту позу."""
        if not self.shaken:
            self.shaken = True
            if motion_enabled():
                self.wobble.start()

    def fade(self):
        self.timer.stop()
        if self.isVisible() and self.leave.state() == self.leave.State.Stopped:
            if motion_enabled():
                self.leave.start()
            else:
                self.hide()

    def vanish(self):
        self.timer.stop()
        self.leave.stop()
        super().vanish()

    def _name(self, text):
        """(шрифт, название в пределах ширины, ширина)."""
        font = fitted(text, 20, self.NAME)
        if font.pixelSize() < 17:
            font = display_font(17)
        text = elided(font, text, self.NAME)
        return font, text, QFontMetricsF(font).horizontalAdvance(text) + 6

    def _title_width(self):
        return QFontMetricsF(display_font(24)).horizontalAdvance(self.title.upper()) + 8

    def _measure(self):
        width = 2 * self.EDGE + self._title_width() + (self.TILE + 14 if self.passed else 0)
        for _, name in self.options:
            width += 14 + self.TILE + 10 + self._name(name.upper())[2]
        return round(width) + 14

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.shift, 0)
        body, d = QRectF(8, 6, self.width() - 22, 78), 13
        shape = slant(body, d)
        polygon(p, slant(body.translated(5, 6), d), PINK)
        polygon(p, shape, PAPER)
        if self.fill > 0:
            path = QPainterPath()
            path.addPolygon(shape)
            p.save()
            p.setClipPath(path)
            polygon(p, slant(QRectF(body.left(), body.top(), body.width() * self.fill + d,
                                    body.height()), d), YELLOW, None)
            p.restore()
        polygon(p, shape, Qt.transparent, INK, 3)
        x, y = self.EDGE + 2, body.center().y() - self.TILE / 2

        def tile(pose, back, cuff):
            polygon(p, slant(QRectF(x, y, self.TILE, self.TILE), 7), back)
            paint_hand(p, x, y, self.TILE, pose, WHITE, back, cuff)

        if self.passed:
            tile(self.passed, PINK, YELLOW)
            x += self.TILE + 14
        p.setFont(display_font(24))
        p.setPen(QColor(PINK_DEEP if self.options else INK))
        p.drawText(QRectF(x, body.top(), 600, body.height()), Qt.AlignVCenter, self.title.upper())
        x += self._title_width()
        for pose, name in self.options:
            x += 14
            tile(pose, INK, PINK)
            x += self.TILE + 10
            font, name, width = self._name(name.upper())
            p.setFont(font)
            p.setPen(QColor(INK))
            p.drawText(QRectF(x, body.top(), width + 10, body.height()), Qt.AlignVCenter, name)
            x += width


class Cross(Overlay):
    """Крестик на карточке. Отдельное окно: мышь ловит только он, а не вся карточка."""
    clicked = Signal()

    def __init__(self):
        super().__init__(36, 36)
        self.setWindowFlag(Qt.WindowTransparentForInput, False)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tr("Скрыть до следующего хлопка"))

    def place(self, x, y, private):
        self.private = private
        self.move(x, y)
        self.show()
        self.raise_()
        self._protect()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        polygon(p, slant(QRectF(3, 3, 30, 30), 5), PINK if self.underMouse() else INK, WHITE, 2)
        p.setPen(QPen(QColor(WHITE), 3.5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(13, 13), QPointF(23, 23))
        p.drawLine(QPointF(23, 13), QPointF(13, 23))


class Guard(Overlay):
    """Рэйна в углу экрана: смотрит, пока включена камера, а когда программа засыпает, зевает и спит.

    Движется, даже если анимация в Windows выключена: по ней видно, что происходит.
    """
    SLEEP_MS = 4200         # столько видно «Сплю»

    def __init__(self):
        super().__init__(430, 190)
        self.mode, self.title, self.hint = "", "", ""
        self.left = 1.0         # доля времени до сна
        self.lid = 0.0          # 0: спит, 0.5: зевает, 1: смотрит
        self.t = 0.0            # ход сна
        self.blink = QVariantAnimation(self)
        self.blink.valueChanged.connect(self._move_lid)
        self.dream = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=self.SLEEP_MS)
        self.dream.valueChanged.connect(self._dream)
        self.dream.finished.connect(self.hide)
        self.avoid = list       # что нельзя закрывать: функция, которая даёт прямоугольники на экране
        self.closed = False     # пользователь скрыл карточку: до следующего пробуждения
        self.cross = Cross()
        self.cross.clicked.connect(self._close_card)

    def _spot(self, area):
        """Правый нижний угол, а если там картинка с камеры, то первый свободный."""
        right, low = area.right() - self.width() - 8, area.bottom() - self.height() - 16
        spots = [QPoint(right, low), QPoint(area.left() + 8, low),
                 QPoint(right, area.top() + 8), QPoint(area.left() + 8, area.top() + 8)]
        taken = self.avoid()
        return next((s for s in spots if not any(QRect(s, self.size()).intersects(r) for r in taken)), spots[0])

    def _dodge(self):
        """Окно с камерой открыли, закрыли или передвинули, пока карточка на экране."""
        spot = self._spot(self.screen().availableGeometry())
        if spot != self.pos():
            self.move(spot)
            self._place_cross()

    def _place_cross(self):
        if self.mode in ("wake", "watch"):
            self.cross.place(self.x() + self.width() - 40, self.y() + 72, self.private)
        else:
            self.cross.hide()

    def _close_card(self):
        self.closed = True
        self.hide()

    def _move_lid(self, value):
        self.lid = value
        self.update()

    def _dream(self, value):
        self.t = value
        self.setWindowOpacity(min(1.0, (1 - value) * 8))
        self.update()

    def _change(self, mode, title, hint, lid, ms):
        """False, если это уже показано."""
        if self.isVisible() and (mode, title, hint) == (self.mode, self.title, self.hint):
            self._dodge()
            return False
        if not self.isVisible():
            self.lid = 1.0 if mode in ("sleep", "pause") else 0.0
        self.mode, self.title, self.hint = mode, title, hint
        self.dream.stop()
        self.blink.stop()
        self.t = 0.0
        self.setWindowOpacity(1.0)
        self.blink.setStartValue(float(self.lid))
        self.blink.setEndValue(float(lid))
        self.blink.setDuration(ms)
        self.blink.start()
        self.update()
        self.appear()
        self._place_cross()
        return True

    def wake(self, title):
        self.left = 1.0
        self.closed = False
        self._change("wake", title, "", 0.5, 350)

    def watch(self, title, left):
        """left: доля времени, которая осталась до сна."""
        if self.closed:
            return
        if not self._change("watch", title, "", 1.0, 220) and abs(left - self.left) < 0.01:
            return
        self.left = left
        self.update()

    def sleep(self, title, hint, pause=False):
        if self._change("pause" if pause else "sleep", title, hint, 0.0, 1700):
            self.dream.start()

    def hide(self):
        self.blink.stop()
        self.dream.stop()
        self.cross.hide()
        super().hide()

    def _frames(self):
        """[(рисунок, непрозрачность)]: кадры сменяются быстро, зевок держится дольше."""
        def fade(start):
            return min(1.0, max(0.0, (self.lid - start) / 0.14))
        yawn, awake = fade(0.14), fade(0.76)
        if awake > 0:
            return [("reina-yawn", 1.0), ("reina-awake", awake)][awake == 1:]
        return [("reina-asleep", 1.0), ("reina-yawn", yawn)][yawn == 1:]

    def _paint_hero(self, p, panel):
        """Кадр с героиней в наклонной рамке."""
        night = self.mode in ("sleep", "pause")
        shape = slant(panel, 16)
        polygon(p, slant(panel.translated(6, 7), 16), SKY_DEEP if night else PINK)
        path = QPainterPath()
        path.addPolygon(shape)
        p.save()
        p.setClipPath(path)
        p.fillRect(panel.adjusted(-20, 0, 20, 0), QColor(SKY if night else YELLOW))
        p.setPen(QPen(QColor(8, 9, 13, 40), 5))
        for x in range(-160, 200, 15):
            p.drawLine(QPointF(panel.left() + x, panel.bottom()), QPointF(panel.left() + x + 80, panel.top()))
        p.translate(panel.center())
        if night:                                   # ровно дышит во сне
            calm = 1 - self.lid
            p.rotate(-2 * calm)
            p.translate(0, calm * (2 + 2 * math.sin(self.t * 13)))
        side = panel.width() + 20
        dots = round(side * self.devicePixelRatioF())
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for name, opacity in self._frames():
            small = art_scaled(name, dots, dots)
            p.setOpacity(opacity)
            p.drawPixmap(QRectF(-side / 2, -side / 2 + 3, side, side), small, QRectF(small.rect()))
        p.restore()
        if night:                                   # свет погас
            p.save()
            p.setClipPath(path)
            p.fillRect(panel.adjusted(-20, 0, 20, 0), QColor(27, 18, 54, round(45 * (1 - self.lid))))
            p.restore()
        polygon(p, shape, Qt.transparent, INK, 4)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        night = self.mode in ("sleep", "pause")
        text = max(QFontMetricsF(display_font(29)).horizontalAdvance(self.title.upper()),
                   QFontMetricsF(display_font(17)).horizontalAdvance(self.hint), 130) + 6
        room = self.width() - 204.0
        text = min(text, room)
        body, d = QRectF(self.width() - text - 68, 96, text + 54, 76), 13
        panel = QRectF(body.left() - 112, 34, 138, 138)
        polygon(p, slant(body.translated(5, 6), d), SKY_DEEP if night else PINK)
        polygon(p, slant(body, d), NIGHT if night else PAPER, INK, 3)
        self._paint_hero(p, panel)
        x = panel.right() + 10
        p.setPen(QColor(WHITE if night else INK))
        p.setFont(fitted(self.title.upper(), 29, text))
        top = 20 if self.mode == "wake" else 8
        p.drawText(QRectF(x, body.top() + top, text + 10, 36), Qt.AlignVCenter, self.title.upper())
        if night:
            p.setPen(QColor(YELLOW))
            p.setFont(fitted(self.hint, 17, text))
            p.drawText(QRectF(x - 2, body.top() + 42, text + 10, 24), Qt.AlignVCenter, self.hint)
        elif self.mode == "watch":                  # сколько осталось до сна
            bar = QRectF(x - 2, body.top() + 49, body.right() - x - 14, 12)
            polygon(p, slant(bar, 3), "#d8d0c0", INK, 1.5)
            if self.left > 0.02:
                polygon(p, slant(QRectF(bar.left(), bar.top(), max(8.0, bar.width() * self.left), 12), 3),
                        PINK if self.left > 0.35 else ERROR, INK, 1.5)
        if self.mode == "sleep" and self.lid < 0.15:
            for i in range(3):                      # буквы всплывают одна за другой
                t = self.t * 2.4 - 0.85 - i * 0.33
                if t < 0:
                    continue
                t %= 1.0
                p.setOpacity(min(1.0, 4 * t, 3 * (1 - t)))
                font = display_font(round(18 + 18 * t))
                spot = QPointF(panel.right() - 14 + 74 * t + 4 * math.sin(t * 9), panel.top() + 48 - 48 * t)
                path = QPainterPath()
                path.addText(spot, font, "Z")
                p.setPen(QPen(QColor(INK), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
                p.fillPath(path, QColor(YELLOW))
