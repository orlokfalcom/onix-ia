@echo off
REM ============================================================================
REM ONIX — Launcher Universal para Windows (CMD / PowerShell)
REM ============================================================================
setlocal
set PYTHONUTF8=1
set "SCRIPT_DIR=%~dp0"
if not defined OLLAMA_MODELS set "OLLAMA_MODELS=%SCRIPT_DIR%models"

where py >nul 2>&1
if %ERRORLEVEL%==0 (
  py -3 "%SCRIPT_DIR%onix_autonomous.py" %*
  exit /b %ERRORLEVEL%
)

where python >nul 2>&1
if %ERRORLEVEL%==0 (
  python "%SCRIPT_DIR%onix_autonomous.py" %*
  exit /b %ERRORLEVEL%
)

where python3 >nul 2>&1
if %ERRORLEVEL%==0 (
  python3 "%SCRIPT_DIR%onix_autonomous.py" %*
  exit /b %ERRORLEVEL%
)

echo [ONIX ERRO] Python 3.10+ nao encontrado no PATH.
exit /b 1
