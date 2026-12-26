@echo off
cd /d "%~dp0"
if not exist .venv (
    py -3 -m venv .venv || goto :error
)
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || goto :error
.venv\Scripts\python -m PyInstaller --noconfirm --clean --windowed --onefile --name PlotterStudio main.py || goto :error
echo.
echo Done: dist\PlotterStudio.exe
pause
exit /b 0
:error
pause
exit /b 1
