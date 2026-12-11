@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Проверяю нужные библиотеки...
python -m pip install -q --disable-pip-version-check -r requirements.txt
start "" pythonw app.py
