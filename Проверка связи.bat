@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Python: своё окружение .venv, иначе запускалка py, иначе python
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
echo Проверяю нужные библиотеки...
%PY% -m pip install -q --disable-pip-version-check -r requirements.txt
%PY% check.py
