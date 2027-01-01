"""Поиск хлопка в звуке: резкий, громкий, шумовой, короткий и одиночный.

Решение принимаем через 0,2 с после удара, когда виден весь звук целиком: голос тянется,
музыка и печать повторяются, щелчок обрывается сразу, стук глухой, писк звенит на одной ноте.

Когда играет музыка или видео, тишины перед ударом нет. Тогда сравниваем только средние частоты,
где хлопок громче всего, а баса нет, и требуем, чтобы он заметно выделялся над прошлой секундой.

Хлопок из динамиков (звонок, видео) звучит как настоящий. Его выдаёт громкость динамиков:
она подскочила как раз перед ударом.
"""
from collections import deque

import numpy as np

BLOCK_SEC = 0.01
WINDOW = 20             # блоков от удара до решения
WINDOW_DOUBLE = 14      # для двойного хлопка: второй удар не должен попасть в разбор первого
HISTORY = 100           # секунда звука до удара
REFRACTORY = 30         # пауза после решения (эхо)
LOUD = 0.012            # такой фон считаем музыкой или видео
ABOVE = 2.0             # во столько раз хлопок громче самого громкого места фона
DOUBLE = (16, 70)       # блоков между хлопками двойного хлопка
QUIET = 70              # блоков тишины до первого хлопка: стук по клавишам идёт подряд
AFTER = 25              # и после второго: третьего удара быть не должно
DRY, MIDDLE = 0.1, 0.15  # хлопок: доля звука через 10 мс после удара и доля средних частот
DRY_PAIR, MIDDLE_PAIR = 0.05, 0.08      # одному из двух хлопков хватает и этого: он бывает сухим
OUT_BEFORE, OUT_AFTER = 30, 4    # блоков до удара и после: Bluetooth-колонка отстаёт на 0,2-0,3 с
OUT_LOUD = 0.03         # тише этого динамики микрофон не разбудят
OUT_JUMP = 1.3          # во столько раз громче прошлой секунды: ровная музыка не мешает хлопать
ALIKE = 3.0             # их громкость отличается не больше, чем во столько раз


