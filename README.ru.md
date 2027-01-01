<p align="right"><a href="README.md"><img src="docs/images/ru/lang-en.webp" width="150" alt="English"></a><a name="lang"><img src="docs/images/ru/lang-ru.webp" width="150" alt="Русский"></a></p>

<a name="top"><img src="docs/images/ru/hero.webp" width="100%" alt="Анимация. Ирис ждёт хлопок. ХЛОП! Слышу, включаю камеру. Ладонь сжимается в кулак, и все окна сворачиваются. Есть!"></a>

**Хлопни. Покажи жест. Windows послушается.**

Clapcast сидит в трее с выключенной камерой и ждёт одного: хлопка. Потом будит веб-камеру, читает жест, выполняет команду, которую ты для него выбрал, и снова засыпает.

Без облака, без регистрации, перчатки не обязательны.

**[⬇ Скачать для Windows](https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-windows.zip)** · версия 1.1.1, бесплатно, без установки

**[Сайт](https://bdaaac.github.io/clapcast/)** · живое демо: можно нажимать, а можно и хлопнуть

<a name="t-try"><img src="docs/images/ru/title-try.webp" width="100%" alt="Попробуй прямо здесь"></a>

Устанавливать пока ничего не надо. Эта страница тоже тебя слышит. Ну, почти.

<div><sub><sup><sub><sup><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp>
<details>
<summary><a name="clap"><img src="docs/images/ru/clap.webp" width="94%" alt="Хлопни здесь, и камера проснётся"></a></summary>
<a name="awake"><img src="docs/images/ru/awake.webp" width="88%" alt="Слышу! Включаю камеру"></a>
<a name="n-pick"><img src="docs/images/ru/note-pick.webp" width="94%" alt="Твой ход. Выбирай жест:"></a>
<details name="sign">
<summary><a name="s1"><img src="docs/images/ru/sign-minimize.webp" width="94%" alt="Ладонь, потом кулак: свернуть все окна"></a></summary>
<a name="r1"><img src="docs/images/ru/cast-minimize.webp" width="100%" alt="Ладонь сжимается в кулак, и все окна уходят в панель задач"></a>
<a name="n-minimize"><img src="docs/images/ru/note-minimize.webp" width="94%" alt="Классика на случай «начальник идёт». Этот жест настроен сразу."></a>
</details>
<details name="sign">
<summary><a name="s2"><img src="docs/images/ru/sign-shot.webp" width="94%" alt="Знак V: скриншот области"></a></summary>
<a name="r2"><img src="docs/images/ru/cast-shot.webp" width="100%" alt="Появляется рамка выделения, и делается скриншот"></a>
<a name="n-shot"><img src="docs/images/ru/note-shot.webp" width="94%" alt="В самой программе откроются «Ножницы» Windows, и область ты выберешь сам."></a>
</details>
<details name="sign">
<summary><a name="s3"><img src="docs/images/ru/sign-lock.webp" width="94%" alt="Ладони вместе: заблокировать компьютер"></a></summary>
<a name="r3"><img src="docs/images/ru/cast-lock.webp" width="100%" alt="Экран блокируется"></a>
<a name="n-lock"><img src="docs/images/ru/note-lock.webp" width="94%" alt="Раскрыл ладони, сложил, ушёл за чаем."></a>
</details>
<details name="sign">
<summary><a name="s4"><img src="docs/images/ru/sign-miss.webp" width="94%" alt="Один палец: закрыть все вкладки, но браузер не открыт"></a></summary>
<a name="r4"><img src="docs/images/ru/cast-miss.webp" width="100%" alt="Акира паникует: Мимо! Сначала откройте окно браузера"></a>
<a name="n-miss"><img src="docs/images/ru/note-miss.webp" width="94%" alt="В другой программе это закрыло бы всё окно. Акира паникует, но ничего не трогает."></a>
</details>
<a name="n-after"><img src="docs/images/ru/note-after.webp" width="94%" alt="После команды камера ещё 10 секунд ждёт следующий жест, потом выключается сама."></a>
</details>
</samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></sup></sub></sup></sub></div>

<a name="t-crew"><img src="docs/images/ru/title-crew.webp" width="100%" alt="Действующие лица"></a>

<p align="center">
<a name="iris"><img src="docs/images/ru/crew-iris.webp" width="32%" alt="Ирис слышит хлопок"></a>
<a name="reina"><img src="docs/images/ru/crew-reina.webp" width="32%" alt="Рейна читает жесты"></a>
<a name="akira"><img src="docs/images/ru/crew-akira.webp" width="32%" alt="Акира паникует за тебя"></a>
</p>

- **Ирис отвечает за микрофон.** Она отличает хлопок от речи, печати и музыки по звуку: он резкий, короткий, шумный и одиночный. Код: [`clap.py`](clap.py)
- **Рейна отвечает за камеру.** Она сравнивает 21 точку руки с твоими жестами и не теряет тебя, когда в кадре есть кто-то ещё. Код: [`poses.py`](poses.py), [`owner.py`](owner.py), [`body.py`](body.py)
- **Акира отвечает за ошибки.** Камера занята? Закрывать нечего? Он точно скажет, что случилось. Спокойствия не обещает. Код: [`engine.py`](engine.py), [`actions.py`](actions.py)

<a name="t-spells"><img src="docs/images/ru/title-spells.webp" width="100%" alt="Что можно наколдовать"></a>

Сними позу на камеру или загрузи фото, при желании собери цепочку из нескольких поз и назначь любую команду:

| | |
|---|---|
| **Окна** | свернуть все, закрыть, развернуть, прижать к краю, переключить окно или рабочий стол |
| **Браузер** | закрыть, вернуть, открыть, переключить или обновить вкладку, закрыть все вкладки |
| **Музыка и видео** | пауза, следующий и предыдущий трек, громкость, звук |
| **Система** | скриншот, блокировка (жест держать секунду), голосовой ввод, Проводник, листание слайдов |
| **Сам Clapcast** | уснуть до следующего хлопка или встать на паузу вместе с микрофоном |
| **Своё** | открыть сайт, файл или программу, нажать сочетание клавиш, напечатать текст |

`Ctrl+Alt+G` будит камеру без хлопка: для библиотек и спящих соседей. `Ctrl+Alt+H` показывает все твои жесты.

<a name="t-app"><img src="docs/images/ru/title-app.webp" width="100%" alt="Как выглядит на деле"></a>

Интерфейс есть на русском и английском: при первом запуске берётся язык Windows, сменить можно в настройках.

| | |
|---|---|
| ![Ждёт хлопок: микрофон включён, камера выключена](docs/images/wait.jpg) | ![Ждёт жест: камера включена](docs/images/active.jpg) |
| ![Команда выполнена](docs/images/done.jpg) | ![Пауза: микрофон и камера выключены](docs/images/pause.jpg) |
| ![Редактор жеста](docs/images/editor.jpg) | ![Настройки](docs/images/settings.jpg) |

<a name="t-run"><img src="docs/images/ru/title-run.webp" width="100%" alt="Установка"></a>

**[Скачать Clapcast для Windows](https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-windows.zip)**. Нужны веб-камера и микрофон, ставить ничего не надо.

1. Распакуй архив.
2. Открой папку `clapcast` и запусти `Clapcast.exe`.
3. Хлопай.

После распаковки программа занимает около 320 МБ. Подписи у файла нет, поэтому Windows может показать синее окно SmartScreen. Если доверяешь, нажми **Подробнее**, потом **Выполнить в любом случае**. Если нет, запускай из исходников.

### Телефон на Android вместо камеры

Нет веб-камеры или она плохая? Открой настройки Clapcast, выбери **Подключить телефон** и наведи телефон на код или [скачай Clapcast Camera](https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-camera.apk) прямо на телефон. Оба устройства должны быть в одной сети Wi-Fi. Связать их нужно один раз шестизначным кодом, а картинка идёт с телефона сразу на компьютер в зашифрованном виде. Нужен Android 8 или новее, проверено на одном телефоне Samsung.

### Запустить из исходников

Нужен [Python 3.12](https://www.python.org/downloads/). При первом запуске библиотеки поставятся сами.

```powershell
git clone https://github.com/BDaaac/clapcast.git
```

```powershell
cd clapcast
```

```powershell
.\run.bat
```

### Собрать отдельный .exe

Сначала один раз запусти `run.bat`, потом:

```powershell
.\build.bat
```

Программа появится в `%USERPROFILE%\Gestures-build\Gestures`.

### Запустить тесты

```powershell
& "$env:USERPROFILE\.venvs\gesture-control\Scripts\python.exe" -m pip install pytest
```

```powershell
& "$env:USERPROFILE\.venvs\gesture-control\Scripts\python.exe" -m pytest -q
```

<a name="t-honest"><img src="docs/images/ru/title-honest.webp" width="100%" alt="Честно о минусах"></a>

**Что с видео?** Оно остаётся на компьютере, никуда не отправляется и не сохраняется. Если камерой служит телефон, картинка идёт только по твоему Wi-Fi. От жеста программа хранит координаты точек руки, а не фото. Жесты, настройки и журнал лежат в `%USERPROFILE%\.gesture-control`.

**Как понять, что программа не спит?** В углу экрана сидит Рэйна. Пока она машет рукой, камера включена, а полоска показывает, сколько осталось. Задремала? Хлопните. Крестик прячет её до следующего хлопка.

**Может ли её разбудить видео или звонок?** В момент хлопка Clapcast смотрит, насколько громко играют динамики, и пропускает хлопки из них. Он узнаёт только громкость, сам звук не читает. Пока микрофон занят другой программой, хлопки тоже не работают, это меняется в настройках.

**Много ест?** На моём ноутбуке в ожидании хлопка уходило около 140 МБ памяти и 0,3 % процессора. С включённой камерой около 450 МБ.

**О чём Акира ещё переживает?**
- Похожие жесты можно перепутать, а надёжность в ежедневной работе ещё проверяется.
- Защита от хлопков из динамиков проверена на смоделированных хлопках, в настоящем звонке ещё нет.
- Хлопок поверх громкой музыки проверен только на смоделированном звуке: услышаны 33 из 40.
- Пока программа работала только на одном ноутбуке с Windows 11. Если попробуешь на своём, [расскажи, как прошло](https://github.com/BDaaac/clapcast/issues).

<sub>Открытый код, лицензия <a href="LICENSE">MIT</a>. Распознавание рук, лица и тела: <a href="https://github.com/google-ai-edge/mediapipe">MediaPipe</a>. Шрифт экрана: <a href="https://fonts.google.com/specimen/Handjet">Handjet</a>, SIL Open Font License. Герои нарисованы нейросетью. Графику этой страницы рисует код самой программы: <a href="docs/make_art.py">make_art.py</a>.</sub>
