@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Устанавливаю библиотеки для сборки...
python -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller
python build_installer.py
echo.
echo Готово: dist\FM Router Setup.exe
pause
