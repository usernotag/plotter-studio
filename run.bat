@echo off
cd /d "%~dp0"
if not exist .venv (
    py -3 -m venv .venv || goto :error
)
.venv\Scripts\python -m pip install -q -r requirements.txt || goto :error
.venv\Scripts\python main.py || goto :error
exit /b 0
:error
echo.
echo ERROR: see messages above. Python 3.10+ is required.
pause
exit /b 1
