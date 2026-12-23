#!/usr/bin/env python3
"""
ONIX v6.0 — Construtor de Executáveis Nativos Windows (build_exe.py)

Gera executáveis nativos PE/Windows (sem pip obrigatório, via `csc.exe` do .NET Framework
embutido no Windows):
  1. `onix/ONIX.exe` (`/target:winexe`):
     - Duplo clique sem janela preta: inicia o Painel Web da ONIX v6.0 em
       http://127.0.0.1:8765 e abre automaticamente o navegador;
     - Suporta flags `--production`, `--auto-train`, `--check-only`, `--chat`, `--once`, `--help`.
  2. `onix/ONIX_Production.exe` (`/target:exe` console/serviço):
     - Executa diretamente `onix/run_production.py` preservando stdout/stderr, códigos de saída,
       preflight gate (`--strict`), `--backup-on-start`, `--check-only` e graceful shutdown.
  3. Detecção robusta de Python 3.10+: prioriza `py.exe -3` e valida a versão real para
     nunca cair em instalações legadas de Python 2.x presentes no PATH.

Uso:
  py -3 build_exe.py
  py -3 build_exe.py --production-only
"""

from __future__ import annotations

import argparse
import hashlib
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
OUTPUT_PROD_EXE = ONIX_DIR / "ONIX_Production.exe"
ICON_ICO = ONIX_DIR / "assets" / "onix_icon.ico"

CSHARP_COMMON_HELPERS = r'''
        private static string ResolveOnixDir(string exeDir)
        {
            if (File.Exists(Path.Combine(exeDir, "onix_autonomous.py")) || File.Exists(Path.Combine(exeDir, "run_production.py")))
                return exeDir;
            string sub = Path.Combine(exeDir, "onix");
            if (File.Exists(Path.Combine(sub, "onix_autonomous.py")) || File.Exists(Path.Combine(sub, "run_production.py")))
                return sub;
            string parent = Directory.GetParent(exeDir) != null ? Directory.GetParent(exeDir).FullName : exeDir;
            if (File.Exists(Path.Combine(parent, "onix_autonomous.py")))
                return parent;
            return exeDir;
        }

        private static bool IsPython3(string exePath, string extraArg)
        {
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = exePath,
                    Arguments = string.IsNullOrEmpty(extraArg) ? "--version" : (extraArg + " --version"),
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                };
                using (var p = Process.Start(psi))
                {
                    if (p == null) return false;
                    string outTxt = p.StandardOutput.ReadToEnd() + " " + p.StandardError.ReadToEnd();
                    p.WaitForExit(3000);
                    return p.ExitCode == 0 && outTxt.IndexOf("Python 3.", StringComparison.OrdinalIgnoreCase) >= 0;
                }
            }
            catch
            {
                return false;
            }
        }

        private static string FindPython3(out bool usePyLauncherFlag)
        {
            usePyLauncherFlag = false;

            // 1. Prioriza py.exe -3 (launcher oficial Windows que ignora Python 2.x no PATH)
            string winDir = Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            string winPy = Path.Combine(winDir, "py.exe");
            if (File.Exists(winPy) && IsPython3(winPy, "-3"))
            {
                usePyLauncherFlag = true;
                return winPy;
            }

            string pathEnv = Environment.GetEnvironmentVariable("PATH") ?? "";
            string[] names = { "py.exe", "python3.exe", "python.exe" };
            foreach (string name in names)
            {
                foreach (string dir in pathEnv.Split(';'))
                {
                    if (string.IsNullOrWhiteSpace(dir)) continue;
                    string full = Path.Combine(dir.Trim(), name);
                    if (!File.Exists(full)) continue;
                    bool flag = name.Equals("py.exe", StringComparison.OrdinalIgnoreCase);
                    if (IsPython3(full, flag ? "-3" : ""))
                    {
                        usePyLauncherFlag = flag;
                        return full;
                    }
                }
            }

            // 2. Fallback para diretórios padrão C:\Python3* e LocalAppData
            var roots = new List<string> { @"C:\", Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Python") };
            foreach (string r in roots)
            {
                try
                {
                    if (!Directory.Exists(r)) continue;
                    string[] dirs = Directory.GetDirectories(r, "Python3*");
                    Array.Sort(dirs);
                    Array.Reverse(dirs);
                    foreach (string d in dirs)
                    {
                        string cand = Path.Combine(d, "python.exe");
                        if (File.Exists(cand) && IsPython3(cand, "")) return cand;
                    }
                }
                catch { }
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

        private static string Quote(string s)
        {
            if (string.IsNullOrEmpty(s)) return "\"\"";
            if (!s.Contains(" ") && !s.Contains("\"")) return s;
            return "\"" + s.Replace("\"", "\\\"") + "\"";
        }
'''

