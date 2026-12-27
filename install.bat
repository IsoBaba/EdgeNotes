@echo off
setlocal
cd /d "%~dp0"
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.10+ is required / Python 3.10+ gerekli: https://www.python.org/downloads/
  pause
  exit /b 1
)
echo Installing PySide6 / PySide6 kuruluyor...
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo Installation failed / Kurulum basarisiz oldu.
  pause
  exit /b 1
)
%PY% -c "import subprocess,sys,pathlib; e=pathlib.Path(sys.executable); w=e.with_name('pythonw.exe'); subprocess.Popen([str(w if w.exists() else e),'main.py'])"
