<p align="right"><a name="lang"><img src="docs/images/en/lang-en.webp" width="150" alt="English"></a><a href="README.ru.md"><img src="docs/images/en/lang-ru.webp" width="150" alt="Русский"></a></p>

<a name="top"><img src="docs/images/en/hero.webp" width="100%" alt="Animation. Iris waits for a clap. CLAP! Heard you, the camera is on. A palm turns into a fist and all windows minimize. Done!"></a>

**Clap. Show a sign. Windows obeys.**

Clapcast sits in your tray with the camera off and listens for one thing: a clap. Then it wakes the webcam, reads your hand, runs the command you picked for that sign, and goes back to sleep.

No cloud, no account, no gloves required.

**[⬇ Download for Windows](https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-windows.zip)** · version 1.1.1, free, no install

**[Website](https://bdaaac.github.io/clapcast/)** · a live demo you can click, or clap at

<a name="t-try"><img src="docs/images/en/title-try.webp" width="100%" alt="Try it right here"></a>

You don't have to install anything yet. This page can hear you too. Sort of.

<div><sub><sup><sub><sup><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp><samp>
<details>
<summary><a name="clap"><img src="docs/images/en/clap.webp" width="94%" alt="Clap here to wake the camera"></a></summary>
<a name="awake"><img src="docs/images/en/awake.webp" width="88%" alt="Heard you! Camera is on"></a>
<a name="n-pick"><img src="docs/images/en/note-pick.webp" width="94%" alt="Your move. Pick a sign:"></a>
<details name="sign">
<summary><a name="s1"><img src="docs/images/en/sign-minimize.webp" width="94%" alt="Palm, then fist: minimize all windows"></a></summary>
<a name="r1"><img src="docs/images/en/cast-minimize.webp" width="100%" alt="The palm closes into a fist and every window drops into the taskbar"></a>
<a name="n-minimize"><img src="docs/images/en/note-minimize.webp" width="94%" alt="The boss-is-coming classic. This one is set up out of the box."></a>
</details>
<details name="sign">
<summary><a name="s2"><img src="docs/images/en/sign-shot.webp" width="94%" alt="Peace sign: screenshot an area"></a></summary>
<a name="r2"><img src="docs/images/en/cast-shot.webp" width="100%" alt="A selection frame opens and a screenshot is taken"></a>
<a name="n-shot"><img src="docs/images/en/note-shot.webp" width="94%" alt="In the real app Windows opens its snipping tool and you choose the area."></a>
</details>
<details name="sign">
<summary><a name="s3"><img src="docs/images/en/sign-lock.webp" width="94%" alt="Palms together: lock the computer"></a></summary>
<a name="r3"><img src="docs/images/en/cast-lock.webp" width="100%" alt="The screen locks"></a>
<a name="n-lock"><img src="docs/images/en/note-lock.webp" width="94%" alt="Open both palms, bring them together, walk away."></a>
</details>
<details name="sign">
<summary><a name="s4"><img src="docs/images/en/sign-miss.webp" width="94%" alt="One finger: close all tabs, but no browser is open"></a></summary>
<a name="r4"><img src="docs/images/en/cast-miss.webp" width="100%" alt="Akira panics: Missed! Open a browser window first"></a>
<a name="n-miss"><img src="docs/images/en/note-miss.webp" width="94%" alt="Elsewhere that could close the whole window. So Akira panics, and nothing gets closed."></a>
</details>
<a name="n-after"><img src="docs/images/en/note-after.webp" width="94%" alt="After a command the camera waits 10 seconds for another sign, then turns itself off."></a>
</details>
</samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></samp></sup></sub></sup></sub></div>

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
| **System** | screenshot, lock (hold the sign for a second), voice typing, Explorer, next and previous slide |
| **Clapcast itself** | sleep until the next clap, or pause and mute the microphone too |
| **Your own** | open a site, file or program, press a shortcut, type a text |

`Ctrl+Alt+G` wakes the camera without a clap, for libraries and sleeping roommates. `Ctrl+Alt+H` shows all your signs.

<a name="t-app"><img src="docs/images/en/title-app.webp" width="100%" alt="The real thing"></a>

Real screens from the app. The interface speaks English and Russian: it starts in the language of your Windows, and you can switch it in Settings.

| | |
|---|---|
| ![Waiting for a clap: microphone on, camera off](docs/images/en/wait.jpg) | ![Show a sign: camera on](docs/images/en/active.jpg) |
| ![Command done](docs/images/en/done.jpg) | ![Paused: microphone and camera both off](docs/images/en/pause.jpg) |
| ![Sign editor](docs/images/en/editor.jpg) | ![Settings](docs/images/en/settings.jpg) |

<a name="t-run"><img src="docs/images/en/title-run.webp" width="100%" alt="Install"></a>

**[Download Clapcast for Windows](https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-windows.zip)**. You need a webcam and a microphone, and nothing to install.

1. Unzip the archive.
2. Open the `clapcast` folder and run `Clapcast.exe`.
3. Clap.

Unpacked it takes about 320 MB. The file isn't signed, so Windows may show a blue SmartScreen window. If you trust it, choose **More info**, then **Run anyway**. If you'd rather not, run it from source.

### Use an Android phone as the camera

No webcam, or a bad one? Open Settings in Clapcast, choose **Connect a phone** and scan the code, or [download Clapcast Camera](https://github.com/BDaaac/clapcast/releases/latest/download/clapcast-camera.apk) on the phone. Both devices must be on the same Wi-Fi. You pair them once with a six-digit code, and the picture goes straight from the phone to your PC, encrypted. It needs Android 8 or newer and has been tested on one Samsung phone.

### Run from source

You need [Python 3.12](https://www.python.org/downloads/). The first launch installs the libraries by itself.

```powershell
git clone https://github.com/BDaaac/clapcast.git
```

```powershell
cd clapcast
```

```powershell
.\run.bat
```

### Build a standalone .exe

Launch `run.bat` once first, then:

```powershell
.\build.bat
```

The program appears in `%USERPROFILE%\Gestures-build\Gestures`.

### Run the tests

```powershell
& "$env:USERPROFILE\.venvs\gesture-control\Scripts\python.exe" -m pip install pytest
```

```powershell
& "$env:USERPROFILE\.venvs\gesture-control\Scripts\python.exe" -m pytest -q
```

<a name="t-honest"><img src="docs/images/en/title-honest.webp" width="100%" alt="The fine print"></a>

**What happens to the video?** It stays on your computer and is never saved or sent. With a phone as the camera, it only travels over your own Wi-Fi. For each sign the app keeps the coordinates of hand points, not a photo. Your signs, settings and log live in `%USERPROFILE%\.gesture-control`.

**How do I know it is awake?** Reina sits in the corner of the screen. While she waves, the camera is on and the bar shows how long is left. When she dozes off, clap to wake her. The cross hides her until the next clap.

**Can a video or a call wake it?** Clapcast checks how loud the speakers are at the moment of the clap, and ignores claps that come from them. It reads only the volume, never the sound. While another program uses the microphone, claps are ignored too, and you can change that in Settings.

**Is it heavy?** While waiting for a clap it used about 140 MB of memory and 0.3% CPU on my laptop. With the camera on, about 450 MB.

**What does Akira still worry about?**
- Similar signs can be confused, and reliability in daily use is still being tested.
- Ignoring claps from the speakers was tested on simulated claps, not yet in a real call.
- Clapping over loud music was tested only on simulated sound: 33 claps out of 40 were heard.
- It has run on one Windows 11 laptop so far. If you try it on yours, [tell me how it went](https://github.com/BDaaac/clapcast/issues).

<sub>Open source under the <a href="LICENSE">MIT license</a>. Hand, face and body tracking: <a href="https://github.com/google-ai-edge/mediapipe">MediaPipe</a>. Screen font: <a href="https://fonts.google.com/specimen/Handjet">Handjet</a>, SIL Open Font License. The characters were drawn with an AI image model. The page graphics are rendered by the app's own drawing code: <a href="docs/make_art.py">make_art.py</a>.</sub>
