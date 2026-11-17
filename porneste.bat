@echo off
setlocal
cd /d "%~dp0"
title GetFit

echo.
echo  GETFIT - Programul tau de antrenament
echo  Prima pornire necesita Internet pentru instalarea dependentelor.
echo.

if not exist ".venv\Scripts\python.exe" goto choose_python
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info[:2] == (3, 12); from pydantic_core import ArgsKwargs; import fastapi, sqlalchemy" >nul 2>&1
if errorlevel 1 goto backup_venv
goto install

:backup_venv
echo Mediul Python existent trebuie refacut. Baza de date ramane pastrata.
if not exist var mkdir var
for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss_fff"') do set "GETFIT_VENV_BACKUP=var\venv_backup_%%I"
if not defined GETFIT_VENV_BACKUP goto failed
move ".venv" "%GETFIT_VENV_BACKUP%" >nul
if errorlevel 1 goto failed

:choose_python
py -3.12 -c "import sys; assert sys.version_info[:2] == (3, 12)" >nul 2>&1
if errorlevel 1 goto try_python
set "GETFIT_PYTHON=py"
set "GETFIT_PY_ARGS=-3.12"
goto prepare

:try_python
python -c "import sys; assert sys.version_info[:2] == (3, 12)" >nul 2>&1
if errorlevel 1 goto missing_python
set "GETFIT_PYTHON=python"
set "GETFIT_PY_ARGS="

:prepare
echo [1/3] Creez mediul Python local...
%GETFIT_PYTHON% %GETFIT_PY_ARGS% -m venv .venv
if errorlevel 1 goto failed

:install
echo [1/3] Verific si instalez dependentele...
".venv\Scripts\python.exe" -m pip install --no-cache-dir --require-hashes -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "from pydantic_core import ArgsKwargs; import fastapi, sqlalchemy"
if errorlevel 1 goto failed
echo [2/3] Actualizez baza de date, pastrand istoricul...
".venv\Scripts\python.exe" -m scripts.init_db
if errorlevel 1 goto failed
echo [3/3] Pornesc GetFit. Pastreaza aceasta fereastra deschisa.
echo Deschide in browser: http://127.0.0.1:8000
".venv\Scripts\python.exe" -m scripts.start
if errorlevel 1 goto failed
exit /b 0

:missing_python
echo Python 3.12 nu a fost gasit.
echo Instaleaza Python 3.12 de la python.org si bifeaza Add python.exe to PATH.
echo Apoi deschide din nou acest fisier.
pause
exit /b 1

:failed
echo.
echo Pornirea nu a reusit. Mesajul de eroare este mai sus.
echo Datele tale sunt in var\getfit.db. Pastreaza acest fisier.
pause
exit /b 1
