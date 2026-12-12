@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto failure
.venv\Scripts\python.exe -c "import sgp4" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failure
.venv\Scripts\python.exe KMD_CPS.py
if not errorlevel 1 exit /b
:failure
echo Check Python 3 with Tk and the sgp4 requirement.
pause