CSHARP_GUI_LAUNCHER = r'''
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using System.Reflection;
using System.Threading;

[assembly: AssemblyTitle("ONIX v6.0 Desktop & Production Launcher")]
[assembly: AssemblyProduct("ONIX v6.0 Sovereign AI Platform")]
[assembly: AssemblyVersion("6.0.0.0")]
[assembly: AssemblyFileVersion("6.0.0.0")]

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
                bool usePy3Flag;
                string pythonExe = FindPython3(out usePy3Flag);
                if (pythonExe == null)
                {
                    Console.Error.WriteLine("[ONIX v6.0 ERRO] Python 3.10+ nao encontrado. Instale em https://python.org");
                    return 1;
                }

                string modelsDir = Path.Combine(onixDir, "models");
                Directory.CreateDirectory(modelsDir);
                Environment.SetEnvironmentVariable("PYTHONUTF8", "1");
                if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("OLLAMA_MODELS")))
                    Environment.SetEnvironmentVariable("OLLAMA_MODELS", modelsDir);

                bool isProdFlag = false;
                bool isAutoTrainFlag = false;
                bool isResearchFlag = false;
                var forwardArgs = new List<string>();
                foreach (string a in args)
                {
                    if (a == "--production") { isProdFlag = true; continue; }
                    if (a == "--auto-train") { isAutoTrainFlag = true; continue; }
                    if (a == "--research" || a == "--topics") { isResearchFlag = true; forwardArgs.Add(a); continue; }
                    if (a == "--version")
                    {
                        Console.WriteLine("ONIX v6.0 (6.0.0)");
                        return 0;
                    }
                    forwardArgs.Add(a);
                }

                string target;
                if (isResearchFlag)
                {
                    target = Path.Combine(onixDir, "skills", "online_autonomous_research_engine.py");
                }
                else if (isAutoTrainFlag)
                {
                    target = Path.Combine(onixDir, "skills", "auto_training_orchestrator_v6.py");
                    if (forwardArgs.Count == 0) forwardArgs.Add("--run");
                }
                else if (isProdFlag || forwardArgs.Contains("--check-only") || forwardArgs.Contains("--strict"))
                {
                    target = Path.Combine(onixDir, "run_production.py");
                }
                else
                {
                    string autoScript = Path.Combine(onixDir, "onix_autonomous.py");
                    string prodScript = Path.Combine(onixDir, "run_production.py");
                    string pyzPath = Path.Combine(exeDir, "onix.pyz");
                    target = File.Exists(autoScript) ? autoScript : (File.Exists(prodScript) ? prodScript : pyzPath);
                }

                if (!File.Exists(target))
                {
                    Console.Error.WriteLine("[ONIX v6.0 ERRO] Script alvo nao encontrado: " + target);
                    return 1;
                }

                TryStartOllamaIfInstalled(modelsDir);

                bool doubleClickMode = (args.Length == 0);
                var pyArgs = new List<string>();
                if (usePy3Flag) pyArgs.Add("-3");
                pyArgs.Add(Quote(target));

                if (doubleClickMode && target.EndsWith("onix_autonomous.py", StringComparison.OrdinalIgnoreCase))
                {
                    pyArgs.Add("--desktop");
                    pyArgs.Add("--host");
                    pyArgs.Add("127.0.0.1");
                    pyArgs.Add("--port");
                    pyArgs.Add("8765");
                }
                else
                {
                    foreach (string a in forwardArgs)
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
                    UseShellExecute = false,
                    CreateNoWindow = doubleClickMode
                };
                var proc = Process.Start(psi);
                if (proc == null) return 1;
                proc.WaitForExit();
                return proc.ExitCode;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine("[ONIX v6.0 ERRO] " + ex.Message);
                return 1;
            }
        }
''' + CSHARP_COMMON_HELPERS + r'''
    }
}
'''

