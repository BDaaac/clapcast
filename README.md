<p align="right"><b>English</b> · <a href="README.ru.md">Русский</a></p>

<a name="top"><img src="docs/images/en/hero.webp" width="100%" alt="Animation. Iris waits for a clap. CLAP! Heard you, the camera is on. A palm turns into a fist and all windows minimize. Done!"></a>

**Clap. Show a sign. Windows obeys.**

Clapcast sits in your tray with the camera off and listens for one thing: a clap. Then it wakes the webcam, reads your hand, runs the command you picked for that sign, and goes back to sleep.

No cloud, no account, no gloves required.

<a name="t-try"><img src="docs/images/en/title-try.webp" width="100%" alt="Try it right here"></a>

You don't have to install anything yet. This page can hear you too. Sort of.

<details>
<summary><a name="clap"><img src="docs/images/en/clap.webp" width="94%" alt="Clap here to wake the camera"></a></summary>
<br>
<p align="center"><a name="awake"><img src="docs/images/en/awake.webp" width="88%" alt="Heard you! Camera is on"></a></p>

**Your move. Pick a sign:**

<details name="sign">
<summary><a name="s1"><img src="docs/images/en/sign-minimize.webp" width="94%" alt="Palm, then fist: minimize all windows"></a></summary>
<a name="r1"><img src="docs/images/en/cast-minimize.webp" width="100%" alt="The palm closes into a fist and every window drops into the taskbar"></a>
<br>The boss-is-coming classic. This one is set up out of the box.
</details>
<details name="sign">
<summary><a name="s2"><img src="docs/images/en/sign-shot.webp" width="94%" alt="Peace sign: screenshot an area"></a></summary>
<a name="r2"><img src="docs/images/en/cast-shot.webp" width="100%" alt="A selection frame opens and a screenshot is taken"></a>
<br>In the real app Windows opens its snipping tool and you choose the area.
</details>
<details name="sign">
<summary><a name="s3"><img src="docs/images/en/sign-lock.webp" width="94%" alt="Palms together: lock the computer"></a></summary>
<a name="r3"><img src="docs/images/en/cast-lock.webp" width="100%" alt="The screen locks"></a>
<br>Open both palms, bring them together, walk away.
</details>
<details name="sign">
<summary><a name="s4"><img src="docs/images/en/sign-miss.webp" width="94%" alt="One finger: close all tabs, but no browser is open"></a></summary>
<a name="r4"><img src="docs/images/en/cast-miss.webp" width="100%" alt="Akira panics: Missed! Open a browser window first"></a>
<br>In another app the same shortcut could close the whole window. So Akira panics, and nothing gets closed.
</details>

After a command the camera waits 10 seconds for another sign, then turns itself off.
</details>

<a name="t-crew"><img src="docs/images/en/title-crew.webp" width="100%" alt="Meet the cast"></a>

<p align="center">
<a name="iris"><img src="docs/images/en/crew-iris.webp" width="32%" alt="Iris hears the clap"></a>
<a name="reina"><img src="docs/images/en/crew-reina.webp" width="32%" alt="Reina reads your hands"></a>
<a name="akira"><img src="docs/images/en/crew-akira.webp" width="32%" alt="Akira panics for you"></a>
</p>

- **Iris is the microphone.** She tells a clap from speech, typing and music by its sound: sharp, short, noisy and alone. Code: [`clap.py`](clap.py)
- **Reina is the camera.** She compares 21 points of your hand with the signs you saved, and keeps track of you when other people are in the frame. Code: [`poses.py`](poses.py), [`owner.py`](owner.py), [`body.py`](body.py)
- **Akira is the error handler.** Camera busy? No window to close? He says exactly what went wrong. He is not calm about it. Code: [`engine.py`](engine.py), [`actions.py`](actions.py)

<a name="t-spells"><img src="docs/images/en/title-spells.webp" width="100%" alt="What you can cast"></a>

Film a pose with the camera or load a photo, chain several poses if you like, and bind them to any of these:

| | |
|---|---|
| **Windows** | minimize all, close, maximize, snap to a side, switch window or desktop |
| **Browser** | close, reopen, open, switch or refresh a tab, close all tabs |
| **Media** | play or pause, next and previous track, volume, mute |
| **System** | screenshot, lock, voice typing, Explorer, next and previous slide |
| **Clapcast itself** | sleep until the next clap, or pause and mute the microphone too |
| **Your own** | open a site, file or program, press a shortcut, type a text |

`Ctrl+Alt+G` wakes the camera without a clap, for libraries and sleeping roommates. `Ctrl+Alt+H` shows all your signs.

<a name="t-app"><img src="docs/images/en/title-app.webp" width="100%" alt="The real thing"></a>

Real screens from the app. Its interface is in Russian for now.

| | |
|---|---|
| ![Waiting for a clap: microphone on, camera off](docs/images/wait.jpg) | ![Show a sign: camera on](docs/images/active.jpg) |
| ![Command done](docs/images/done.jpg) | ![Paused: microphone and camera both off](docs/images/pause.jpg) |
| ![Sign editor](docs/images/editor.jpg) | ![Settings](docs/images/settings.jpg) |

<a name="t-run"><img src="docs/images/en/title-run.webp" width="100%" alt="Install"></a>

You need Windows, a webcam, a microphone and [Python 3.12](https://www.python.org/downloads/).

```powershell
git clone https://github.com/BDaaac/clapcast.git
```

```powershell
cd clapcast
```

```powershell
.\run.bat
```

The first launch installs the libraries by itself. Then clap.

<details>
<summary><b>Build a standalone .exe</b></summary>
<br>

Launch `run.bat` once first, then:

```powershell
.\build.bat
```

The program appears in `%USERPROFILE%\Gestures-build\Gestures`. It takes about 320 MB and doesn't need Python. The file isn't signed, so Windows may show a SmartScreen warning.
</details>

<details>
<summary><b>Run the tests</b></summary>
<br>

```powershell
& "$env:USERPROFILE\.venvs\gesture-control\Scripts\python.exe" -m pip install pytest
```

```powershell
& "$env:USERPROFILE\.venvs\gesture-control\Scripts\python.exe" -m pytest -q
```
</details>

<a name="t-honest"><img src="docs/images/en/title-honest.webp" width="100%" alt="The fine print"></a>

**What happens to the video?** It stays on your computer and is never saved or sent. For each sign the app keeps the coordinates of hand points, not a photo. Your signs, settings and log live in `%USERPROFILE%\.gesture-control`.

**Is it heavy?** While waiting for a clap it used about 140 MB of memory and 0.1% CPU on my laptop. With the camera on, about 450 MB.

**What does Akira still worry about?**
- Similar signs can be confused, and reliability in daily use is still being tested.
- Clapping over loud music was tested only on simulated sound: 33 claps out of 40 were heard.
- It has run on one Windows 11 laptop so far. If you try it on yours, [tell me how it went](https://github.com/BDaaac/clapcast/issues).

<sub>Hand, face and body tracking: <a href="https://github.com/google-ai-edge/mediapipe">MediaPipe</a>. Screen font: <a href="https://fonts.google.com/specimen/Handjet">Handjet</a>, SIL Open Font License. The characters were drawn with an AI image model. The page graphics are rendered by the app's own drawing code: <a href="docs/make_art.py">make_art.py</a>.</sub>
