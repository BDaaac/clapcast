"""Управление ноутбуком жестами: окно, трей, редактор команд."""
import light  # noqa: F401  первым: до numpy
import logging
import logging.handlers
import sys
import time
import uuid

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QRect, QRectF, Qt, QThread, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QMessageBox,
    QPlainTextEdit, QProgressBar, QScrollArea, QSlider,
    QSpinBox, QStackedWidget, QSystemTrayIcon, QToolButton, QVBoxLayout, QWidget)

import actions
import lang
import phone
import skin
import store
import system
from actions import title as title_of
from engine import HOTKEYS, Camera, Hotkey, Microphone
from lang import tr
from poses import conflict, is_palms, needs_hold, pose_from_file, same_pose
from skin import (
    MUTED, Backdrop, Chip, CommandPlate, CutIn, DialogBanner, Guard, HandIcon, Headline,
    IconButton, SlantButton, Switch, Television, apply_style)

APP_NAME = "Жесты"
SERVER = "gesture-control-app"
PHONE_APP = "https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-camera.apk"
MAX_STEPS = 4
STUCK_SEC = 8           # столько не узнаём позу в пробе, прежде чем предложить переснять


def label(text, name=None, wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    if name:
        w.setObjectName(name)
    w.setWordWrap(wrap)
    return w


def button(text, slot, name=None, px=17):
    b = SlantButton(text, name, px)
    b.clicked.connect(lambda: slot())
    b.setAutoDefault(False)
    return b


def clear(layout):
    while layout.count():
        w = layout.takeAt(0).widget()
        w.hide()
        w.deleteLater()


def app_icon(pose, kind="wait"):
    """Значок различается и цветом, и рисунком: wait | active | pause | fail."""
    fill = {"wait": skin.PINK, "active": skin.YELLOW, "pause": "#8a8578", "fail": skin.ERROR}[kind]
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    skin.polygon(p, skin.slant(QRectF(1, 1, 62, 62), 8), fill, None)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(skin.WHITE))
    if kind == "pause":
        p.drawRect(19, 15, 10, 34)
        p.drawRect(35, 15, 10, 34)
    elif kind == "fail":
        p.drawRect(27, 11, 10, 28)
        p.drawRect(27, 44, 10, 10)
    else:
        ink = skin.INK if kind == "active" else skin.WHITE
        skin.draw_hand(p, pose, QRectF(8, 6, 48, 52), ink=ink, paper=fill, cuff=skin.INK)
        if kind == "active":            # точка «идёт запись»
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(skin.ERROR))
            p.drawEllipse(38, 2, 24, 24)
    p.end()
    return QIcon(pixmap)


class ActionPicker(QWidget):
    """Выбор команды: готовая, программа или сайт, клавиши, текст."""

    def __init__(self, action):
        super().__init__()
        self.combo = QComboBox()
        self.combo.setMaxVisibleItems(20)
        for group, items in actions.GROUPS:
            self._header(tr(group))
            for action_id, title, _ in items:
                self.combo.addItem("   " + tr(title), ("builtin", action_id))
        self._header(tr("Своё"))
        self.combo.addItem("   " + tr("Открыть программу, файл или сайт…"), ("open", None))
        self.combo.addItem("   " + tr("Нажать своё сочетание клавиш…"), ("keys", None))
        self.combo.addItem("   " + tr("Напечатать готовый текст…"), ("text", None))

        self.target = QLineEdit()
        self.target.setPlaceholderText(tr("youtube.com или путь к программе"))
        open_row = QWidget()
        row = QHBoxLayout(open_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.target)
        row.addWidget(button(tr("Выбрать файл…"), self._browse))

        keys_row = QWidget()
        row = QHBoxLayout(keys_row)
        row.setContentsMargins(0, 0, 0, 0)
        self.mods = {m: QCheckBox(m) for m in actions.MODIFIERS}
        for box in self.mods.values():
            row.addWidget(box)
        self.key = QComboBox()
        self.key.addItems(list(actions.KEYS))
        row.addWidget(self.key, 1)

        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(tr("Например, ваш адрес или шаблон ответа"))
        self.text.setFixedHeight(80)

        self.stack = QStackedWidget()
        self.pages = {"builtin": QWidget(), "open": open_row, "keys": keys_row, "text": self.text}
        for page in self.pages.values():
            self.stack.addWidget(page)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.combo)
        layout.addWidget(self.stack)
        self.combo.currentIndexChanged.connect(self._changed)
        self._set(action)

    def _header(self, text):
        self.combo.addItem(text)
        item = self.combo.model().item(self.combo.count() - 1)
        item.setFlags(Qt.NoItemFlags)
        item.setForeground(QColor(MUTED))

    def _set(self, action):
        kind, value = action["type"], action["value"]
        wanted = (kind, value if kind == "builtin" else None)
        for i in range(self.combo.count()):
            data = self.combo.itemData(i)
            if data and tuple(data) == wanted:
                self.combo.setCurrentIndex(i)
        if kind == "open":
            self.target.setText(value)
        elif kind == "text":
            self.text.setPlainText(value)
        elif kind == "keys":
            *mods, key = value.split("+")
            for m in mods:
                self.mods[m].setChecked(True)
            self.key.setCurrentText(key)
        self._changed()

    def _changed(self):
        kind = self.combo.currentData()[0]
        self.stack.setCurrentWidget(self.pages[kind])
        self.stack.setVisible(kind != "builtin")
        self.stack.setFixedHeight(max(0, self.pages[kind].sizeHint().height()))

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Что открывать жестом"))
        if path:
            self.target.setText(path)

    def value(self):
        kind, value = self.combo.currentData()
        if kind == "open":
            value = self.target.text().strip()
        elif kind == "text":
            value = self.text.toPlainText()
        elif kind == "keys":
            value = "+".join([m for m, b in self.mods.items() if b.isChecked()]
                             + [self.key.currentText()])
        return {"type": kind, "value": value}


