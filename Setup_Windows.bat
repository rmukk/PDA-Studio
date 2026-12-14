@echo off
cd /d "%~dp0"
echo This creates a local .venv and downloads the packages listed in requirements.txt.
pause
py -3 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Setup complete. Use Start.bat next time.
call Start.bat
exit /b
:fail
echo Check your Python installation and internet connection. See README.md.
pause
exit /b 1
