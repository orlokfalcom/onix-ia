#!/usr/bin/env python3
"""
Construtor de Instaladores Multiplataforma da ONIX (build_installers.py)

Gera a pasta `./dist/installers/` com instaladores prontos para:
1. Windows: `ONIX_Installer_Windows.exe` (instalador nativo sem prompt que copia
   a ONIX para `%LOCALAPPDATA%\\ONIX` e cria atalhos na Área de Trabalho e Menu Iniciar);
2. Linux / macOS / Android Termux: `install_onix_unix.sh` (LF, instala `onix.pyz`
   e comando global `onix`);
3. Android (APK via ADB/Gradle ou PWA): `install_onix_android.bat` (CRLF);
4. Guia rápido: `README_INSTALADORES.md`.

Uso:
  python build_installers.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ONIX_DIR = ROOT_DIR / "onix"
DIST_INST = ROOT_DIR / "dist" / "installers"

WINDOWS_INSTALLER_CS = r'''
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

namespace OnixInstaller
{
    internal static class Program
    {
        [STAThread]
        private static int Main()
        {
            try
            {
                string srcRoot = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
                string payloadDir = Path.Combine(srcRoot, "payload");
                if (!Directory.Exists(payloadDir))
                {
                    MessageBox.Show("Pasta 'payload' nao encontrada ao lado do instalador.", "ONIX Instalador", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return 1;
                }

                string destDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ONIX");
                CopyDirectory(payloadDir, destDir);

                string exePrincipal = Path.Combine(destDir, "ONIX_standalone.exe");
                if (!File.Exists(exePrincipal)) exePrincipal = Path.Combine(destDir, "ONIX.exe");
                string exeHub = Path.Combine(destDir, "bin", "ONIX_Hub.exe");

                string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                string startMenu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "ONIX");
                Directory.CreateDirectory(startMenu);

                CreateShortcut(Path.Combine(desktop, "ONIX.lnk"), exePrincipal, destDir, "ONIX — IA Autonoma Local");
                CreateShortcut(Path.Combine(startMenu, "ONIX.lnk"), exePrincipal, destDir, "ONIX — IA Autonoma Local");
                if (File.Exists(exeHub))
                {
                    CreateShortcut(Path.Combine(desktop, "ONIX Hub.lnk"), exeHub, destDir, "ONIX Hub — Central de Eficiencia");
                    CreateShortcut(Path.Combine(startMenu, "ONIX Hub.lnk"), exeHub, destDir, "ONIX Hub — Central de Eficiencia");
                }

                var abrir = MessageBox.Show(
                    "ONIX instalada com sucesso em:\n" + destDir + "\n\nAtalhos criados na Area de Trabalho e Menu Iniciar.\nDeseja abrir a ONIX agora?",
                    "ONIX Instalador",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Information
                );
                if (abrir == DialogResult.Yes && File.Exists(exePrincipal))
                {
                    Process.Start(new ProcessStartInfo { FileName = exePrincipal, WorkingDirectory = destDir, UseShellExecute = true });
                }
                return 0;
            }
            catch (Exception ex)
            {
                MessageBox.Show("Erro na instalacao: " + ex.Message, "ONIX Instalador", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return 1;
            }
        }

        private static void CopyDirectory(string src, string dst)
        {
            Directory.CreateDirectory(dst);
            foreach (string file in Directory.GetFiles(src))
            {
                string target = Path.Combine(dst, Path.GetFileName(file));
                File.Copy(file, target, true);
            }
            foreach (string dir in Directory.GetDirectories(src))
            {
                CopyDirectory(dir, Path.Combine(dst, Path.GetFileName(dir)));
            }
        }

        private static void CreateShortcut(string lnkPath, string targetPath, string workDir, string desc)
        {
            string ps = "$ws = New-Object -ComObject WScript.Shell; " +
                        "$s = $ws.CreateShortcut('" + lnkPath.Replace("'", "''") + "'); " +
                        "$s.TargetPath = '" + targetPath.Replace("'", "''") + "'; " +
                        "$s.WorkingDirectory = '" + workDir.Replace("'", "''") + "'; " +
                        "$s.Description = '" + desc.Replace("'", "''") + "'; " +
                        "$s.Save();";
            var p = Process.Start(new ProcessStartInfo
            {
                FileName = "powershell",
                Arguments = "-NoProfile -WindowStyle Hidden -Command \"" + ps + "\"",
                UseShellExecute = false,
                CreateNoWindow = true
            });
            if (p != null) p.WaitForExit(5000);
        }
    }
}
'''

UNIX_INSTALLER_SH = """#!/usr/bin/env bash
set -euo pipefail

DEST="$HOME/.local/share/onix"
BIN="$HOME/.local/bin"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$DEST" "$BIN"
cp -f "$SCRIPT_DIR/payload/onix.pyz" "$DEST/onix.pyz"

