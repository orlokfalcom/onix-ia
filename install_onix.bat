@echo off
REM ============================================================================
REM ONIX — Instalador de 1 Clique para Windows
REM ============================================================================
setlocal
set PYTHONUTF8=1
set "SCRIPT_DIR=%~dp0"

where py >nul 2>&1
if %ERRORLEVEL%==0 (
  py -3 "%SCRIPT_DIR%install_onix.py" %*
  exit /b %ERRORLEVEL%
)

where python >nul 2>&1
if %ERRORLEVEL%==0 (
  python "%SCRIPT_DIR%install_onix.py" %*
  exit /b %ERRORLEVEL%
)

echo [ONIX ERRO] Python 3.10+ nao encontrado. Instale em https://python.org e execute novamente.
pause
exit /b 1
