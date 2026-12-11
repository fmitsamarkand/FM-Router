@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Устанавливаю библиотеки для сборки...
python -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name "FM Router" --icon web\img\icon.ico --add-data "web;web" --collect-all customtkinter --collect-all webview --collect-all netaddr --hidden-import qrcode app.py
echo.
echo Готово: файл dist\FM Router.exe
pause