class CommandDialog(QDialog):
    def __init__(self, parent, camera, others, command=None, check=False):
        super().__init__(parent)
        self.camera = camera
        self.others = others
        self.command = command or {
            "id": uuid.uuid4().hex, "name": "", "enabled": True, "steps": [],
            "action": {"type": "builtin", "value": "minimize_all"}}
        self.steps = list(self.command["steps"])
        self.setWindowTitle(tr("Изменить команду") if command else tr("Новая команда"))
        self.setAcceptDrops(True)
        self.setMinimumWidth(740)

        # содержимое прокручивается, а ошибка и кнопки всегда видны внизу
        self.content = QWidget(objectName="paper")
        layout = QVBoxLayout(self.content)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 18, 20, 8)
        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setWidget(self.content)

        layout.addWidget(label(tr("Жест"), "name"))
        layout.addWidget(label(
            tr("Одна поза: её нужно подержать около секунды. Несколько поз: показать по порядку, "
               "например ладонь, потом кулак. Для двух рук есть готовый жест «Ладони вместе»: "
               "разведите открытые ладони и сложите."), "muted", wrap=True))
        self.strip = QHBoxLayout()
        self.strip.setAlignment(Qt.AlignLeft)
        layout.addLayout(self.strip)

        row = QHBoxLayout()
        self.upload = button(tr("Загрузить фото…"), self._upload)
        self.shoot = button(tr("Снять с камеры"), self._toggle_camera)
        self.snap = button(tr("Снять через 3 секунды"), self._countdown, "primary")
        self.test = button(tr("Попробовать жест"), self._toggle_test)
        for b in (self.upload, self.shoot, self.snap):
            row.addWidget(b)
        row.addStretch()
        layout.addLayout(row)

        self.video = label(tr("Включаю камеру…"), "video")
        self.video.setAlignment(Qt.AlignCenter)
        self.video.setFixedSize(520, 292)
        layout.addWidget(self.video)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.testing = False
        self.passed = 0
        self.refilm = None        # какую позу переснимаем
        self.test_step = 0
        self.test_since = self.note_until = 0.0
        self.test_note = label("", "name", wrap=True)
        layout.addWidget(self.progress)
        row = QHBoxLayout()
        row.addWidget(self.test)
        row.addWidget(self.test_note, 1)
        layout.addLayout(row)

        layout.addWidget(label(tr("Что делать"), "name"))
        self.picker = ActionPicker(self.command["action"])
        layout.addWidget(self.picker)
        layout.addWidget(label(tr("Название"), "name"))
        self.name = QLineEdit(title_of(self.command) if command else "")
        self.name.setPlaceholderText(tr("Можно не заполнять"))
        layout.addWidget(self.name)
        layout.addStretch()

        self.error = label("", "error", wrap=True)
        self.replaces = None  # команда, у которой забираем этот жест
        box = QDialogButtonBox()
        box.addButton(button(tr("Отмена"), self.reject), QDialogButtonBox.RejectRole)
        box.addButton(button(tr("Сохранить"), self._save, "primary"), QDialogButtonBox.ActionRole)
        footer = QVBoxLayout()
        footer.setContentsMargins(20, 6, 20, 16)
        footer.addWidget(self.error)
        footer.addWidget(box)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(DialogBanner(tr("Изменить жест") if command else tr("Новый жест"),
                                     "cut-wake", skin.YELLOW, 0.56))
        outer.addWidget(self.scroll, 1)
        outer.addLayout(footer)
        self.picker.combo.currentIndexChanged.connect(lambda: self._fit())

        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self._tick)
        self.seconds = 0
        self.shooting = False
        self.camera.frame.connect(self._show_frame)
        self.camera.failed.connect(self._camera_failed)
        self.camera.recorded.connect(self._recorded)
        self.camera.tracking.connect(self._tracking)
        self.camera.test_passed.connect(self._test_passed)
        self.finished.connect(self._cleanup)
        self._show_camera(False)
        self._rebuild()
        if check:       # «Не срабатывает?»: сразу проба
            self._toggle_camera()
            self._toggle_test()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self, self._fit)

    def _fit(self):
        """Высота по содержимому, но не выше экрана."""
        self.content.layout().activate()
        free = self.screen().availableGeometry()
        height = min(self.content.sizeHint().height() + 210, free.height() - 50)
        self.resize(self.width(), height)
        if self.isVisible() and self.frameGeometry().bottom() > free.bottom():
            self.move(self.x(), max(free.top(), free.bottom() - self.frameGeometry().height()))

    # --- позы ---
    def _rebuild(self):
        self.refilm = None
        clear(self.strip)
        if not self.steps:
            self.strip.addWidget(label(tr("Поз пока нет. Загрузите фото, перетащите их сюда или"), "muted"))
            self.strip.addWidget(button(tr("Ладони вместе"), self._add_palms))
        for i, pose in enumerate(self.steps):
            if i:
                self.strip.addWidget(label("→", "title"))
            cell = QWidget()
            col = QVBoxLayout(cell)
            col.setContentsMargins(0, 0, 0, 0)
            col.addWidget(HandIcon(pose, 92), alignment=Qt.AlignCenter)
            tools = QHBoxLayout()
            for text, tip, slot, enabled in (
                    ("←", tr("Переместить раньше"), lambda i=i: self._move(i), i > 0),
                    ("↻", tr("Переснять эту позу"), lambda i=i: self._refilm(i), not is_palms(pose)),
                    ("✕", tr("Удалить позу"), lambda i=i: self._remove(i), True)):
                t = QToolButton()
                t.setText(text)
                t.setToolTip(tip)
                t.setAccessibleName(tip)
                t.setEnabled(enabled)
                t.clicked.connect(lambda _=False, slot=slot: slot())
                tools.addWidget(t)
            col.addLayout(tools)
            self.strip.addWidget(cell)
        self._stop_test()
        self.upload.setEnabled(self._has_room())
        self.snap.setEnabled(self._has_room() and not self.timer.isActive())
        QTimer.singleShot(0, self, self._fit)

    def _has_room(self):
        """«Ладони вместе» работает только как отдельный жест."""
        return len(self.steps) < MAX_STEPS and not any(map(is_palms, self.steps))

    def _add_palms(self):
        self.error.clear()
        self.timer.stop()
        self._reset_snap()
        self.steps = [store.palms_step()]
        self._rebuild()

    def _refilm(self, i):
        if not self.shooting:
            self._toggle_camera()
        self._stop_test()
        self.refilm = i
        self._countdown()

    def _move(self, i):
        self.steps[i - 1], self.steps[i] = self.steps[i], self.steps[i - 1]
        self._rebuild()

    def _remove(self, i):
        del self.steps[i]
        self.error.clear()
        self._rebuild()

    def add_photos(self, paths):
        problems = []
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            for path in paths:
                if any(map(is_palms, self.steps)):
                    problems.append(tr("К жесту «Ладони вместе» нельзя добавить другие позы."))
                    break
                if len(self.steps) >= MAX_STEPS:
                    problems.append(tr("В жесте может быть не больше {0} поз.", MAX_STEPS))
                    break
                try:
                    self.steps.append(pose_from_file(path))
                except ValueError as e:
                    problems.append(f"{path.replace(chr(92), '/').rsplit('/', 1)[-1]}: {e}")
        finally:
            QApplication.restoreOverrideCursor()
        self.error.setText("\n".join(problems))
        self._rebuild()

    def _upload(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, tr("Фото жеста"), "", tr("Фото (*.jpg *.jpeg *.png *.webp *.bmp)"))
        if paths:
            self.add_photos(paths)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add_photos([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()])

    # --- камера ---
    def _show_camera(self, on):
        self.shooting = on
        self.video.setVisible(on)
        self.snap.setVisible(on)
        self.test.setVisible(on)
        self.progress.setVisible(on)
        self.test_note.setVisible(on)
        self.shoot.setText(tr("Выключить камеру") if on else tr("Снять с камеры"))
        self._fit()

    def _toggle_camera(self):
        self.error.clear()
        self.timer.stop()
        self._reset_snap()
        self.video.setText(tr("Включаю камеру…"))
        self._show_camera(not self.shooting)
        self.camera.set_capture(self.shooting)

    def _stop_test(self):
        self.testing = False
        self.camera.set_test(None)
        self.progress.setValue(0)
        self.test_note.setText("")
        self.test.setText(tr("Попробовать жест"))
        self.test.setEnabled(bool(self.steps))

    def _toggle_test(self):
        if self.testing:
            self._stop_test()
            return
        self.testing = True
        self.passed = self.test_step = 0
        self.test_since, self.note_until = time.monotonic(), 0.0
        self.camera.set_test({**self.command, "steps": self.steps})
        self.test.setText(tr("Закончить пробу"))
        self.test_note.setText(tr("Покажите жест. Команда при пробе не выполняется."))

    def _tracking(self, status):
        """Подсказывает, на какой позе жест застрял."""
        if not self.testing:
            return
        self.progress.setValue(round(status["progress"] * 100))
        now, step = time.monotonic(), status["step"]
        if step != self.test_step:
            self.test_step, self.test_since = step, now
        if now < self.note_until or step >= len(self.steps):
            return
        if status["hint"]:
            text = status["hint"]
        elif status["pose"] is None:
            text = tr("Покажите жест. Команда при пробе не выполняется.")
        elif is_palms(self.steps[0]):
            text = tr("Разведите открытые ладони и сложите их.")
        elif now - self.test_since > STUCK_SEC:
            text = tr("Не узнаю позу {0}. Переснимите её кнопкой ↻ под рисунком.", step + 1)
        else:
            text = tr("Жду позу {0} из {1}", step + 1, len(self.steps))
        self.test_note.setText(text)

    def _test_passed(self):
        if self.testing:
            self.passed += 1
            self.test_since = time.monotonic()
            self.note_until = self.test_since + 2
            self.test_note.setText(tr("Получилось! Распознано раз: {0}", self.passed))

    def _show_frame(self, image):
        if self.shooting:
            self.video.setPixmap(QPixmap.fromImage(image).scaled(
                self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _camera_failed(self, text):
        self.error.setText(text)
        self.timer.stop()
        self._reset_snap()
        self._show_camera(False)

    def _reset_snap(self):
        self.snap.setText(tr("Снять через 3 секунды"))
        self.snap.setEnabled(self._has_room())

    def _countdown(self):
        self.error.clear()
        self.seconds = 3
        self.snap.setEnabled(False)
        self.snap.setText(tr("Снимаю через 3…"))
        self.timer.start()

    def _tick(self):
        self.seconds -= 1
        if self.seconds > 0:
            self.snap.setText(tr("Снимаю через {0}…", self.seconds))
            return
        self.timer.stop()
        self.snap.setText(tr("Держите руку…"))
        self.camera.record()

    def _recorded(self, step):
        if not self.shooting or (self.refilm is None and not self._has_room()):
            return
        if step and self.refilm is not None:
            self.steps[self.refilm] = step
        elif step:
            self.steps.append(step)
        else:
            self.error.setText(tr("Руку было плохо видно или она двигалась. Покажите кисть целиком "
                                  "и подержите её секунду."))
        self._rebuild()
        self._reset_snap()

    # --- сохранение ---
    def problem(self):
        if not self.steps:
            return tr("Добавьте хотя бы одну позу.")
        for i, (a, b) in enumerate(zip(self.steps, self.steps[1:]), 1):
            if same_pose(a, b):
                return tr("Позы {0} и {1} слишком похожи. Замените одну из них.", i, i + 1)
        return actions.validate(self.picker.value())

    def duplicate(self):
        """Команда, у которой уже есть такой же жест, или None."""
        for other in self.others:
            if len(other["steps"]) == len(self.steps) and all(
                    map(same_pose, other["steps"], self.steps)):
                return other
        return None

    def _confirm_replace(self, other):
        box = QMessageBox(QMessageBox.Question, tr("Жест уже занят"),
                          tr("Этот жест сейчас запускает команду «{0}». Заменить её новой?", title_of(other)), parent=self)
        yes = box.addButton(tr("Заменить"), QMessageBox.AcceptRole)
        box.addButton(tr("Отмена"), QMessageBox.RejectRole)
        box.exec()
        return box.clickedButton() is yes

    def _confirm_similar(self, other):
        """Показывает оба жеста рядом. True: сохранить всё равно."""
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("Жесты легко перепутать"))
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        for title, steps in ((tr("Новый жест"), self.steps), (title_of(other), other["steps"])):
            layout.addWidget(label(title, "name"))
            row = QHBoxLayout()
            row.setAlignment(Qt.AlignLeft)
            for pose in steps:
                row.addWidget(HandIcon(pose, 92))
            layout.addLayout(row)
        layout.addWidget(label(tr("Позы почти одинаковые: камера может выполнить не ту команду. "
                                  "Лучше заменить одну из поз."), wrap=True))
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button(tr("Сохранить всё равно"), dialog.accept))
        row.addWidget(button(tr("Изменить жест"), dialog.reject, "primary"))
        layout.addLayout(row)
        return dialog.exec() == QDialog.Accepted

    def _save(self):
        problem = self.problem()
        if problem:
            self.error.setText(tr("Не сохранено. {0}", problem))
            return
        other = self.duplicate()
        if other and not self._confirm_replace(other):
            self.error.setText(tr("Не сохранено. Измените жест или замените старую команду."))
            return
        similar = None if other else conflict({"steps": self.steps}, self.others)
        if similar:
            rival, reason = similar
            if len(rival["steps"]) != len(self.steps):
                self.error.setText(tr("Не сохранено. Жест мешает команде «{0}»: {1}. Начните с "
                                      "другой позы.", title_of(rival), reason))
                return
            if not self._confirm_similar(rival):
                self.error.setText(tr("Не сохранено. Измените жест, чтобы он отличался от «{0}».", title_of(rival)))
                return
        self.replaces = other
        action = self.picker.value()
        self.command = {**self.command, "steps": self.steps, "action": action,
                        "name": self.name.text().strip() or actions.describe(action)}
        self.accept()

    def _cleanup(self):
        self.timer.stop()
        self.camera.frame.disconnect(self._show_frame)
        self.camera.failed.disconnect(self._camera_failed)
        self.camera.recorded.disconnect(self._recorded)
        self.camera.tracking.disconnect(self._tracking)
        self.camera.test_passed.disconnect(self._test_passed)
        self.camera.set_capture(False)


