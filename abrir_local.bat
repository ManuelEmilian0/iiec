@echo off
cd /d "%~dp0"
py -3 --version >nul 2>&1
if not errorlevel 1 (
  py -3 tools\local\servidor_local.py
  goto fin
)
python --version >nul 2>&1
if not errorlevel 1 (
  python tools\local\servidor_local.py
  goto fin
)
echo No se encontro Python 3. Instalalo desde https://www.python.org/downloads/
echo o abre index.html con la extension Live Server de VS Code.
:fin
pause
