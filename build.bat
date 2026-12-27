@echo off
rem Builds the standalone program: dist\Gestures\Gestures.exe (takes several minutes).
cd /d "%~dp0"
for %%I in ("%USERPROFILE%\.venvs\gesture-control") do set "VENV=%%~sI"
"%VENV%\Scripts\python.exe" -m pip install pyinstaller==6.22.3 || exit /b 1
"%VENV%\Scripts\python.exe" -m PyInstaller gestures.spec --noconfirm --workpath "%TEMP%\gestures-build" --distpath "%USERPROFILE%\Gestures-build"
