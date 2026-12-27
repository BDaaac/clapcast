@echo off
rem The venv lives in a short path: Windows cannot load DLLs from paths over 260 chars.
cd /d "%~dp0"
set "VENV=%USERPROFILE%\.venvs\gesture-control"
if not exist "%VENV%\Scripts\python.exe" py -3.12 -m venv "%VENV%"
fc /b requirements.txt "%VENV%\installed.txt" >nul 2>&1
if errorlevel 1 (
    echo Installing libraries, this happens once...
    "%VENV%\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
    copy /y requirements.txt "%VENV%\installed.txt" >nul
)
rem MediaPipe cannot open its models from a non-ASCII path, so use the 8.3 short name.
for %%I in ("%VENV%") do set "VENV=%%~sI"
start "" "%VENV%\Scripts\pythonw.exe" app.py %*
exit /b 0

:failed
echo Installation failed, see the message above.
pause
exit /b 1
