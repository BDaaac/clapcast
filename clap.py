"""Поиск хлопка в звуке: резкий, громкий, шумовой, короткий и одиночный.

Решение принимаем через 0,2 с после удара, когда виден весь звук целиком: голос тянется,
музыка и печать повторяются, щелчок обрывается сразу, стук глухой, писк звенит на одной ноте.

Когда играет музыка или видео, тишины перед ударом нет. Тогда сравниваем только средние частоты,
где хлопок громче всего, а баса нет, и требуем, чтобы он заметно выделялся над прошлой секундой.
"""
from collections import deque

import numpy as np

BLOCK_SEC = 0.01
WINDOW = 20             # блоков от удара до решения
HISTORY = 100           # секунда звука до удара
REFRACTORY = 30         # пауза после решения (эхо)
LOUD = 0.012            # такой фон считаем музыкой или видео
ABOVE = 2.0             # во столько раз хлопок громче самого громкого места фона
DOUBLE = (18, 80)       # блоков между хлопками двойного хлопка


class ClapDetector:
    def __init__(self, min_peak, min_ratio, double=False):
        self.min_peak = min_peak
        self.min_ratio = min_ratio
        self.double = double
        self.floor = 0.005      # уровень фонового шума
        self.history = deque([0.0] * HISTORY, HISTORY)
        self.middle = deque([0.0] * HISTORY, HISTORY)   # то же, только средние частоты
        self.filter, self.tail = None, None
        self.noisy = False      # этот удар проверяем поверх музыки
        self.blocks = []        # звук с момента удара
        self.levels = []
        self.skip = 0
        self.now = 0
        self.before = -10 ** 6  # когда был прошлый хлопок
        self.hit = False        # в этом блоке подтверждён один хлопок
        self.last_peak = 0.0    # его громкость

    def process(self, block):
        """block: ~10 мс моно float32. True, если пора включать камеру."""
        rms = float(np.sqrt(np.mean(block ** 2)))
        peak = float(np.max(np.abs(block)))
        # в тихой комнате фильтр не нужен: не тратим процессор зря
        middle = self._middle(block) if rms > LOUD / 2 else rms
        self.now += 1
        self.hit = False
        if self.blocks:
            self.blocks.append(np.array(block))
            self.levels.append(middle if self.noisy else rms)
            if len(self.blocks) > WINDOW:
                self.hit = self._is_clap()
                self.blocks, self.levels = [], []
                self.skip = 5 if self.double else REFRACTORY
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
        if not self.hit:
            return False
        gap, self.before = self.now - self.before, self.now
        if not self.double:
            return True
        if DOUBLE[0] <= gap <= DOUBLE[1]:
            self.before = -10 ** 6
            return True
        return False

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

    def _is_clap(self):
        env = np.array(self.levels)
        if self.noisy:                          # вычитаем то, что звучало до удара
            env = np.maximum(env - np.median(list(self.middle)[:-WINDOW]), 0)
        k = int(np.argmax(env[:3]))
        top = env[k]
        if env[k + 1] < 0.1 * top:              # сухой щелчок: клавиша, мышь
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
            return bool(band.sum() > 0.15 * total and flat > 0.12)
        return bool(power[hz < 400].sum() < 0.3 * total      # не глухой стук
                    and band.sum() > 0.15 * total            # не писк и не шелест
                    and flat > 0.12)                         # шум, а не нота
