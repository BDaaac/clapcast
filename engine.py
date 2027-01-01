"""Фоновая работа: микрофон ждёт хлопок, камера ищет жесты."""
import ctypes
import ctypes.wintypes
import gc
import logging
import threading
import time

import light
import phone
import cv2
import numpy as np
import sounddevice as sd
from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QImage

from clap import BLOCK_SEC, ClapDetector
from body import BodyWatcher
from owner import Owner, find_faces, make_faces
from poses import BONES, IDLE, Matcher, build_step, detect_all, make_hands, quality
from system import Speakers, cameras, device_user, fast_cameras, is_phone, pick_camera, spare_camera
from lang import tr

CLAP_RATIO = 6.0
RECORD_SEC = 1.2
FACE_EVERY = 5          # лицо ищем не в каждом кадре: оно двигается медленно
HINT_SEC = 3.0          # столько ждём, прежде чем подсказать, что руку не видно
AFTER_COMMAND_SEC = 10  # столько камера ждёт следующий жест после команды
LIMIT_SEC = 120         # дольше без единой команды камера не работает
JOURNAL_SEC = 0.2       # как часто записываем расстояние между ладонями
IDLE_AFTER_SEC = 1.0    # столько без рук, и кадры проверяем реже
IDLE_SEC = 0.08         # как часто: первую руку заметим позже на пару кадров
DARK = 45               # средняя яркость кадра 0..255
COVERED = 6             # темнее: закрыта крышка или шторка
BLANK = 20              # чёрная заставка вместо картинки с телефона: яркость большей части кадра
PHONE_SEC = 8.0         # столько ждём картинку с телефона, потом берём другую камеру
PROBE_SEC = 20.0        # а при подключении дольше


HOTKEYS = {     # сочетание: (модификаторы, клавиша)
    "Ctrl+Alt+G": (3, ord("G")), "Ctrl+Alt+H": (3, ord("H")), "Ctrl+Alt+J": (3, ord("J")),
    "Ctrl+Alt+K": (3, ord("K")), "Ctrl+Shift+F9": (6, 0x78), "Ctrl+Shift+F10": (6, 0x79)}


class Hotkey(QThread):
    """Сочетание клавиш, которое работает поверх любых окон."""

    pressed = Signal()
    busy = Signal(str)      # сочетание уже занято другой программой

    def __init__(self, text):
        super().__init__()
        self.text = text
        self.thread_id = 0
        self.ready = threading.Event()

    def run(self):
        user32 = ctypes.windll.user32
        self.thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        message = ctypes.wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)   # создаёт очередь сообщений
        self.ready.set()
        mods, key = HOTKEYS[self.text]
        if not user32.RegisterHotKey(None, 1, 0x4000 | mods, key):  # 0x4000: без автоповтора
            self.busy.emit(self.text)
            return
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == 0x0312:  # WM_HOTKEY
                self.pressed.emit()
        user32.UnregisterHotKey(None, 1)

    def shutdown(self):
        if self.isRunning():
            self.ready.wait(1)
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, 0x0012, 0, 0)  # WM_QUIT
            self.wait(1000)

    def change(self, text):
        self.shutdown()
        self.text = text
        self.ready.clear()
        self.start()


class _Grabber(threading.Thread):
    """Читает камеру без остановки, чтобы распознавание всегда брало самый свежий кадр."""

    def __init__(self, cap):
        super().__init__(daemon=True)
        self.cap = cap
        self.ready = threading.Condition()
        self.image = None
        self.running = True
        self.start()

    def run(self):
        while self.running:
            ok, image = self.cap.read()
            if not ok:
                time.sleep(0.03)
                continue
            with self.ready:
                self.image = image
                self.ready.notify()

    def next(self, timeout):
        """Новый кадр или None, если камера молчит."""
        with self.ready:
            self.ready.wait_for(lambda: self.image is not None, timeout)
            image, self.image = self.image, None
            return image

    def close(self):
        self.running = False
        self.join(3)


