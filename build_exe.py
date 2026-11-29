#!/usr/bin/env python3
"""
Construtor de Executável Nativo da ONIX (build_exe.py)

Gera `onix/ONIX.exe` — executável nativo do Windows (~15 KB, zero dependências
de build além do .NET Framework embutido no Windows) com:
- Duplo clique: sobe o Ollama local (se instalado), inicia o Painel Web da ONIX
  em http://127.0.0.1:8765 e abre automaticamente o navegador;
- Linha de comando: aceita `--loop` (loop autônomo), `--chat`, `--train`,
  `--once`, `--help` e todas as flags de `onix_autonomous.py`.

Também oferece `--standalone` para gerar um executável autocontido com Python
embutido via PyInstaller (se desejado).

Uso:
  python build_exe.py
  python build_exe.py --standalone
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent
ONIX_DIR = ROOT_DIR / "onix"
OUTPUT_EXE = ONIX_DIR / "ONIX.exe"

CSHARP_LAUNCHER = r'''
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using System.Threading;

namespace OnixLauncher
{
    internal static class Program
    {
        private static int Main(string[] args)
        {
            try
            {
                string exeDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
                string onixDir = ResolveOnixDir(exeDir);
                string scriptPath = Path.Combine(onixDir, "onix_autonomous.py");
                string pyzPath = Path.Combine(exeDir, "onix.pyz");
                if (!File.Exists(pyzPath))
                    pyzPath = Path.Combine(onixDir, "onix.pyz");

                string target = File.Exists(scriptPath) ? scriptPath : (File.Exists(pyzPath) ? pyzPath : null);
                if (target == null)
                {
                    Console.Error.WriteLine("[ONIX ERRO] onix_autonomous.py ou onix.pyz nao encontrado em: " + onixDir);
                    PauseIfInteractive(args);
                    return 1;
                }

                string pythonExe = FindPython();
                if (pythonExe == null)
                {
                    Console.Error.WriteLine("[ONIX ERRO] Python 3.10+ nao encontrado no PATH. Instale em https://python.org");
                    PauseIfInteractive(args);
                    return 1;
                }

                string modelsDir = Path.Combine(onixDir, "models");
                Directory.CreateDirectory(modelsDir);
                Environment.SetEnvironmentVariable("PYTHONUTF8", "1");
                if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("OLLAMA_MODELS")))
                    Environment.SetEnvironmentVariable("OLLAMA_MODELS", modelsDir);

                TryStartOllamaIfInstalled(modelsDir);

                bool doubleClickWebMode = (args.Length == 0);
                var pyArgs = new List<string>();
                if (pythonExe.EndsWith("py.exe", StringComparison.OrdinalIgnoreCase))
                    pyArgs.Add("-3");

                pyArgs.Add(Quote(target));

                if (doubleClickWebMode)
                {
                    pyArgs.Add("--desktop");
                    pyArgs.Add("--host");
                    pyArgs.Add("127.0.0.1");
                    pyArgs.Add("--port");
                    pyArgs.Add("8765");
                }
                else
                {
                    foreach (string a in args)
                    {
                        if (a == "--loop") continue;
                        pyArgs.Add(Quote(a));
                    }
                }

                var psi = new ProcessStartInfo
                {
                    FileName = pythonExe,
                    Arguments = string.Join(" ", pyArgs),
                    WorkingDirectory = onixDir,
                    UseShellExecute = false
                };

                if (doubleClickWebMode)
                {
                    string pyw = pythonExe.EndsWith("python.exe", StringComparison.OrdinalIgnoreCase)
                        ? pythonExe.Substring(0, pythonExe.Length - "python.exe".Length) + "pythonw.exe"
                        : pythonExe;
                    var psiDesktop = new ProcessStartInfo
                    {
                        FileName = File.Exists(pyw) ? pyw : pythonExe,
                        Arguments = string.Join(" ", pyArgs),
                        WorkingDirectory = onixDir,
                        UseShellExecute = false,
                        CreateNoWindow = true
                    };
                    var proc = Process.Start(psiDesktop);
                    if (proc == null) return 1;
                    proc.WaitForExit();
                    return proc.ExitCode;
                }
                else
                {
                    var proc = Process.Start(psi);
                    if (proc == null) return 1;
                    proc.WaitForExit();
                    return proc.ExitCode;
                }
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine("[ONIX ERRO] " + ex.Message);
                PauseIfInteractive(args);
                return 1;
            }
        }

        private static string ResolveOnixDir(string exeDir)
        {
            if (File.Exists(Path.Combine(exeDir, "onix_autonomous.py")))
                return exeDir;
            string sub = Path.Combine(exeDir, "onix");
            if (File.Exists(Path.Combine(sub, "onix_autonomous.py")))
                return sub;
            return exeDir;
        }

        private static string FindPython()
        {
            string[] candidates = { "python.exe", "py.exe", "python3.exe" };
            string pathEnv = Environment.GetEnvironmentVariable("PATH") ?? "";
            foreach (string name in candidates)
            {
                foreach (string dir in pathEnv.Split(';'))
                {
                    if (string.IsNullOrWhiteSpace(dir)) continue;
                    string full = Path.Combine(dir.Trim(), name);
                    if (File.Exists(full)) return full;
                }
            }
            return null;
        }

        private static void TryStartOllamaIfInstalled(string modelsDir)
        {
            if (IsPortOpen("127.0.0.1", 11434, 150)) return;
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string ollamaExe = Path.Combine(localApp, "Programs", "Ollama", "ollama.exe");
            if (!File.Exists(ollamaExe)) return;

            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = ollamaExe,
                    Arguments = "serve",
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };
                psi.EnvironmentVariables["OLLAMA_MODELS"] = modelsDir;
                Process.Start(psi);
            }
            catch { }
        }

        private static bool IsPortOpen(string host, int port, int timeoutMs)
        {
            try
            {
                using (var client = new TcpClient())
                {
                    var ar = client.BeginConnect(host, port, null, null);
                    bool ok = ar.AsyncWaitHandle.WaitOne(timeoutMs);
                    if (ok && client.Connected)
                    {
                        client.EndConnect(ar);
                        return true;
                    }
                }
            }
            catch { }
            return false;
        }

        private static bool WaitForPort(string host, int port, int maxWaitMs)
        {
            int elapsed = 0;
            while (elapsed < maxWaitMs)
            {
                if (IsPortOpen(host, port, 150)) return true;
                Thread.Sleep(150);
                elapsed += 150;
            }
            return false;
        }

        private static string Quote(string s)
        {
            if (string.IsNullOrEmpty(s)) return "\"\"";
            if (!s.Contains(" ") && !s.Contains("\"")) return s;
            return "\"" + s.Replace("\"", "\\\"") + "\"";
        }

        private static void PauseIfInteractive(string[] args)
        {
            if (args.Length == 0)
            {
                Console.WriteLine("Pressione ENTER para sair...");
                Console.ReadLine();
            }
        }
    }
}
'''


def encontrar_csc() -> Optional[Path]:
    """Localiza o compilador C# nativo embutido no Windows (.NET Framework)."""
    candidatos = [
        Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
    ]
    for c in candidatos:
        if c.exists():
            return c
    achado = shutil.which("csc")
    return Path(achado) if achado else None