class PhoneFinder(QThread):
    """Сеть опрашивает в фоне, чтобы окно не замирало."""
    found = Signal(object)          # список телефонов
    paired = Signal(object)         # связанный телефон или текст ошибки

    def __init__(self):
        super().__init__()
        self.request = None         # (адрес, порт, код), когда пора связывать
        self.stopping = False

    def run(self):
        while not self.stopping:
            request, self.request = self.request, None
            if request:
                address, port, code = request
                try:
                    self.paired.emit(phone.pair(address, code, port))
                except phone.PhoneError as e:
                    self.paired.emit(str(e))
                continue
            self.found.emit(phone.discover(1.2))
            for _ in range(15):
                if self.stopping or self.request:
                    break
                self.msleep(100)


class PhoneDialog(QDialog):
    """Подключение телефона: QR приложения, код с его экрана и живая картинка."""

    def __init__(self, parent, camera):
        super().__init__(parent)
        self.setWindowTitle(tr("Телефон"))
        self.setFixedWidth(600)
        self.camera = camera
        self.phone = phone.load()   # с кем связаны
        self.live = False           # идёт картинка
        self.ports = {}             # адрес: порт найденных телефонов

        self.steps = QWidget()
        steps = QHBoxLayout(self.steps)
        steps.setContentsMargins(0, 0, 0, 0)
        steps.setSpacing(18)
        qr = QLabel()
        qr.setPixmap(QPixmap(str(skin.ASSETS / "phone-qr.png")))
        qr.setToolTip(PHONE_APP)
        steps.addWidget(qr, alignment=Qt.AlignTop)
        form = QVBoxLayout()
        form.setSpacing(8)
        form.addWidget(label(tr("1. Наведите камеру телефона на этот код и поставьте Clapcast Camera. Нужен Android."),
                             wrap=True))
        form.addWidget(label(tr("2. Откройте приложение. Телефон и компьютер должны быть в одной сети Wi-Fi."),
                             wrap=True))
        self.where = QComboBox()
        self.where.setEditable(True)
        self.where.setInsertPolicy(QComboBox.NoInsert)
        self.where.lineEdit().setPlaceholderText(tr("Ищу телефон… Можно вписать его адрес"))
        self.where.editTextChanged.connect(self._ready)
        form.addWidget(self.where)
        form.addWidget(label(tr("3. Введите код с экрана телефона."), wrap=True))
        self.code = QLineEdit()
        self.code.setPlaceholderText("000 000")
        self.code.setMaxLength(7)
        self.code.textChanged.connect(self._ready)
        self.code.returnPressed.connect(self._pair)
        self.link = button(tr("Связать"), self._pair, "yellow")
        row = QHBoxLayout()
        row.addWidget(self.code, 1)
        row.addWidget(self.link)
        form.addLayout(row)
        steps.addLayout(form, 1)

        self.video = label("", "video")
        self.video.setAlignment(Qt.AlignCenter)
        self.video.setFixedSize(480, 270)
        self.status = label("", wrap=True)
        self.status.setMinimumHeight(40)
        self.retry = button(tr("Проверить ещё раз"), self._try)
        self.other = button(tr("Другой телефон"), self._other)
        self.use = button(tr("Использовать телефон"), self.accept, "primary")
        body = QVBoxLayout()
        body.setContentsMargins(20, 16, 20, 18)
        body.setSpacing(12)
        body.addWidget(self.steps)
        body.addWidget(self.video, alignment=Qt.AlignHCenter)
        body.addWidget(self.status)
        self.iphone = label(tr("Для iPhone поставьте Camo или Iriun на телефон и на компьютер, "
                               "а потом выберите его в списке камер."), "muted", wrap=True)
        body.addWidget(self.iphone)
        row = QHBoxLayout()
        row.addWidget(self.retry)
        row.addWidget(self.other)
        row.addStretch()
        row.addWidget(button(tr("Отмена"), self.reject))
        row.addWidget(self.use)
        body.addLayout(row)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(DialogBanner(tr("Телефон"), "cut-step", skin.CYAN, 0.48))
        layout.addLayout(body)

        self.finder = PhoneFinder()
        self.finder.found.connect(self._found)
        self.finder.paired.connect(self._paired)
        camera.frame.connect(self._show_frame)
        camera.state.connect(self._state)
        camera.failed.connect(self._failed)
        self.finished.connect(self._cleanup)
        if self.phone:
            self._try()
        else:
            self._other()

    def _show(self, pairing):
        """Либо шаги подключения, либо картинка."""
        for w in (self.steps, self.iphone):
            w.setVisible(pairing)
        self.video.setVisible(not pairing)
        self.other.setVisible(not pairing)
        self.retry.hide()
        self.live = False
        self.use.setEnabled(False)
        self.layout().activate()
        self.adjustSize()

    def _other(self):
        self.phone = None
        self.camera.set_capture(False)
        self.code.clear()
        self.status.setText("")
        self._show(True)
        self._ready()
        if not self.finder.isRunning():
            self.finder.start()

    def _found(self, phones):
        for p in phones:
            known = self.where.findData(p["address"])
            if known < 0:
                self.ports[p["address"]] = p["port"]
                typed = self.where.currentText() if self.where.currentIndex() < 0 else ""
                self.where.addItem(f"{p['name']} ({p['address']})", p["address"])
                if typed:
                    self.where.setCurrentIndex(-1)      # не мешаем вписывать адрес
                    self.where.setEditText(typed)
                else:
                    self.where.setCurrentIndex(self.where.count() - 1 if self.where.count() == 1
                                               else self.where.currentIndex())

    def _address(self):
        text = self.where.currentText().strip()
        for i in range(self.where.count()):
            if text == self.where.itemText(i):
                return self.where.itemData(i)
        return text

    def _digits(self):
        return "".join(c for c in self.code.text() if c in "0123456789")

    def _ready(self, _=None):
        self.link.setEnabled(len(self._digits()) == 6 and bool(self._address()))

    def _pair(self):
        if not self.link.isEnabled():
            return
        address = self._address()
        self.link.setEnabled(False)
        self.status.setText(tr("Связываюсь с телефоном…"))
        self.finder.request = (address, self.ports.get(address, phone.PORT), self._digits())

    def _paired(self, result):
        if isinstance(result, str):
            self.code.clear()
            self.code.setFocus()
            self.status.setText(result)
            return
        self.phone = result
        self.finder.stopping = True
        self._try()

    def _try(self):
        self._show(False)
        self.video.setText(tr("Жду картинку…"))
        self.status.setText(tr("Подключаюсь к «{0}».", self.phone["name"]))
        self.camera.set_probe(self.phone["name"])
        self.camera.set_capture(True)

    def _state(self, state):
        if self.phone is None:
            return
        self.live = state == "active"
        self.use.setEnabled(self.live)
        if self.live:
            self.status.setText(tr("Готово! Поставьте телефон горизонтально, чтобы в кадре были вы и ваши руки."))

    def _show_frame(self, image):
        if self.live:
            self.video.setPixmap(QPixmap.fromImage(image).scaled(
                self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _failed(self, text):
        if self.phone is None:
            return
        self._show(False)
        self.video.setText(tr("Нет картинки"))
        self.status.setText(text)
        self.retry.show()

    def _cleanup(self):
        self.finder.stopping = True
        self.camera.frame.disconnect(self._show_frame)
        self.camera.state.disconnect(self._state)
        self.camera.failed.disconnect(self._failed)
        self.camera.set_capture(False)
        self.camera.set_probe(None)
        self.finder.wait(8000)      # связывание с пропавшим телефоном длится до 5 секунд


class SettingsDialog(QDialog):
    CLAPS = 3       # хлопков для настройки

    def __init__(self, parent, settings, mic):
        super().__init__(parent)
        self.setWindowTitle(tr("Настройки"))
        self.setMinimumWidth(560)
        self.mic = mic
        self.settings = settings
        self.old_peak = settings["clap_peak"]
        self.peaks = None         # громкости хлопков, пока идёт настройка
        self.claps = 0

        self.level = QProgressBar()
        self.level.setRange(0, 100)
        self.level.setTextVisible(False)
        self.level.setFixedHeight(10)
        self.threshold = QSlider(Qt.Horizontal)
        self.threshold.setRange(3, 80)
        self.threshold.setValue(round(settings["clap_peak"] * 100))
        self.threshold.valueChanged.connect(self._apply_threshold)
        self.tune = button(tr("Хлопните 3 раза"), self._calibrate, "yellow")
        self.heard = label(tr("Нажмите кнопку и хлопните как обычно: громкость подберу сам."),
                           "muted", wrap=True)
        self.double = QCheckBox(tr("Включать и выключать камеру двойным хлопком"))
        self.double.setChecked(settings["double_clap"])

        self.language = QComboBox()
        for code, name in lang.LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(self.language.findData(lang.current))
        self.camera = QComboBox()
        self._list_cameras()
        self.phone = button(tr("Подключить телефон"), self._connect_phone, "yellow")
        self.sleep = QSpinBox()
        self.sleep.setRange(5, 600)
        self.sleep.setSuffix(tr(" сек"))
        self.sleep.setValue(settings["sleep_after"])
        self.keys, self.help_keys = QComboBox(), QComboBox()
        for box, name in ((self.keys, "hotkey"), (self.help_keys, "help_hotkey")):
            box.addItems(list(HOTKEYS))
            box.setCurrentText(settings[name])
        self.banners = QComboBox()
        for title, kind in ((tr("Все: большие и маленькие"), "full"), (tr("Тихо: только маленькие"), "quiet"),
                            (tr("Только ошибки"), "errors")):
            self.banners.addItem(title, kind)
        self.banners.setCurrentIndex(self.banners.findData(settings["banners"]))
        self.private = QCheckBox(tr("Не показывать баннеры на демонстрации экрана"))
        self.private.setChecked(settings["hide_from_share"])
        self.calls = QCheckBox(tr("Не мешать во время звонков"))
        self.calls.setToolTip(tr("Пока микрофон занят другой программой, хлопки не включают камеру"))
        self.calls.setChecked(settings["quiet_calls"])
        self.autostart = QCheckBox(tr("Запускать вместе с Windows"))
        self.autostart.setChecked(store.autostart_enabled())

        form = QFormLayout()
        form.setSpacing(10)
        form.addRow("Language / Язык", self.language)
        form.addRow(tr("Громкость сейчас"), self.level)
        form.addRow(tr("Порог хлопка"), self.threshold)
        form.addRow("", self.tune)
        form.addRow("", self.heard)
        form.addRow("", self.double)
        form.addRow(tr("Камера"), self.camera)
        form.addRow("", self.phone)
        form.addRow(tr("Выключать камеру без жестов через"), self.sleep)
        form.addRow(tr("Включить камеру клавишами"), self.keys)
        form.addRow(tr("Открыть шпаргалку клавишами"), self.help_keys)
        form.addRow(tr("Баннеры"), self.banners)
        for box in (self.private, self.calls, self.autostart):
            form.addRow("", box)
        self.error = label("", "error", wrap=True)

        box = QDialogButtonBox()
        box.addButton(button(tr("Отмена"), self.reject), QDialogButtonBox.RejectRole)
        box.addButton(button(tr("Сохранить"), self._save, "primary"), QDialogButtonBox.ActionRole)
        body = QVBoxLayout()
        body.setContentsMargins(20, 18, 20, 18)
        body.addLayout(form)
        body.addWidget(self.error)
        body.addWidget(box)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(DialogBanner(tr("Настройки"), "cut-step", skin.CYAN, 0.48))
        layout.addLayout(body)

        mic.level.connect(self._level)
        mic.hit.connect(self._hit)
        self.finished.connect(self._cleanup)

    def _list_cameras(self):
        self.names = names = phone.with_phone(system.cameras())
        self.camera.clear()
        self.camera.addItems(names or [tr("Основная"), tr("Вторая"), tr("Третья")])
        self.camera.setCurrentIndex(
            system.pick_camera(self.settings["camera"], self.settings["camera_name"], names)[0])

    def _connect_phone(self):
        """Телефон выбирается сразу: кнопку «Сохранить» в настройках можно не нажимать."""
        window = self.parent()
        dialog = PhoneDialog(self, window.camera)
        if dialog.exec() != QDialog.Accepted:
            return
        self.settings["camera_name"] = dialog.phone["name"]
        self._list_cameras()
        self.settings["camera"] = self.camera.currentIndex()
        window._save_settings()

    def _apply_threshold(self, value):
        self.mic.detector.min_peak = value / 100

    def _level(self, value):
        self.level.setValue(round(value * 100))

    def _calibrate(self):
        self.peaks = []
        self.mic.detector.min_peak = 0.05       # на время настройки слышим и тихие
        self.heard.setText(tr("Хлопайте с паузой около секунды: 0 из {0}", self.CLAPS))

    def _hit(self, peak):
        if self.peaks is None:
            self.claps += 1
            self.heard.setText(tr("Услышал хлопков: {0}", self.claps))
            return
        self.peaks.append(peak)
        if len(self.peaks) < self.CLAPS:
            self.heard.setText(tr("Хлопайте с паузой около секунды: {0} из {1}", len(self.peaks), self.CLAPS))
            return
        # с запасом: самый тихий из хлопков должен проходить уверенно
        limit = round(min(max(min(self.peaks) * 0.6, 0.05), 0.6) * 100)
        self.peaks = None
        self.threshold.setValue(limit)
        self._apply_threshold(limit)
        self.heard.setText(tr("Готово! Хлопните ещё раз, чтобы проверить."))

    def _save(self):
        if self.keys.currentText() == self.help_keys.currentText():
            self.error.setText(tr("Для камеры и шпаргалки нужны разные клавиши."))
            return
        self.accept()

    def _cleanup(self, result):
        self.mic.level.disconnect(self._level)
        self.mic.hit.disconnect(self._hit)
        self.mic.detector.min_peak = (self.threshold.value() / 100 if result == QDialog.Accepted
                                      else self.old_peak)

    def values(self):
        index = self.camera.currentIndex()
        return {"language": self.language.currentData(),
                "clap_peak": self.threshold.value() / 100,
                "double_clap": self.double.isChecked(),
                "camera": index,
                "camera_name": self.names[index] if self.names else "",
                "sleep_after": self.sleep.value(),
                "hotkey": self.keys.currentText(),
                "help_hotkey": self.help_keys.currentText(),
                "banners": self.banners.currentData(),
                "hide_from_share": self.private.isChecked(),
                "quiet_calls": self.calls.isChecked()}


class CheatSheet(QDialog):
    """Все включённые жесты на одном экране и тренировка без выполнения команд."""

    def __init__(self, parent, commands):
        super().__init__(parent)
        self.setWindowTitle(tr("Шпаргалка"))
        self.setMinimumWidth(680)
        self.plates = {}
        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 8)
        for command in commands:
            plate = CommandPlate(command, actions.describe(command["action"]), title_of(command))
            plate.right_pad = 24
            self.plates[command["id"]] = plate
            body.addWidget(plate)
        if not commands:
            body.addWidget(label(tr("Включённых жестов пока нет.")))
        body.addStretch()
        content = QWidget(objectName="paper")
        content.setLayout(body)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        self.note = label(tr("В тренировке жесты узнаются, но команды не выполняются."), "muted", wrap=True)
        self.train = button(tr("Потренироваться"), lambda: None, "primary")
        row = QHBoxLayout()
        row.setContentsMargins(20, 6, 20, 16)
        row.addWidget(self.note, 1)
        row.addWidget(self.train)
        row.addWidget(button(tr("Закрыть"), self.reject))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(DialogBanner(tr("Шпаргалка"), "cut-done", skin.PINK, 0.47))
        layout.addWidget(scroll, 1)
        layout.addLayout(row)
        free = self.screen().availableGeometry().height() - 60
        self.resize(700, min(free, 92 + 70 + 40 + 92 * max(len(commands), 1)))


class MainWindow(QWidget):
    def __init__(self, camera=None, mic=None):
        super().__init__()
        self.setMinimumSize(1110, 620)
        self.resize(1200, 740)
        self.settings = store.load_settings()
        lang.choose(self.settings["language"])
        self.setWindowTitle(tr(APP_NAME))
        self.commands = store.load_commands()
        self.paused = False
        self.editing = False
        self.quitting = False
        self.camera_state = "sleep"
        self.problem = ""         # текст последней ошибки, пока её не сменит новое событие
        self.done = ""            # только что выполненная команда
        self.note = ""            # ответ на действие пользователя
        self.mic_error = ""
        self.next_pose = None     # (id команды, сколько поз пройдено)
        self.hint = ""            # почему руку не видно
        self.locked = False       # экран заблокирован
        self.call = None          # программа, в которой идёт звонок
        self.by_clap = False      # камеру включил хлопок, и команд ещё не было
        self.removed = None       # (место, удалённая команда)
        self.sheet = None         # открытая шпаргалка
        self.training = False
        self.editor = None        # открытый редактор жеста
        self.saw_hand = False     # с последнего хлопка камера видела руку
        self.ticks = 0
        self.plates = {}
        self.backdrop = Backdrop()
        self.cut_in = CutIn()
        self.chip = Chip()
        self.guard = Guard()
        self.guard.avoid = self._previews
        self.guard_checked = 0.0    # когда её обновляли; в будущем: пока не показывать
        self.hero, self.tone, self.hero_t = "iris-listen", "night", 1.0
        self.entrance = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=240)
        self.entrance.setEasingCurve(QEasingCurve.OutCubic)
        self.entrance.valueChanged.connect(self._move_hero)
        self.done_timer = QTimer(self, singleShot=True, interval=2200)
        self.done_timer.timeout.connect(self._done_over)
        palm = store._read(store.APP_DIR / "default_commands.json")[0]["steps"][0]
        self.icons = {kind: app_icon(palm, kind) for kind in ("wait", "active", "pause", "fail")}
        self.icon = self.icons["wait"]
        self.undo_timer = QTimer(self, singleShot=True, interval=30000)
        self.undo_timer.timeout.connect(self._forget_removed)
        self.watch = QTimer(self, interval=2000)
        self.watch.timeout.connect(self._watch_system)
        self.setWindowIcon(self.icon)

        self.camera = camera or Camera(self.settings, self.commands)
        self.mic = mic or Microphone()
        self._build()
        self._build_tray()

        self.camera.frame.connect(self._show_frame)
        self.camera.state.connect(self._set_state)
        self.camera.fired.connect(self._fired)
        self.camera.failed.connect(self._show_error)
        self.camera.notice.connect(self._warn)
        self.camera.tracking.connect(self._tracking)
        self.mic.clap.connect(self._clapped)
        self.mic.hit.connect(lambda peak: self.camera.note_clap())
        self.mic.sound.connect(lambda text: logging.getLogger("journal").info("sound %s", text))
        self.mic.level.connect(
            lambda value: self.tv.set_level(value, self.mic.detector.min_peak))
        self.hotkey = Hotkey(self.settings["hotkey"])
        self.hotkey.pressed.connect(self._toggle_camera)
        self.help_hotkey = Hotkey(self.settings["help_hotkey"])
        self.help_hotkey.pressed.connect(self._toggle_sheet)
        for hotkey in (self.hotkey, self.help_hotkey):
            hotkey.busy.connect(lambda text: self._warn(
                tr("Клавиши {0} заняты другой программой. Выберите другие в настройках.", text)))
        self._apply_settings()
        self._translate()
        self._set_state("sleep")

    def start(self):
        self.camera.start()
        self.hotkey.start()
        self.help_hotkey.start()
        self._mic_result(self.mic.start())
        self.watch.start()
        if store.notices:
            self._warn(store.notices[-1])

    def _apply_settings(self):
        self.mic.detector.min_peak = self.settings["clap_peak"]
        self.mic.detector.double = self.settings["double_clap"]
        self.cut_in.private = self.chip.private = self.guard.private = self.settings["hide_from_share"]

    def _build(self):
        self.headline = Headline()
        self.tv = Television()
        self.wake_button = button("", self._toggle_camera, "yellow", 17)
        self.pause_button = button("", self._toggle_pause, None, 17)
        bar = QHBoxLayout()
        bar.setSpacing(0)
        self.add_button = button("", self._add, "primary", 20)
        self.sheet_button = button("", self._toggle_sheet, None, 17)
        self.settings_button = button("", self._open_settings, None, 17)
        for b in (self.add_button, self.wake_button, self.pause_button, self.sheet_button,
                  self.settings_button):
            bar.addWidget(b, alignment=Qt.AlignBottom)
        bar.addStretch()

        # кнопки, которые нужны только иногда
        self.undo_button = button("", self._undo, "yellow")
        self.retry_button = button("", self._retry_mic, "yellow")
        self.false_button = button("", self._false_wake)
        extras = QHBoxLayout()
        for b in (self.undo_button, self.retry_button, self.false_button):
            b.hide()
            extras.addWidget(b)
        extras.addStretch()

        self.cards = QVBoxLayout()
        self.cards.setAlignment(Qt.AlignTop)
        self.cards.setContentsMargins(0, 0, 6, 0)
        self.cards.setSpacing(6)
        holder = QWidget(objectName="clear")
        holder.setLayout(self.cards)
        scroll = QScrollArea(widgetResizable=True)
        scroll.viewport().setObjectName("clear")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(holder)

        left = QVBoxLayout()
        left.setSpacing(12)
        left.addWidget(self.headline)
        left.addLayout(bar)
        left.addLayout(extras)
        left.addWidget(scroll, 1)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 14, 22, 20)
        layout.setSpacing(16)
        layout.addLayout(left, 1)
        layout.addWidget(self.tv, alignment=Qt.AlignBottom)

    # --- сцена ---
    def paintEvent(self, event):
        p = QPainter(self)
        self.backdrop.draw(p, self.size(), self.tone, self.devicePixelRatioF())
        ratio = self.devicePixelRatioF()
        height = int(self.height() * 1.02)
        sheet = skin.art_scaled(self.hero, 0, int(height * ratio))
        if sheet.isNull():
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        width = sheet.width() / ratio
        # герой стоит за телевизором, лицо остаётся открытым
        x = self.width() - 194 - width / 2 + (1 - self.hero_t) * 60
        p.setOpacity(self.hero_t)
        p.drawPixmap(QRectF(x, self.height() * 0.03, width, height), sheet, QRectF(sheet.rect()))

    def _move_hero(self, value):
        self.hero_t = value
        self.update()

    def _set_scene(self, hero, tone):
        if (hero, tone) == (self.hero, self.tone):
            return
        changed = hero != self.hero
        self.hero, self.tone = hero, tone
        self.entrance.stop()
        self.hero_t = 1.0
        if changed and self.isVisible() and skin.motion_enabled():
            self.hero_t = 0.0
            self.entrance.start()
        self.update()

    def _view(self):
        """(заголовок, подсказка, герой, фон, цвет, значок в трее)"""
        state, key = self.camera_state, self.settings["hotkey"]
        if self.paused:
            return (tr("Пауза"), tr("Камера и микрофон выключены. Разбудить: {0} или кнопка.", key), "reina-hush", "grey", skin.CYAN, "pause")
        if self.problem:
            return tr("Сбой!"), self.problem, "akira-tangle", "red", skin.CYAN, "fail"
        if self.done:
            return tr("Есть!"), self.done, "iris-win", "yellow", skin.PINK, "active"
        if self.note:
            return tr("Понятно!"), self.note, "iris-win", "yellow", skin.PINK, "wait"
        if state == "starting":
            return (tr("Слышу!") if self.by_clap else tr("Включаю"), tr("Включаю камеру."),
                    "iris-clap", "yellow", skin.PINK, "active")
        if state == "active":
            if self.hint:
                return tr("Не вижу!"), self.hint, "reina-show", "pink", skin.YELLOW, "active"
            if self.next_pose:
                command = self._command(self.next_pose[0])
                step, count = self.next_pose[1] + 1, len(command["steps"])
                return (tr("Дальше!"), tr("{0}: поза {1} из {2}", title_of(command), step, count),
                        "reina-next", "pink", skin.YELLOW, "active")
            return (tr("Покажи жест"), tr("Тренировка: команды не выполняются.") if self.training
                    else tr("Хлопните два раза, и камера выключится. Без жестов она выключится сама.")
                    if self.settings["double_clap"] else tr("Камера выключится сама, когда жестов нет."),
                    "reina-show", "pink", skin.YELLOW, "active")
        if self.mic_error:
            return (tr("Не слышу!"), tr("{0}. Камеру можно включить кнопкой или {1}.", self.mic_error, key),
                    "akira-tangle", "red", skin.CYAN, "fail")
        if self.call:
            return (tr("Не мешаю"), tr("{0} использует микрофон: хлопки не слушаю. Камера включается "
                                   "через {1}.", self.call, key), "reina-hush", "grey", skin.CYAN, "pause")
        clap = tr("Хлопните два раза подряд") if self.settings["double_clap"] else tr("Хлопните в ладоши")
        return (tr("Жду хлопок"), tr("{0} или нажмите {1}: камера включится.", clap, key),
                "iris-listen", "night", skin.PINK, "wait")

    def _render_state(self):
        title, hint, hero, tone, accent, icon = self._view()
        self.headline.set_text(title, hint, accent)
        self._set_scene(hero, tone)
        self.tv.set_mode("off" if self.paused else self.camera_state)
        self.tray.setIcon(self.icons[icon])
        self.tray.setToolTip(f"{tr(APP_NAME)}: {title.lower()}")
        self.false_button.setVisible(self.by_clap and self.camera_state != "starting")
        self.retry_button.setVisible(bool(self.mic_error) and not self.paused)

    # --- баннеры ---
    def _may_show(self, error=False):
        """Баннер нужен, когда пользователь смотрит в другое окно."""
        if self.isActiveWindow():
            return False
        return error or not (self.settings["banners"] == "errors" or system.full_screen())

    def _say(self, kind, text, ms=1500):
        if not self._may_show(kind == "fail"):
            return
        if kind == "fail" or self.settings["banners"] == "full":
            self.chip.vanish()
            self.cut_in.play(kind, text, ms=ms)
        else:
            self.chip.tell({"wake": tr("Слышу!"), "done": tr("Есть! ")}[kind] + (text if kind == "done" else ""),
                           ms=ms)

    def _show_chip(self, status):
        """Плашка живёт ровно столько, сколько программа ждёт продолжения жеста."""
        options, passed, fill = [], None, 0.0
        title = tr("Дальше?")
        lead = self._command(status["command"])
        if status["unclear"]:
            title = tr("Кто управляет? Поднимите ладонь")
        elif status["shown"]:
            for command_id, step in status["candidates"][:3]:
                command = self._command(command_id)
                if command:
                    options.append((command["steps"][step], title_of(command)))
                    passed = passed or command["steps"][step - 1]
        elif (lead and len(lead["steps"]) == 1 and (needs_hold(lead) or not is_palms(lead["steps"][0]))
              and (0.2 if needs_hold(lead) else 0.4) <= status["progress"] < 1):
            title, fill = tr("Держи!"), status["progress"]
            options = [(lead["steps"][0], title_of(lead))]
        elif status["hint"]:
            title = status["hint"]
        wanted = options or status["unclear"] or status["hint"]
        busy = self.cut_in.isVisible() and self.cut_in.kind == "fail"
        if not wanted or busy or not self._may_show():
            if not self.chip.timer.isActive():      # «Покажи жест» уйдёт само
                self.chip.fade()
            return
        self.cut_in.vanish()
        self.chip.tell(title, options, passed, fill)
        if status["wrong"]:
            self.chip.shake()

    def _show_guard(self, left=None):
        """Рэйна в углу: смотрит камера или программа спит."""
        if self.editing or self.settings["banners"] == "errors" or system.full_screen():
            self.guard.hide()
        elif self.paused:
            self.guard.sleep(tr("Пауза"), tr("Хлопки не слышу"), pause=True)
        elif self.camera_state == "starting":
            self.guard.wake(tr("Просыпаюсь"))
        elif self.camera_state == "active":
            self.guard.watch(tr("Смотрю"), 1.0 if left is None else left)
        elif self.mic_error or self.call:
            self.guard.sleep(tr("Сплю"), tr("Разбудить: {0}", self.settings["hotkey"]))
        else:
            self.guard.sleep(tr("Сплю"), tr("Хлопните два раза, и я проснусь") if self.settings["double_clap"]
                           else tr("Хлопните, и я проснусь"))

    def _previews(self):
        """Где на экране сейчас видна картинка с камеры в окнах программы."""
        areas = []
        for w in [self.tv, *(v for v in self.findChildren(QLabel) if v.objectName() == "video")]:
            window = w.window()
            if not w.isVisible() or window.isMinimized():
                continue
            middle = w.mapTo(window, w.rect().center()) * window.devicePixelRatioF()
            if system.on_top(int(window.winId()), middle.x(), middle.y()):
                areas.append(QRect(w.mapToGlobal(QPoint(0, 0)), w.size()))
        return areas

    def _command(self, command_id):
        return next((c for c in self.commands if c["id"] == command_id), None)

    def _tracking(self, status):
        if self.editing or self.paused:
            return
        self.saw_hand = self.saw_hand or status["pose"] is not None
        now = time.monotonic()
        if self.camera_state == "active" and now - self.guard_checked > 0.3:
            self.guard_checked = now
            self._show_guard(status.get("left"))
        plates = list(self.plates.items()) + (list(self.sheet.plates.items()) if self.sheet else [])
        for command_id, plate in plates:
            mine = command_id == status["command"]
            plate.set_tracking(status["progress"] if mine else 0.0, status["step"] if mine else 0)
        self._show_chip(status)
        command = self._command(status["command"])
        passed = status["step"]
        following = ((command["id"], passed) if command and status["shown"]
                     and 0 < passed < len(command["steps"]) else None)
        hint = tr("Поднимите ладонь: кто управляет?") if status["unclear"] else status["hint"]
        if (following, hint) != (self.next_pose, self.hint):
            self.next_pose, self.hint = following, hint
            self._render_state()

    def _done_over(self):
        self.done = self.note = ""
        self._render_state()

    def _watch_frames(self):
        """Кадры для показа готовим, только если окно видно."""
        self.camera.want_frames = self.isVisible() and not self.isMinimized()

    def showEvent(self, event):
        super().showEvent(event)
        self._watch_frames()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._watch_frames()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            self._watch_frames()

    def _build_tray(self):
        self.tray = QSystemTrayIcon(self.icon, self)
        menu = QMenu(self)
        self.tray_actions = {}
        for name, slot in (
                ("open", self.show_window), ("camera", self._toggle_camera),
                ("sheet", self._toggle_sheet), ("pause", self._toggle_pause),
                ("false", self._false_wake), ("quit", self.quit)):
            self.tray_actions[name] = action = QAction(menu)
            action.triggered.connect(lambda _=False, slot=slot: slot())
            menu.addAction(action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: reason == QSystemTrayIcon.Trigger and self.show_window())
        self.tray.show()

    # --- список команд ---
    def _translate(self):
        """Подписи, которые не перерисовываются сами."""
        self.setWindowTitle(tr(APP_NAME))
        tray = self.tray_actions
        for item, text in (
                (self.add_button, "// " + tr("Новый жест")), (self.sheet_button, tr("Шпаргалка")),
                (self.settings_button, tr("Настройки")),
                (self.retry_button, tr("Повторить: микрофон")),
                (self.false_button, tr("Сработало случайно")),
                (tray["open"], tr("Открыть")), (tray["sheet"], tr("Шпаргалка")),
                (tray["false"], tr("Сработало случайно")), (tray["quit"], tr("Выход"))):
            item.setText(text)
        for b in (self.add_button, self.sheet_button, self.settings_button, self.retry_button,
                  self.false_button):
            b.updateGeometry()
        if self.mic_error:
            self.mic_error = tr("Микрофон не работает")
        if self.removed:
            self._name_undo()
        self.problem = self.done = self.note = self.hint = ""
        self._refresh()
        self._name_switches()

    def _refresh(self):
        clear(self.cards)
        self.plates = {}
        for command in self.commands:
            self.plates[command["id"]] = plate = self._plate(command)
            self.cards.addWidget(plate)
        if not self.commands:
            empty = label(tr("Жестов пока нет. Нажмите «Новый жест», загрузите фото или снимите "
                             "руку камерой и выберите действие."), wrap=True)
            empty.setStyleSheet(f"color: {skin.WHITE}; font-size: 17px; font-weight: 600;"
                                f"background: {skin.INK}; padding: 16px;")
            self.cards.addWidget(empty)

    def _plate(self, command):
        plate = CommandPlate(command, actions.describe(command["action"]), title_of(command))
        row = QHBoxLayout(plate)
        row.setContentsMargins(0, 0, 32, 8)
        row.setSpacing(6)
        row.addStretch()
        toggle = Switch(tr("Команда «{0}» включена", title_of(command)))
        toggle.setChecked(command["enabled"])
        toggle.toggled.connect(lambda on: (self._enable(command, on), plate.update()))
        check = IconButton("help", tr("Не срабатывает? Проверить и переснять"))
        check.clicked.connect(lambda: self._edit(command, check=True))
        edit = IconButton("edit", tr("Изменить команду"))
        edit.clicked.connect(lambda: self._edit(command))
        remove = IconButton("delete", tr("Удалить команду"))
        remove.clicked.connect(lambda: self._delete(command))
        for w in (toggle, check, edit, remove):
            row.addWidget(w)
        return plate

    def _commit(self):
        """Сохраняет команды и сразу применяет их."""
        try:
            store.save_commands(self.commands)
        except OSError as e:
            self._show_error(tr("Не удалось сохранить команды: {0}", e))
        self.camera.set_commands(self.commands)

    def _enable(self, command, on):
        command["enabled"] = on
        self._commit()
        similar = on and conflict(command, [c for c in self.commands if c is not command])
        if similar:
            self._warn(tr("«{0}» и «{1}» легко перепутать: {2}.", title_of(command), title_of(similar[0]), similar[1]))

    def _run_editor(self, command=None, check=False):
        self._close_sheet()
        self.chip.vanish()
        self.guard.hide()
        others = [c for c in self.commands if c is not command]
        self.editing = self.camera.suspended = True
        dialog = self.editor = CommandDialog(self, self.camera, others, command, check)
        try:
            if dialog.exec() != QDialog.Accepted:
                return None
            if dialog.replaces:
                self.commands = [c for c in self.commands if c is not dialog.replaces]
            return dialog.command
        finally:
            self.editor = None
            self.editing = self.camera.suspended = False

    def _all_off(self):
        """Камера и микрофон выключены, даже если в редакторе идёт съёмка."""
        self._close_sheet()
        if self.editor and self.editor.shooting:
            self.editor._toggle_camera()
        self.camera.sleep_now()
        self.mic.stop()

    def _add(self):
        command = self._run_editor()
        if command:
            self.commands.append(command)
            self._commit()
            self._refresh()

    def _edit(self, command, check=False):
        changed = self._run_editor(command, check)
        if changed:
            self.commands[self.commands.index(command)] = changed
            self._commit()
            self._refresh()

    def _delete(self, command):
        """Без вопроса: удалённое можно вернуть кнопкой."""
        self.removed = (self.commands.index(command), command)
        self.commands.remove(command)
        self._name_undo()
        self.undo_button.show()
        self.undo_timer.start()
        self._commit()
        self._refresh()

    def _name_undo(self):
        name = title_of(self.removed[1])
        self.undo_button.setText(tr("Вернуть «{0}»", name if len(name) <= 24 else name[:23] + "…"))
        self.undo_button.updateGeometry()

    def _undo(self):
        place, command = self.removed
        self.commands.insert(place, command)
        self._forget_removed()
        self._commit()
        self._refresh()

    def _forget_removed(self):
        self.removed = None
        self.undo_timer.stop()
        self.undo_button.hide()

    # --- состояние ---
    def _set_state(self, state):
        changed, self.camera_state = state != self.camera_state, state
        if changed and not self.locked:
            self._show_guard()
        if state == "starting":
            self.problem = self.done = self.note = ""
            if not self.editing:
                self._say("wake", tr("Включаю камеру"), ms=8000)     # до готовности камеры
        elif self.cut_in.kind == "wake":
            self.cut_in.hide()
        if state == "active" and not self.editing and self._may_show():
            self.chip.tell(tr("Покажи жест"), ms=1200)
        if state == "starting":
            self.saw_hand = False
        if state == "sleep":
            if self.by_clap and not self.editing and not self.done and self._may_show():
                self.chip.tell(tr("Не узнал жест") if self.saw_hand else tr("Не увидел руку"), ms=2500)
            else:
                self.chip.fade()
        if state != "active":
            self.next_pose, self.hint = None, ""
            for plate in self.plates.values():
                plate.set_tracking(0.0, 0)
        self._name_switches()
        self._render_state()

    def _name_switches(self):
        """Подписи кнопок камеры и паузы."""
        self.wake_button.setText(tr("Включить камеру") if self.camera_state == "sleep" else tr("Выключить камеру"))
        self.wake_button.setEnabled(not self.paused)
        self.pause_button.setText(tr("Продолжить") if self.paused else tr("Пауза|кнопка"))
        self.tray_actions["camera"].setText(self.wake_button.text())
        self.tray_actions["camera"].setEnabled(not self.paused)
        self.tray_actions["pause"].setText(self.pause_button.text())
        self.wake_button.updateGeometry()
        self.pause_button.updateGeometry()

    def _clapped(self):
        """Двойной хлопок включает и выключает камеру. Одиночный только включает: его легко спутать
        со стуком, поэтому при включённой камере он лишь напоминает, что она уже смотрит."""
        if self.camera_state == "active" and not (self.paused or self.editing or self.locked):
            if self.settings["double_clap"]:
                if not self.training:
                    self.by_clap = False
                    self.camera.sleep_now()
                return
            if self._may_show() and not self.chip.isVisible():
                self.chip.tell(tr("Уже смотрю! Покажи жест"), ms=1500)
            return
        if (self.paused or self.editing or self.locked or self.call
                or self.camera_state != "sleep"):
            return
        self.by_clap = True
        self.camera.wake()

    def _toggle_camera(self):
        if self.paused and not self.locked:     # клавиши будят и с паузы
            self._toggle_pause()
        if self.paused or self.editing or self.locked:
            return
        self.by_clap = False
        if self.camera_state == "sleep":
            self.camera.wake()
        else:
            self.camera.sleep_now()

    def _toggle_pause(self):
        """Пауза полностью отпускает и камеру, и микрофон."""
        self.paused = not self.paused
        self.by_clap = False
        if self.paused:
            self._all_off()
            self.chip.vanish()
        else:
            self._mic_result(self.mic.start())
        self._show_guard()
        self._set_state(self.camera_state)

    def _false_wake(self):
        """Камера включилась от постороннего звука: делаем хлопок строже."""
        self.by_clap = False
        self.camera.sleep_now()
        peak = min(self.settings["clap_peak"] * 1.25, 0.8)
        self.settings["clap_peak"] = self.mic.detector.min_peak = peak
        self._save_settings()
        self.note = (tr("Теперь хлопок нужен громче.") if peak < 0.45 else
                     tr("Хлопок уже нужен громкий. Если мешает шум, включите двойной хлопок в настройках."))
        self.done_timer.start(5000)
        self._render_state()

    # --- система ---
    def _mic_result(self, error):
        error = error or ""
        if error and not self.mic_error:
            self._say("fail", tr("Микрофон не работает. Камера включается кнопкой или {0}", self.settings['hotkey']), ms=3000)
        self.mic_error = tr("Микрофон не работает") if error else ""
        if error:
            logging.warning(error)
        self._render_state()

    def _retry_mic(self):
        self._mic_result(self.mic.restart())

    def _watch_system(self):
        self.ticks += 1
        locked = system.session_locked()
        if locked != self.locked:
            self.locked = locked
            if locked:          # на экране блокировки ни камера, ни микрофон не нужны
                self._all_off()
            elif not self.paused:
                self._mic_result(self.mic.restart())
        if self.locked or self.paused:
            return
        if not self.mic.alive() and self.ticks % 3 == 0:     # наушники отключили, ноутбук спал
            error = self.mic.restart()
            if bool(error) != bool(self.mic_error):
                self._mic_result(error)
        call = system.device_user("microphone") if self.settings["quiet_calls"] else None
        if call != self.call:
            self.call = call
            self._render_state()

    # --- шпаргалка и тренировка ---
    def _toggle_sheet(self):
        if self.sheet:
            self._close_sheet()
            return
        if self.editing or self.locked:
            return
        # без родителя: главное окно может быть скрыто в трее
        self.sheet = CheatSheet(None, [c for c in self.commands if c["enabled"]])
        self.sheet.setWindowIcon(self.icon)
        self.sheet.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.sheet.finished.connect(lambda: self._close_sheet())
        self.sheet.train.clicked.connect(self._toggle_training)
        self.sheet.show()
        self.sheet.raise_()
        self.sheet.activateWindow()

    def _close_sheet(self):
        sheet, self.sheet = self.sheet, None
        if self.training:
            self._set_training(False)
        if sheet:
            sheet.hide()
            sheet.deleteLater()

    def _toggle_training(self):
        if self.paused:
            self._toggle_pause()
        self._set_training(not self.training)

    def _set_training(self, on):
        self.training = self.camera.training = on
        self.by_clap = False
        if on:
            self.camera.wake()
        else:
            self.camera.sleep_now()
        if self.sheet:
            self.sheet.train.setText(tr("Закончить") if on else tr("Потренироваться"))
            self.sheet.train.updateGeometry()
            self.sheet.note.setText(tr("Показывайте жесты: команды не выполняются.") if on else
                                    tr("В тренировке жесты узнаются, но команды не выполняются."))
        self._render_state()

    def _show_frame(self, image):
        if self.camera_state == "active" and not self.editing:
            self.tv.set_frame(image)

    def _warn(self, text):
        """Показывает в окне, что не так, без баннера."""
        self.problem = text
        self.done = self.note = ""
        self._render_state()

    def _show_error(self, text):
        self._warn(text)
        self._say("fail", text, ms=3500)

    def _fired(self, command_id):
        command = self._command(command_id)
        if command is None or self.paused or self.editing or self.locked:
            return
        if self.training:
            self.sheet.note.setText(tr("Узнал: {0}", title_of(command)))
            return
        self.problem = ""
        self.next_pose = None
        self.by_clap = False
        value, builtin = command["action"]["value"], command["action"]["type"] == "builtin"
        screenshot = builtin and value in ("screenshot_area", "screenshot_file")
        self.chip.vanish()
        if screenshot:
            self.cut_in.vanish()
            if not self.guard.private:        # иначе она и так не попадёт на снимок
                self.guard.vanish()
                self.guard_checked = time.monotonic() + 5
        closed = None
        try:
            if command["action"] == {"type": "builtin", "value": "sleep"}:
                self.camera.sleep_now()
            elif command["action"] == {"type": "builtin", "value": "pause"}:
                self._toggle_pause()
            else:
                closed = actions.perform(command["action"])
                if command["action"] == {"type": "builtin", "value": "lock"}:
                    self.camera.sleep_now()     # на экране блокировки жесты не нужны
        except (OSError, ValueError) as e:
            logging.exception("command failed")
            self._warn(tr("«{0}» не сработала: {1}", title_of(command), e))
            self._say("fail", str(e), ms=3000)
            return
        self.done = tr("Закрыто: {0}", closed) if closed else title_of(command)
        self.done_timer.start(2200)
        self._render_state()
        if not screenshot and not (builtin and value == "lock"):
            # окно под командой успевает смениться: баннер появится уже на его мониторе
            text = self.done
            QTimer.singleShot(150, self, lambda: self._say("done", text, ms=900))

    def _open_settings(self):
        self._close_sheet()
        self.editing = True
        dialog = SettingsDialog(self, self.settings, self.mic)
        try:
            if dialog.exec() != QDialog.Accepted:
                return
        finally:
            self.editing = False
        # словарь общий с потоком камеры, поэтому обновляем его на месте
        self.settings.update(dialog.values())
        self._apply_settings()
        if self.settings["language"] != lang.current:
            lang.choose(self.settings["language"])
            self._translate()
        for hotkey, name in ((self.hotkey, "hotkey"), (self.help_hotkey, "help_hotkey")):
            if hotkey.text != self.settings[name]:
                hotkey.shutdown()       # сначала освобождаем оба: их могли поменять местами
        self.problem = ""
        for hotkey, name in ((self.hotkey, "hotkey"), (self.help_hotkey, "help_hotkey")):
            if hotkey.text != self.settings[name]:
                hotkey.change(self.settings[name])
        self._render_state()
        self._save_settings()
        try:
            if dialog.autostart.isChecked() != store.autostart_enabled():
                store.set_autostart(dialog.autostart.isChecked())
        except OSError as e:
            self._show_error(tr("Не удалось сохранить настройки: {0}", e))

    def _save_settings(self):
        try:
            store.save_settings(self.settings)
        except OSError as e:
            self._show_error(tr("Не удалось сохранить настройки: {0}", e))

    # --- окно ---
    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if self.quitting or not self.tray.isVisible():
            event.accept()
            if not self.quitting:
                self.quit()
            return
        event.ignore()
        self.hide()
        if not self.settings.get("tray_hint_shown"):
            self.settings["tray_hint_shown"] = True
            store.save_settings(self.settings)
            self.tray.showMessage(tr(APP_NAME), tr("Программа работает в трее и ждёт хлопок. Выйти "
                                                   "можно через её значок."), self.icon)

    def quit(self):
        self.quitting = True
        self.watch.stop()
        self._close_sheet()
        self.mic.stop()
        self.hotkey.shutdown()
        self.help_hotkey.shutdown()
        self.camera.shutdown()
        self.tray.hide()
        self.cut_in.close()
        self.chip.close()
        self.guard.cross.close()
        self.guard.close()
        QApplication.quit()


def already_running():
    """Если программа уже запущена, просит её показать окно."""
    socket = QLocalSocket()
    socket.connectToServer(SERVER)
    return socket.waitForConnected(300)


def main():
    store.DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=store.DATA_DIR / "app.log", level=logging.WARNING,
                        encoding="utf-8", format="%(asctime)s %(levelname)s %(message)s")
    journal = logging.getLogger("journal")
    handler = logging.handlers.RotatingFileHandler(
        store.DATA_DIR / "journal.log", maxBytes=300_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    journal.addHandler(handler)
    journal.setLevel(logging.INFO)
    journal.propagate = False
    sys.excepthook = lambda *e: logging.critical("crash", exc_info=e)

    app = QApplication(sys.argv)
    apply_style(app)
    app.setQuitOnLastWindowClosed(False)
    if "--check" in sys.argv:
        import selfcheck
        return selfcheck.run(sys.argv[-1])
    if already_running():
        return 0
    window = MainWindow()
    server = QLocalServer()
    server.newConnection.connect(lambda: (server.nextPendingConnection(), window.show_window()))
    server.listen(SERVER)
    if store.autostart_enabled():
        store.set_autostart(True)  # папку программы могли перенести
    if "--hidden" not in sys.argv:
        window.show()
    window.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