class Microphone(QObject):
    clap = Signal()             # пора включать камеру
    hit = Signal(float)         # услышан один хлопок, его громкость
    level = Signal(float)
    sound = Signal(str)         # разбор громкого звука цифрами, для журнала
    SILENT_SEC = 3.0            # столько без звука: микрофон отвалился

    def __init__(self):
        super().__init__()
        self.detector = ClapDetector(0.2, CLAP_RATIO)
        self.speakers = Speakers()
        self.stream = None
        self.peak = 0.0
        self.blocks = 0
        self.heard = 0.0        # когда пришёл последний звук

    def start(self):
        """Возвращает текст ошибки или None."""
        self.stop()
        try:
            rate = int(sd.query_devices(None, "input")["default_samplerate"])
            self.stream = sd.InputStream(
                channels=1, samplerate=rate, blocksize=int(rate * BLOCK_SEC),
                dtype="float32", callback=self._callback)
            self.speakers.start()
            self.stream.start()
        except (sd.PortAudioError, ValueError) as e:
            self.stop()
            return tr("Микрофон не работает: {0}", e)
        self.heard = time.monotonic()
        return None

    def restart(self):
        """То же, но заново узнаёт список устройств: наушники могли отключить."""
        self.stop()
        try:
            sd._terminate()
            sd._initialize()
        except sd.PortAudioError as e:
            return tr("Микрофон не работает: {0}", e)
        return self.start()

    def alive(self):
        return self.stream is not None and time.monotonic() - self.heard < self.SILENT_SEC

    def stop(self):
        stream, self.stream = self.stream, None
        if stream:
            try:
                stream.close()
            except sd.PortAudioError:
                pass            # устройства уже нет
        self.speakers.stop()

    def _callback(self, data, frames, time_info, status):
        block = data[:, 0]
        self.heard = time.monotonic()
        wake = self.detector.process(block, self.speakers.level())
        if self.detector.hit:
            self.hit.emit(self.detector.last_peak)
        if self.detector.report:
            self.sound.emit(self.detector.report)
        if wake:
            self.clap.emit()
        self.peak = max(self.peak, float(abs(block).max()))
        self.blocks += 1
        if self.blocks >= 10:
            self.level.emit(self.peak)
            self.peak, self.blocks = 0.0, 0


journal = logging.getLogger("journal")   # ход жестов цифрами, без изображений