def compilar_launcher_nativo(destino: Path = OUTPUT_EXE) -> Path:
    """Compila `ONIX.exe` nativo usando o `csc.exe` do Windows."""
    if os.name != "nt":
        raise RuntimeError("A compilação de .exe nativo via csc.exe requer Windows. Em Linux/macOS use `python build_portable.py` (onix.pyz).")

    csc = encontrar_csc()
    if csc is None:
        raise FileNotFoundError("Compilador csc.exe (.NET Framework) não encontrado.")

    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "OnixLauncher.cs"
        src.write_text(CSHARP_LAUNCHER, encoding="utf-8")
        cmd = [
            str(csc),
            "/nologo",
            "/optimize+",
            "/target:winexe",
            f"/out:{destino}",
            str(src),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Falha ao compilar ONIX.exe:\n{proc.stdout}\n{proc.stderr}")
    return destino


def compilar_pyinstaller() -> Path:
    """Gera executável autocontido com Python embutido via PyInstaller."""
    if subprocess.run([sys.executable, "-m", "PyInstaller", "--version"], capture_output=True, check=False).returncode != 0:
        print("[ONIX] Instalando PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    sep = ";" if os.name == "nt" else ":"
    hidden_imports = [
        "http.server",
        "html",
        "hmac",
        "secrets",
        "ipaddress",
        "sqlite3",
        "statistics",
        "struct",
        "csv",
        "ctypes",
        "uuid",
        "wave",
        "webbrowser",
        "xml.etree.ElementTree",
        "zipfile",
        "zlib",
        "concurrent.futures",
        "importlib.util",
        "urllib.request",
        "urllib.parse",
        "urllib.error",
        "tkinter",
        "tkinter.ttk",
        "tkinter.scrolledtext",
        "tkinter.filedialog",
        "tkinter.messagebox",
    ]
    if os.name == "nt":
        hidden_imports.extend(["winreg", "winsound"])

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--noconsole",
        "--name",
        "ONIX_standalone",
        "--distpath",
        str(ONIX_DIR),
        "--add-data",
        f"{ONIX_DIR / 'skills'}{sep}skills",
        "--add-data",
        f"{ONIX_DIR / 'system_prompt.md'}{sep}.",
        "--add-data",
        f"{ONIX_DIR / 'config.yaml'}{sep}.",
    ]
    for mod in hidden_imports:
        cmd.extend(["--hidden-import", mod])
    cmd.append(str(ONIX_DIR / "onix_autonomous.py"))
    subprocess.run(cmd, cwd=str(ONIX_DIR), check=True)
    return ONIX_DIR / "ONIX_standalone.exe"


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera executável nativo ONIX.exe para Windows.")
    parser.add_argument("--standalone", action="store_true", help="Empacota também o interpretador Python via PyInstaller.")
    args = parser.parse_args()

    if args.standalone:
        exe = compilar_pyinstaller()
    else:
        exe = compilar_launcher_nativo()

    print(f"[OK] Executável nativo gerado: {exe} ({exe.stat().st_size // 1024} KB)")
    print("     Duplo clique: inicia a ONIX + abre o Painel Web em http://127.0.0.1:8765")
    print(f'     Terminal:     "{exe}" --chat | --loop | --train | --once | --help')
    return 0


if __name__ == "__main__":
    sys.exit(main())
