@echo off
cd /d "%~dp0"

echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Building EXE...
pyinstaller --noconfirm --onefile --windowed --name "CherryPickTool" --icon "icon.ico" --clean main.py

echo.
echo Done! EXE file: dist\CherryPickTool.exe
pause