class Camera(QThread):
    """Камера включена, только пока awake (после хлопка) или capture (съёмка жеста)."""

    frame = Signal(QImage)
    state = Signal(str)     # sleep | starting | active
    fired = Signal(str)     # id команды
    failed = Signal(str)
    notice = Signal(str)    # камера работает, но есть что сказать
    # каждый кадр: {"pose": поза|None, "unclear": bool, "hint": текст, "left": доля до сна} и всё из Matcher.status
    tracking = Signal(object)
    recorded = Signal(object)   # итог record(): поза или None, если не вышло
    test_passed = Signal()      # в режиме пробы жест выполнен верно

    def __init__(self, settings, commands):
        super().__init__()
        self.settings = settings
        self.matcher = Matcher(commands)
        self.latest = None          # последняя поза, для съёмки жеста
        self.suspended = False      # открыт редактор: жесты не выполняем
        self.training = False       # тренировка: камера не засыпает
        self.want_frames = True
        self._awake = False
        self._capture = False
        self._stop = False
        self._test = None           # Matcher с одной командой
        self._record = None         # снятые позы, пока идёт запись
        self._record_until = 0.0
        self._wake = threading.Event()
        self._asked = 0.0           # когда попросили включить камеру
        self._probe = None          # камера телефона, которую сейчас подключают
        self._switch = False        # камеру сменили на ходу: открываем заново
        self._phone = False         # открыта камера телефона

    def note_clap(self):
        """Прозвучал хлопок: это не сложенные ладони."""
        self.matcher.palms.heard_clap(time.monotonic())

    def set_commands(self, commands):
        self.matcher = Matcher(commands)

    def wake(self):
        if not self._awake:
            self._asked = time.monotonic()
        self._awake = True
        self._wake.set()

    def sleep_now(self):
        self._awake = False

    def set_capture(self, on):
        self.latest = None
        self._record = None
        self._test = None
        if on and not self._needed():
            self._asked = time.monotonic()
        self._capture = on
        if on:
            self._wake.set()

    def set_probe(self, name):
        """Проверка камеры телефона до того, как её выбрали. None: снова камера из настроек."""
        self._probe = name
        self._switch = self._needed()

    def record(self):
        """Снимает позу чуть дольше секунды, чтобы запомнить её варианты."""
        self._record_until = time.monotonic() + RECORD_SEC
        self._record = []

    def set_test(self, command):
        """Проба одной команды: вместо fired приходит test_passed. None выключает."""
        self._test = Matcher([{**command, "enabled": True}]) if command else None

    def shutdown(self):
        self._stop = True
        self._wake.set()
        self.wait(5000)

    def _needed(self):
        return not self._stop and (self._awake or self._capture)

    def run(self):
        while not self._stop:
            self.state.emit("sleep")
            self._wake.wait()
            self._wake.clear()
            if self._needed():
                again = True
                while again:
                    self._switch = False
                    self.state.emit("starting")
                    try:
                        self._session()
                    except Exception as e:  # поток должен пережить любой сбой камеры
                        self.failed.emit(tr("Сбой камеры: {0}", e))
                    again = self._switch and self._needed()
                self._awake = self._capture = False
                self.latest = None
                gc.collect()
                light.release()

    def _session(self):
        """Модели живут, только пока работает камера: в ожидании хлопка память свободна."""
        models = {}

        def load():
            # вторая рука замедляет распознавание, поэтому ищем её, только когда она нужна
            models["one"], models["two"] = make_hands(), make_hands(count=2)
            models["faces"] = make_faces()

        loading = threading.Thread(target=load, daemon=True)
        loading.start()             # пока включается камера
        self._body = BodyWatcher()
        try:
            cap = self._open()
            loading.join()
            if cap is not None and self._watch(cap, models["one"], models["two"], models["faces"]):
                cap = self._open_spare()        # телефон молчит
                if cap is not None:
                    self._watch(cap, models["one"], models["two"], models["faces"])
        finally:
            loading.join()
            self._body.close()
            for model in models.values():
                model.close()

    def _open(self):
        """Открытая камера или None с объяснением в failed."""
        names = phone.with_phone(cameras())
        wanted = self._probe or self.settings.get("camera_name")
        index, lost = pick_camera(self.settings["camera"], wanted, names)
        name = names[index] if index < len(names) else ""
        self._phone = bool(name) and (is_phone(name) or self._is_ours(name))
        cap = self._open_index(index, names)
        if cap is not None:
            if lost:
                self.notice.emit(tr("Камера «{0}» не найдена, включаю другую. Выбрать можно в "
                                    "настройках.", wanted or index + 1))
            return cap
        if self._phone and not self._probe:
            return self._open_spare()
        self.failed.emit(tr("Телефон не отвечает. Откройте на нём Clapcast Camera и проверьте Wi-Fi.")
                         if self._phone else self._why_closed())
        return None

    def _open_spare(self):
        """Камера ноутбука вместо телефона, который не отвечает."""
        names = cameras()
        index = spare_camera(names)
        self._phone = False
        cap = self._open_index(index, names) if index is not None else None
        if cap is None:
            self.failed.emit(tr("Телефон не отвечает. Откройте на нём Clapcast Camera и проверьте Wi-Fi."))
        else:
            self.notice.emit(tr("Телефон не отвечает, включаю камеру «{0}».", names[index]))
        return cap

    @staticmethod
    def _is_ours(name):
        """Телефон с Clapcast Camera."""
        saved = phone.load()
        return saved is not None and saved["name"] == name

    def _open_index(self, index, names):
        if index < len(names) and self._is_ours(names[index]):
            cap = phone.Capture(phone.load())
            return cap if cap.isOpened() else None
        cap = self._open_fast(names[index]) if index < len(names) else None
        slow = cap is None
        if slow:
            cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            if slow:
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            return cap
        cap.release()
        return None

    @staticmethod
    def _open_fast(name):
        """Media Foundation включает камеру за секунду вместо трёх. None, если не вышло."""
        names = fast_cameras()
        if names.count(name) != 1:      # виртуальных камер там нет, одинаковые не различить
            return None
        cap = cv2.VideoCapture(names.index(name), cv2.CAP_MSMF,
                               [cv2.CAP_PROP_FRAME_WIDTH, 1280, cv2.CAP_PROP_FRAME_HEIGHT, 720])
        if cap.isOpened() and cap.read()[0]:
            return cap
        cap.release()
        return None

    @staticmethod
    def _why_closed():
        user = device_user("webcam")
        if user:
            return tr("Камера занята: {0}. Закончите звонок или закройте программу.", user)
        return tr("Камера не открылась. Проверьте, что она подключена и не занята другой программой.")

    def _watch(self, cap, one, two, faces):
        """True, если телефон так и не прислал картинку и нужна другая камера."""
        grabber = None
        patience = (PROBE_SEC if self._probe else PHONE_SEC) if self._phone else 5
        try:
            grabber = _Grabber(cap)
            self.matcher.reset()
            self._body.reset()
            written = 0.0
            owner = Owner()
            last_known = blind_since = last_command = time.monotonic()
            started, frame_no, bright = False, 0, 255.0
            looked, hand_seen = float("-inf"), last_known
            opened = last_known
            while self._needed() and not self._switch:
                image = grabber.next(timeout=5 if started else 0.5 if self._phone else patience)
                now = time.monotonic()
                if self._phone and not started and (
                        image is None or np.median(image[::16, ::16]) < BLANK):
                    if now - opened > patience:
                        if not self._probe:
                            return True
                        self.failed.emit(tr("Телефон не прислал картинку. Проверьте, не занята ли его "
                                            "камера другим приложением."))
                        return False
                    last_known = blind_since = last_command = hand_seen = now
                    continue
                if image is None and self._phone and not self._probe:
                    return True         # телефон унесли или он уснул
                if image is None:
                    self.failed.emit(self._why_closed() if device_user("webcam")
                                     else tr("Камера не отдаёт изображение."))
                    return False
                if not started:
                    started = True
                    journal.info("camera ready %.2f s", now - self._asked)
                    self.state.emit("active")
                held = self._capture or self.suspended or self.training
                if not held and now - hand_seen > IDLE_AFTER_SEC and now - looked < IDLE_SEC:
                    if self.want_frames:
                        self.frame.emit(self._draw(image, [], [], owner))
                    continue
                looked = now
                height, width = image.shape[:2]
                if frame_no % FACE_EVERY == 0:
                    owner.look(find_faces(faces, image), now)
                    bright = float(np.mean(image[::16, ::16]))
                frame_no += 1

                matcher, test = self.matcher, self._test
                active = test or matcher
                pair = active.needs_two_hands and (test or not self._capture)
                area = owner.area(width)
                view = image
                if area:        # чужие руки не должны занимать место хозяина
                    view = image.copy()
                    view[:, :area[0]] = view[:, area[1]:] = 0
                found = detect_all(two if pair else one, view)
                if found or (pair and self._body.sees_hands()):
                    hand_seen = now
                hands = owner.mine(found, width, now)
                pose = self._main_hand(hands, self.latest)
                if owner.changed or self._jumped(pose, self.latest):
                    active.reset()
                    owner.changed = False
                self.latest = pose
                problem = quality(pose, width, height) if pose else None
                clean = pose is not None and not problem and not owner.touches_face(pose)
                if (pose and not problem) or owner.unclear:
                    blind_since = now
                hint = ""
                if now - blind_since > HINT_SEC:
                    hint = (tr("Камера закрыта: откройте крышку") if pose is None and bright < COVERED
                            else tr("Мало света: руку плохо видно") if pose is None and bright < DARK
                            else tr("Рука далеко, подвиньтесь ближе") if problem == "far"
                            else tr("Покажите кисть целиком") if problem == "edge" else "")
                if pair and active.palms.waits_apart(now):
                    hint = tr("Сначала разведите ладони")
                body = None
                if pair and not owner.unclear:
                    body = self._body.look(view, now, bool(found))
                    if body and now - body[0] > 0.5:
                        body = None
                    if now - written > JOURNAL_SEC and (len(hands) > 1 or (body and body[1])):
                        written = now
                        palms = active.palms
                        journal.info("hands %d gap %s body %s armed %d ready %d", len(hands),
                                     round(palms.last[2], 2) if palms.last else "-",
                                     {k: round(v, 2) for k, v in body[1].items()}
                                     if body and body[1] else "-", palms.armed, palms.spread(now))
                limit = self.settings["sleep_after"]
                left = 1.0 if held else min(1 - (now - last_known) / limit,
                                            (LIMIT_SEC - (now - last_command)) / limit)
                info = {"pose": pose, "unclear": owner.unclear, "hint": hint,
                        "left": min(1.0, max(0.0, left))}

                self._collect(pose, now)
                if test:
                    if test.update(pose, now, hands, clean, body):
                        self.test_passed.emit()
                    self.tracking.emit({**info, **test.status})
                elif self.suspended or self._capture:
                    self.tracking.emit({**info, **IDLE})
                else:
                    command = matcher.update(pose, now, hands, clean, body)
                    self.tracking.emit({**info, **matcher.status})
                    if command:
                        journal.info("fired %s", command)
                        self.fired.emit(command)
                        last_command = now
                # любая рука камеру не держит: только знакомая поза
                if held or matcher.known:
                    last_known = now
                if held:
                    last_command = now
                elif last_command == now:
                    last_known = now - max(0, self.settings["sleep_after"] - AFTER_COMMAND_SEC)
                if self.want_frames:
                    self.frame.emit(self._draw(image, found, hands, owner))
                if (now - last_known > self.settings["sleep_after"]
                        or now - last_command > LIMIT_SEC):
                    return False
            return False
        finally:
            if grabber:
                grabber.close()
            cap.release()

    def _collect(self, pose, now):
        poses = self._record
        if poses is None:
            return
        if pose:
            poses.append(pose)
        if now >= self._record_until:
            self._record = None
            self.recorded.emit(build_step(poses))

    @staticmethod
    def _main_hand(hands, before):
        """Рука для обычных жестов: та же, что в прошлом кадре."""
        if len(hands) < 2 or before is None:
            return hands[0] if hands else None
        x, y = before["points"][0]
        return min(hands, key=lambda h: (h["points"][0][0] - x) ** 2 + (h["points"][0][1] - y) ** 2)

    @staticmethod
    def _jumped(pose, before):
        """Рука оказалась в другом месте кадра: это уже другая рука."""
        if pose is None or before is None:
            return False
        a, b = np.array(pose["points"]), np.array(before["points"])
        size = max(np.linalg.norm(b[9] - b[0]), np.linalg.norm(a[9] - a[0]), 1.0)
        return np.linalg.norm(a[0] - b[0]) > 3 * size

    @staticmethod
    def _draw(image, found, mine, owner):
        scale = 640 / image.shape[1]
        view = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        pink, grey = (111, 0, 230), (150, 150, 150)
        if owner.others:            # один в кадре: обводить некого
            for face in owner.others + ([owner.face] if owner.face else []):
                x, y, w = (v * scale for v in face)
                color = pink if face is owner.face else grey
                cv2.rectangle(view, (int(x - w * .6), int(y - w * .75)),
                              (int(x + w * .6), int(y + w * .75)), color, 3, cv2.LINE_AA)
        for pose in found:
            color = (120, 190, 40) if any(pose is h for h in mine) else grey
            pts = [(int(x * scale), int(y * scale)) for x, y in pose["points"]]
            for a, b in BONES:
                cv2.line(view, pts[a], pts[b], color, 3, cv2.LINE_AA)
            for p in pts:
                cv2.circle(view, p, 4, (255, 255, 255), -1, cv2.LINE_AA)
        view = cv2.cvtColor(cv2.flip(view, 1), cv2.COLOR_BGR2RGB)
        h, w = view.shape[:2]
        return QImage(view.data, w, h, 3 * w, QImage.Format_RGB888).copy()
