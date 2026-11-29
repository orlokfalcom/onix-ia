# Instaladores Multiplataforma — ONIX v2.5

Esta pasta contém os instaladores prontos para **Windows**, **Linux / macOS / Termux** e **Android**, todos com **sincronização unificada de habilidades** (`/api/skills/manifest` e `/api/skills/sync`):

1. **Windows (`ONIX_Installer_Windows.exe`)**
   - Duplo clique para instalar automaticamente em `%LOCALAPPDATA%\ONIX` e criar atalhos **ONIX** e **ONIX Hub** na Área de Trabalho e Menu Iniciar.
2. **Linux / macOS / Android Termux (`install_onix_unix.sh`)**
   - Execute: `bash install_onix_unix.sh` → instala o comando global `onix`.
3. **Android (`install_onix_android.bat`)**
   - Instala o APK via ADB/Gradle (se conectado via USB) ou orienta a instalação imediata via PWA no mesmo Wi-Fi.
4. **Web (GitHub Pages)**
   - Já publicado em `docs/index.html` com `docs/skills_manifest.json` sincronizado automaticamente.
