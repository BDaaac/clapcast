"""Рука по 21 точке MediaPipe: объёмный силуэт в духе гравюры из атласа жестов.

Мелко (значок): сплошная заливка с просветами между пальцами, как в пиктограммах Isotype.
Крупно: белая рука с контуром, штриховкой теневой стороны, складками и манжетой.
Порядок частей берётся из глубины (world z), поэтому кулак и согнутые пальцы читаются.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPainterPathStroker, QPen, QPolygonF

FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))
RADII = (0.138, 0.120, 0.108, 0.096)
THUMB = (0.175, 0.145, 0.115)          # точки 2, 3, 4


def lerp_pose(a, b, t):
    return {k: [[x + (y - x) * t for x, y in zip(p, q)] for p, q in zip(a[k], b[k])]
            for k in ("points", "world")}


def _circle(c, r):
    path = QPainterPath()
    path.addEllipse(c, r, r)
    return path


def _capsule(a, ra, b, rb):
    """Сужающийся отрезок пальца."""
    out = _circle(a, ra).united(_circle(b, rb))
    d = b - a
    length = math.hypot(d.x(), d.y())
    if length > abs(ra - rb) + 1e-6:
        u = d / length
        n = QPointF(-u.y(), u.x())
        cos = (ra - rb) / length
        sin = math.sqrt(max(0.0, 1 - cos * cos))
        e1, e2 = u * cos + n * sin, u * cos - n * sin
        quad = QPainterPath()
        quad.addPolygon(QPolygonF([a + e1 * ra, b + e1 * rb, b + e2 * rb, a + e2 * ra]))
        quad.closeSubpath()
        out = out.united(quad)
    return out


def _chain(points, radii):
    path = QPainterPath()
    for i in range(len(points) - 1):
        path = path.united(_capsule(points[i], radii[i], points[i + 1], radii[i + 1]))
    return path


class Figure:
    """Геометрия одной позы в единицах «длина ладони = 1», запястье в (0, 0)."""

    def __init__(self, pose):
        pts, world = pose["points"], pose["world"]

        def d3(a, b):
            return math.dist(world[a], world[b])

        ratios = sorted(
            math.dist(pts[a], pts[b]) / max(math.dist(world[a][:2], world[b][:2]), 1e-6)
            for a, b in ((0, 5), (0, 9), (0, 13), (0, 17), (5, 17)))
        unit = max(ratios[2] * sum(d3(0, i) for i in (5, 9, 13, 17)) / 4, 1e-6)
        x0, y0 = pts[0]
        # зеркально, как в окне камеры
        self.q = [QPointF(-(x - x0) / unit, (y - y0) / unit) for x, y in pts]
        self.z = [p[2] for p in world]
        self.curled = []
        for a, b, c, d in FINGERS:
            full = d3(a, b) + d3(b, c) + d3(c, d)
            self.curled.append(d3(a, d) < 0.72 * full)

        q = self.q
        axis = q[9] - q[0]
        self.up = axis / max(math.hypot(axis.x(), axis.y()), 1e-6)
        n = QPointF(-self.up.y(), self.up.x())
        side = 1 if QPointF.dotProduct(q[5] - q[17], n) >= 0 else -1
        self.side = n * side                      # в сторону большого пальца
        self.wrist_a = self.side * 0.27
        self.wrist_b = self.side * -0.29
        self.palm_poly = QPolygonF([self.wrist_a, q[1], q[2], q[5], q[9], q[13], q[17], self.wrist_b])
        palm_mcp = sum(self.z[i] for i in (5, 9, 13, 17)) / 4
        core = QPainterPath()
        core.addPolygon(self.palm_poly)
        self.thumb_front = (core.contains(q[4]) or core.contains(q[3])
                            or (self.z[4] < palm_mcp - 0.03))

    # --- части в порядке рисования ---
    def parts(self, inset):
        """[(путь, нужен ли разделительный контур)] снизу вверх."""
        q = self.q
        thumb = _chain([q[2], q[3], q[4]], [r - inset for r in THUMB])
        order = sorted(range(4), key=lambda f: -sum(self.z[i] for i in FINGERS[f]))
        out = []
        if not self.thumb_front:
            out.append((thumb, True))
        for f in order:
            a, b, c, d = FINGERS[f]
            k = 0.86 if f == 3 else 1.0
            r = [x * k - inset for x in RADII]
            if self.curled[f]:
                out.append((_capsule(q[a], r[0], q[b], r[1]), True))
            else:
                out.append((_chain([q[a], q[b], q[c], q[d]], r), True))

        core = QPainterPath()
        core.addPolygon(self.palm_poly)
        core.closeSubpath()
        stroker = QPainterPathStroker()
        stroker.setWidth(2 * (0.125 - inset))
        stroker.setJoinStyle(Qt.RoundJoin)
        palm = core.united(stroker.createStroke(core)).simplified()
        palm = palm.united(_capsule(q[1], 0.2 - inset, q[2], THUMB[0] - inset))
        out.append((palm, False))

        for f in order:
            if self.curled[f]:
                a, b, c, d = FINGERS[f]
                k = 0.86 if f == 3 else 1.0
                r = [x * k - inset for x in RADII]
                out.append((_chain([q[b], q[c], q[d]], [r[1] * 1.04, r[2], r[3]]), True))
        if self.thumb_front:
            out.append((thumb, True))
        return out

    def cuff(self):
        u, s = self.up, self.side
        top, bottom = u * 0.02, u * -0.40
        path = QPainterPath()
        path.addPolygon(QPolygonF([top + s * 0.43, bottom + s * 0.52,
                                   bottom - s * 0.54, top - s * 0.45]))
        path.closeSubpath()
        return path

    def bounds(self, cuff=True):
        rect = QRectF(self.q[0], self.q[0])
        for p in self.q:
            rect = rect.united(QRectF(p.x() - 0.14, p.y() - 0.14, 0.28, 0.28))
        rect = rect.united(QRectF(-0.4, -0.4, 0.8, 0.8))
        if cuff:
            rect = rect.united(self.cuff().boundingRect())
        return rect


def _hatch(painter, path, color, width):
    shadow = path.subtracted(path.translated(-0.075, -0.045))
    painter.save()
    painter.setClipPath(shadow, Qt.IntersectClip)
    painter.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap))
    box = shadow.boundingRect()
    step = 0.052
    span = box.width() + box.height()
    x = math.floor((box.left()) / step) * step
    while x < box.left() + span:
        painter.drawLine(QPointF(x, box.top()), QPointF(x - box.height(), box.bottom()))
        x += step
    painter.restore()


def _creases(painter, fig, color, width):
    q = fig.q
    painter.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap))
    painter.setBrush(Qt.NoBrush)
    for f, (a, b, c, d) in enumerate(FINGERS):
        if fig.curled[f]:
            continue
        for joint, prev, r in ((b, a, RADII[1]), (c, b, RADII[2])):
            v = q[joint] - q[prev]
            v /= max(math.hypot(v.x(), v.y()), 1e-6)
            n = QPointF(-v.y(), v.x())
            path = QPainterPath(q[joint] - n * r * 0.55)
            path.quadTo(q[joint] - v * r * 0.3, q[joint] + n * r * 0.55)
            painter.drawPath(path)
    if sum(fig.curled) < 3:
        def mix(a, b, t):
            return q[a] * (1 - t) + q[b] * t
        life = QPainterPath(mix(2, 5, 0.55))
        life.quadTo(mix(0, 9, 0.52) + fig.side * 0.04, fig.side * 0.08 + fig.up * 0.1)
        painter.drawPath(life)
        head = QPainterPath(mix(2, 5, 0.62))
        head.quadTo(mix(0, 9, 0.72), mix(0, 17, 0.66))
        painter.drawPath(head)


def draw_hand(painter, pose, rect, ink="#1f2fb8", paper="#ffffff", fill="#ffffff",
              cuff="#ffce1f", anchor=None, shade=None):
    """Рисует позу в rect. anchor="wrist": запястье стоит на месте (для живого видео)."""
    fig = Figure(pose)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if anchor == "wrist":
        k = min(rect.width() / 2.9, rect.height() / 2.75)
        painter.translate(rect.center().x(), rect.bottom() - 0.45 * k)
    else:
        box = fig.bounds(cuff is not None)
        k = min(rect.width() / box.width(), rect.height() / box.height())
        painter.translate(rect.center())
        painter.translate(-box.center().x() * k, -box.center().y() * k)
    painter.scale(k, k)

    ink, paper, fill = QColor(ink), QColor(paper), QColor(fill)
    detailed = min(rect.width(), rect.height()) >= 140   # одинаково для всех поз
    px = 1 / k

    def layer(color, inset, line, line_width, hatch=False):
        for path, separate in fig.parts(inset):
            if separate and line_width:
                painter.strokePath(path, QPen(line, 2 * line_width, Qt.SolidLine,
                                              Qt.RoundCap, Qt.RoundJoin))
            painter.fillPath(path, color)
            if hatch:
                _hatch(painter, path, QColor(shade or ink), min(max(0.010, px), 1.8 * px))

    if detailed:
        t = min(max(0.022, 1.3 * px), 3.4 * px)   # толщина контура, не толще 3 px
        layer(ink, -t * 0.35, ink, 0)
        layer(fill, t * 0.65, ink, t, hatch=True)
        _creases(painter, fig, ink, max(0.012, px))
    else:
        layer(ink, 0.004, paper, max(0.040, 1.3 * px))

    if cuff is not None:
        path = fig.cuff()
        painter.strokePath(path, QPen(ink if detailed else paper,
                                      max(0.05, 2.4 * px), Qt.SolidLine, Qt.RoundCap,
                                      Qt.RoundJoin))
        painter.fillPath(path, QColor(cuff))
        if detailed:
            u, s = fig.up, fig.side
            painter.setPen(QPen(ink, max(0.018, px), Qt.SolidLine, Qt.FlatCap))
            painter.drawLine(u * -0.11 + s * 0.455, u * -0.11 - s * 0.474)
            painter.drawLine(u * -0.17 + s * 0.468, u * -0.17 - s * 0.488)
            painter.setBrush(ink)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(u * -0.29 - s * 0.30, 0.04, 0.04)
    painter.restore()
