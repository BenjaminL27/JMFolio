@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto nopy
call :setup
set "setup_result=%errorlevel%"
if exist ".tmp" rd /s /q ".tmp" >nul 2>nul
if not "%setup_result%"=="0" goto fail
".venv\Scripts\python.exe" folio.py %*
if errorlevel 1 goto fail
exit /b

rem Creates the virtual environment and installs dependencies. Temporary
rem files stay in .tmp inside this folder and pip keeps no download cache.
:setup
setlocal
set "TMPDIR=%CD%\.tmp"
set "TEMP=%CD%\.tmp"
set "TMP=%CD%\.tmp"
set "PIP_NO_CACHE_DIR=1"
if not exist ".tmp" mkdir ".tmp"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 exit /b 1
)
".venv\Scripts\python.exe" -c "import PIL, openpyxl" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install "Pillow>=10,<14" "openpyxl>=3.1,<4"
  if errorlevel 1 exit /b 1
)
".venv\Scripts\python.exe" -c "import tesserocr" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install --only-binary=:all: "tesserocr>=2.13,<3"
  if errorlevel 1 echo Automatic OCR setup failed. JMFolio will open with manual screenshot entry available.
)
exit /b 0

:nopy
echo Install Python 3.10 or newer from python.org with the Windows py launcher and Tk support.
:fail
pause