class ClapDetector:
    def __init__(self, min_peak, min_ratio, double=False):
        self.min_peak = min_peak
        self.min_ratio = min_ratio
        self.double = double
        self.floor = 0.005      # уровень фонового шума
        self.history = deque([0.0] * HISTORY, HISTORY)
        self.middle = deque([0.0] * HISTORY, HISTORY)   # то же, только средние частоты
        self.output = deque([0.0] * (HISTORY + OUT_BEFORE + WINDOW + 1), HISTORY + OUT_BEFORE + WINDOW + 1)
        self.filter, self.tail = None, None
        self.noisy = False      # этот удар проверяем поверх музыки
        self.blocks = []        # звук с момента удара
        self.levels = []
        self.skip = 0
        self.now = 0
        self.before = -10 ** 6  # когда был прошлый хлопок
        self.hit = False        # в этом блоке подтверждён один хлопок
        self.last_peak = 0.0    # его громкость
        self.knock = -10 ** 6   # когда был прошлый удар, любой
        self.lonely = False     # перед первым хлопком было тихо
        self.wake_at = None     # двойной хлопок услышан, ждём тишины
        self.sure = self.first_sure = False     # хлопок прошёл строгую проверку
        self.first_peak = 0.0   # громкость первого из двух хлопков
        self.report = ""        # разбор последнего громкого звука, только в том блоке, где он закончен

    def process(self, block, output=0.0):
        """block: ~10 мс моно float32. output: громкость динамиков сейчас, 0..1.
        True, если пора включать камеру."""
        self.output.append(output)
        rms = float(np.sqrt(np.mean(block ** 2)))
        peak = float(np.max(np.abs(block)))
        # в тихой комнате фильтр не нужен: не тратим процессор зря
        middle = self._middle(block) if rms > LOUD / 2 else rms
        self.now += 1
        self.hit, self.report = False, ""
        wake = False
        if self.wake_at is not None and self.now >= self.wake_at:
            self.wake_at, wake = None, True
        if self.blocks:
            self.blocks.append(np.array(block))
            self.levels.append(middle if self.noisy else rms)
            if len(self.blocks) > (WINDOW_DOUBLE if self.double else WINDOW):
                self.sure = self._is_clap(DRY, MIDDLE)
                self.hit = self.sure or (self.double and self._is_clap(DRY_PAIR, MIDDLE_PAIR))
                self.report = self._describe()
                if self.hit and self._from_speakers():
                    self.hit = self.sure = False
                    self.report = "speakers " + self.report
                self.blocks, self.levels = [], []
                self.skip = 0 if self.double else REFRACTORY
        elif self.skip:
            self.skip -= 1
        elif peak >= self.min_peak and rms >= self.min_ratio * self.floor and self._alone(rms):
            self.blocks, self.levels, self.noisy = [np.array(block)], [rms], False
        elif peak >= self.min_peak and self._above_music(middle):
            self.blocks, self.levels, self.noisy = [np.array(block)], [middle], True
        else:
            self.floor = max(0.001, 0.98 * self.floor + 0.02 * rms)
        self.history.append(rms)
        self.middle.append(middle)
        if not self.double:
            return self.hit
        if self.report:
            self._pair()
        elif len(self.blocks) == 1:     # новый удар
            self.wake_at = None
        return wake

    def _pair(self):
        """Разобран очередной удар: второй ли это хлопок из двух."""
        rest, self.knock = self.now - self.knock, self.now
        if not self.hit:
            self.before = -10 ** 6      # между хлопками был другой звук
            return
        gap, self.before = self.now - self.before, self.now
        first, self.first_peak = self.first_peak, self.last_peak
        sure, self.first_sure = self.sure or self.first_sure, self.sure
        if sure and DOUBLE[0] <= gap <= DOUBLE[1] and 1 / ALIKE < self.last_peak / max(first, 1e-6) < ALIKE:
            self.before = -10 ** 6
            if self.lonely:
                self.wake_at = self.now + AFTER
        self.lonely = rest > QUIET

    def _from_speakers(self):
        """Динамики сами только что выдали резкий звук громче всего, что играло до него."""
        out = list(self.output)
        hit = len(out) - len(self.blocks)
        recent, past = out[hit - OUT_BEFORE:hit + OUT_AFTER], out[:hit - OUT_BEFORE]
        return max(recent) > max(OUT_LOUD, OUT_JUMP * max(past[-HISTORY:]))

    def _alone(self, rms):
        """Перед хлопком тихо. Последний блок не смотрим: удар мог начаться в его конце."""
        past = list(self.history)[:-1]
        return max(past[-5:]) < 0.25 * rms and sum(v > 0.3 * rms for v in past) <= 10

    def _middle(self, block):
        """Громкость в полосе 1-5 кГц."""
        if self.filter is None:
            rate = len(block) / BLOCK_SEC
            t = np.arange(-64, 65) / rate
            taps = 10000 * np.sinc(10000 * t) - 2000 * np.sinc(2000 * t)
            self.filter = (taps * np.hamming(len(t)) / rate).astype(np.float32)
            self.tail = np.zeros(len(t) - 1, np.float32)
        sound = np.concatenate([self.tail, block])
        self.tail = sound[-len(self.tail):]
        return float(np.sqrt(np.mean(np.convolve(sound, self.filter, "valid") ** 2)))

    def _above_music(self, middle):
        past = list(self.middle)[:-1]
        steady = np.mean(np.array(self.history) > LOUD) > 0.9    # звучит уже целую секунду
        return bool(steady and middle > ABOVE * max(past))

    def _describe(self):
        """Цифры для журнала: по ним видно, на что похож звук. Сам звук не сохраняется."""
        env = np.array(self.levels) / max(self.levels[:3])
        sound = np.concatenate(self.blocks[:4])
        power = np.abs(np.fft.rfft(sound * np.hanning(len(sound)))) ** 2
        hz = np.fft.rfftfreq(len(sound), BLOCK_SEC / len(self.blocks[0]))
        share = [power[(hz >= a) & (hz < b)].sum() / (power.sum() + 1e-12)
                 for a, b in ((0, 400), (400, 1500), (1500, 5000), (5000, 1e9))]
        return "%s peak %.2f env %s bands %s" % (
            "clap" if self.sure else "dry" if self.hit else "no", max(np.abs(b).max() for b in self.blocks[:4]),
            " ".join("%.2f" % v for v in env[[1, 2, 4, 7, 11]]), " ".join("%.2f" % v for v in share))

    def _is_clap(self, dry, middle):
        env = np.array(self.levels)
        if self.noisy:                          # вычитаем то, что звучало до удара
            env = np.maximum(env - np.median(list(self.middle)[:-len(self.blocks)]), 0)
        k = int(np.argmax(env[:3]))
        top = env[k]
        if env[k + 1] < dry * top:              # сухой щелчок: клавиша, мышь
            return False
        if env[k + 5:k + 8].mean() > 0.45 * top or env[k + 11:].max() > 0.25 * top:
            return False                        # звук тянется: голос, музыка, шипение
        sound = np.concatenate(self.blocks[max(k - 1, 0):k + 3])
        power = np.abs(np.fft.rfft(sound * np.hanning(len(sound)))) ** 2
        hz = np.fft.rfftfreq(len(sound), BLOCK_SEC / len(self.blocks[0]))
        total = power.sum() + 1e-12
        band = power[(hz > 700) & (hz < 5000)] + 1e-12
        flat = np.exp(np.log(band).mean()) / band.mean()
        self.last_peak = float(max(np.abs(b).max() for b in self.blocks[:4]))
        if self.noisy:
            return bool(band.sum() > middle * total and flat > 0.12)
        return bool(power[hz < 400].sum() < 0.3 * total      # не глухой стук
                    and band.sum() > middle * total          # не писк и не шелест
                    and flat > 0.12)                         # шум, а не нота
