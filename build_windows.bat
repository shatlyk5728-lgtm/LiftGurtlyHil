@echo off
py -m pip install --upgrade pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name LiftGurtlyHil app.py
echo.
echo EXE: dist\LiftGurtlyHil.exe
pause
