@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Python: своё окружение .venv, иначе запускалка py, иначе python
set "PY=python"
set "PYW=pythonw"
where py >nul 2>nul && (set "PY=py -3" & set "PYW=pyw -3")
if exist ".venv\Scripts\python.exe" (set "PY=.venv\Scripts\python.exe" & set "PYW=.venv\Scripts\pythonw.exe")
echo Проверяю нужные библиотеки...
%PY% -m pip install -q --disable-pip-version-check -r requirements.txt
start "" %PYW% app.py