cat > "$BIN/onix" <<'EOF'
#!/usr/bin/env bash
exec python3 "$HOME/.local/share/onix/onix.pyz" "$@"
EOF
chmod +x "$BIN/onix"

echo "[OK] ONIX instalada em $DEST"
echo "Execute com: onix --web   (ou onix --desktop / onix --jarvis)"
echo "Sincronizacao de habilidades ativa em: http://127.0.0.1:8765/api/skills/manifest"
"""

ANDROID_INSTALLER_BAT = """@echo off\r
setlocal\r
echo ============================================================\r
echo   ONIX — Instalador Android (APK via Gradle/ADB ou PWA)\r
echo ============================================================\r
echo.\r
where adb >nul 2>nul\r
if %ERRORLEVEL%==0 (\r
  echo [INFO] ADB detectado. Verificando dispositivo Android conectado...\r
  adb devices\r
  if exist "%~dp0..\\..\\onix_android\\gradlew.bat" (\r
    echo [INFO] Compilando e instalando APK da ONIX...\r
    pushd "%~dp0..\\..\\onix_android"\r
    call gradlew.bat installDebug\r
    popd\r
  ) else (\r
    echo [INFO] Projeto Android pronto em onix_android\\ — abra no Android Studio para gerar o APK assinado.\r
  )\r
) else (\r
  echo [INFO] ADB nao encontrado. Voce pode instalar a ONIX no Android em 5 segundos via PWA:\r
  echo   1. Inicie a ONIX no Windows (ONIX_standalone.exe ou ONIX_Cell.exe)\r
  echo   2. No celular conectado ao mesmo Wi-Fi, abra http://IP_DO_PC:8765\r
  echo   3. Toque em "Adicionar a tela inicial" (sincronizacao automatica de habilidades ativa!)\r
)\r
echo.\r
pause\r
"""

README_INST = """# Instaladores Multiplataforma — ONIX v2.5

Esta pasta contém os instaladores prontos para **Windows**, **Linux / macOS / Termux** e **Android**, todos com **sincronização unificada de habilidades** (`/api/skills/manifest` e `/api/skills/sync`):

1. **Windows (`ONIX_Installer_Windows.exe`)**
   - Duplo clique para instalar automaticamente em `%LOCALAPPDATA%\\ONIX` e criar atalhos **ONIX** e **ONIX Hub** na Área de Trabalho e Menu Iniciar.
2. **Linux / macOS / Android Termux (`install_onix_unix.sh`)**
   - Execute: `bash install_onix_unix.sh` → instala o comando global `onix`.
3. **Android (`install_onix_android.bat`)**
   - Instala o APK via ADB/Gradle (se conectado via USB) ou orienta a instalação imediata via PWA no mesmo Wi-Fi.
4. **Web (GitHub Pages)**
   - Já publicado em `docs/index.html` com `docs/skills_manifest.json` sincronizado automaticamente.
"""


def _localizar_csc() -> Path | None:
    for p in (
        Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
    ):
        if p.is_file():
            return p
    return None


def main() -> int:
    payload = DIST_INST / "payload"
    payload_bin = payload / "bin"
    payload_bin.mkdir(parents=True, exist_ok=True)

    # Copia binários e pacote portátil para o payload do instalador
    for arq in (
        ONIX_DIR / "ONIX_standalone.exe",
        ONIX_DIR / "ONIX.exe",
        ROOT_DIR / "onix.pyz",
    ):
        if arq.is_file():
            shutil.copy2(arq, payload / arq.name)

    if (ONIX_DIR / "bin").is_dir():
        for exe in (ONIX_DIR / "bin").glob("*.exe"):
            shutil.copy2(exe, payload_bin / exe.name)

    # Compila instalador nativo Windows (sem console)
    csc = _localizar_csc()
    win_inst = DIST_INST / "ONIX_Installer_Windows.exe"
    if csc is not None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "OnixInstaller.cs"
            src.write_text(WINDOWS_INSTALLER_CS, encoding="utf-8")
            proc = subprocess.run(
                [
                    str(csc),
                    "/nologo",
                    "/optimize+",
                    "/target:winexe",
                    "/r:System.Windows.Forms.dll",
                    f"/out:{win_inst}",
                    str(src),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Erro ao compilar instalador Windows:\n{proc.stdout}\n{proc.stderr}")

    # Grava instalador Unix (LF) e Android (CRLF) + README
    (DIST_INST / "install_onix_unix.sh").write_bytes(UNIX_INSTALLER_SH.encode("utf-8"))
    (DIST_INST / "install_onix_android.bat").write_bytes(ANDROID_INSTALLER_BAT.encode("utf-8"))
    (DIST_INST / "README_INSTALADORES.md").write_text(README_INST, encoding="utf-8")

    print("=== Instaladores ONIX gerados em:", DIST_INST, "===")
    for f in sorted(DIST_INST.iterdir()):
        if f.is_file():
            print(f"  [OK] {f.name:30s} ({max(1, f.stat().st_size // 1024)} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
