@echo off
setlocal
echo ============================================================
echo   ONIX — Instalador Android (APK via Gradle/ADB ou PWA)
echo ============================================================
echo.
where adb >nul 2>nul
if %ERRORLEVEL%==0 (
  echo [INFO] ADB detectado. Verificando dispositivo Android conectado...
  adb devices
  if exist "%~dp0..\..\onix_android\gradlew.bat" (
    echo [INFO] Compilando e instalando APK da ONIX...
    pushd "%~dp0..\..\onix_android"
    call gradlew.bat installDebug
    popd
  ) else (
    echo [INFO] Projeto Android pronto em onix_android\ — abra no Android Studio para gerar o APK assinado.
  )
) else (
  echo [INFO] ADB nao encontrado. Voce pode instalar a ONIX no Android em 5 segundos via PWA:
  echo   1. Inicie a ONIX no Windows (ONIX_standalone.exe ou ONIX_Cell.exe)
  echo   2. No celular conectado ao mesmo Wi-Fi, abra http://IP_DO_PC:8765
  echo   3. Toque em "Adicionar a tela inicial" (sincronizacao automatica de habilidades ativa!)
)
echo.
pause