CSHARP_PROD_CONSOLE = r'''
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using System.Reflection;

[assembly: AssemblyTitle("ONIX v6.0 Production Server Executable")]
[assembly: AssemblyProduct("ONIX v6.0 Sovereign AI Platform")]
[assembly: AssemblyVersion("6.0.0.0")]
[assembly: AssemblyFileVersion("6.0.0.0")]

namespace OnixProduction
{
    internal static class Program
    {
        private static int Main(string[] args)
        {
            try
            {
                foreach (string a in args)
                {
                    if (a == "--version")
                    {
                        Console.WriteLine("ONIX_Production v6.0 (6.0.0)");
                        return 0;
                    }
                }

                string exeDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
                string onixDir = ResolveOnixDir(exeDir);
                bool usePy3Flag;
                string pythonExe = FindPython3(out usePy3Flag);
                if (pythonExe == null)
                {
                    Console.Error.WriteLine("[ONIX_Production ERRO] Python 3.10+ nao encontrado.");
                    return 1;
                }

                bool isAutoTrain = false;
                bool isResearch = false;
                var forwardArgs = new List<string>();
                foreach (string a in args)
                {
                    if (a == "--auto-train") { isAutoTrain = true; continue; }
                    if (a == "--research" || a == "--topics") { isResearch = true; forwardArgs.Add(a); continue; }
                    forwardArgs.Add(a);
                }

                string target = isResearch
                    ? Path.Combine(onixDir, "skills", "online_autonomous_research_engine.py")
                    : (isAutoTrain
                        ? Path.Combine(onixDir, "skills", "auto_training_orchestrator_v6.py")
                        : Path.Combine(onixDir, "run_production.py"));

                if (!File.Exists(target))
                {
                    Console.Error.WriteLine("[ONIX_Production ERRO] Arquivo nao encontrado: " + target);
                    return 1;
                }

                if (isAutoTrain && forwardArgs.Count == 0)
                    forwardArgs.Add("--run");

                Environment.SetEnvironmentVariable("PYTHONUTF8", "1");
                var pyArgs = new List<string>();
                if (usePy3Flag) pyArgs.Add("-3");
                pyArgs.Add(Quote(target));
                foreach (string a in forwardArgs)
                    pyArgs.Add(Quote(a));

                var psi = new ProcessStartInfo
                {
                    FileName = pythonExe,
                    Arguments = string.Join(" ", pyArgs),
                    WorkingDirectory = onixDir,
                    UseShellExecute = false
                };
                var proc = Process.Start(psi);
                if (proc == null) return 1;
                proc.WaitForExit();
                return proc.ExitCode;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine("[ONIX_Production ERRO] " + ex.Message);
                return 1;
            }
        }
''' + CSHARP_COMMON_HELPERS + r'''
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


def _compilar_cs(codigo: str, destino: Path, target: str) -> Path:
    if os.name != "nt":
        raise RuntimeError("Compilação .exe via csc.exe requer Windows. Use build_portable.py (onix.pyz) em Linux/macOS.")
    csc = encontrar_csc()
    if csc is None:
        raise FileNotFoundError("Compilador csc.exe (.NET Framework) não encontrado.")

    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / (destino.stem + ".cs")
        src.write_text(codigo, encoding="utf-8")
        cmd = [str(csc), "/nologo", "/optimize+", f"/target:{target}", f"/out:{destino}"]
        if ICON_ICO.is_file():
            cmd.append(f"/win32icon:{ICON_ICO}")
        cmd.append(str(src))
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Falha ao compilar {destino.name}:\n{proc.stdout}\n{proc.stderr}")
    return destino


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="ONIX v6.0 — Construtor de Executáveis Nativos Windows.")
    parser.add_argument("--production-only", action="store_true", help="Compila apenas ONIX_Production.exe.")
    args = parser.parse_args()

    built: list[Path] = []
    if not args.production_only:
        built.append(_compilar_cs(CSHARP_GUI_LAUNCHER, OUTPUT_EXE, target="winexe"))
    built.append(_compilar_cs(CSHARP_PROD_CONSOLE, OUTPUT_PROD_EXE, target="exe"))

    for exe in built:
        print(f"[OK] {exe.name} gerado: {exe} ({exe.stat().st_size / 1024:.1f} KB | SHA-256: {_sha256_file(exe)[:16]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
