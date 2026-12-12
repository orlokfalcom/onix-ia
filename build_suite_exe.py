#!/usr/bin/env python3
"""
Construtor da Suíte de Executáveis Especializados da ONIX (build_suite_exe.py)

Compila executáveis nativos ultraleves (~7 KB cada, zero dependências externas,
usando `csc.exe` nativo do Windows) em `./onix/bin/` para ampliar a eficiência
operacional da ONIX em tarefas dedicadas:

1. `ONIX_Cell.exe`    (sem console): Nó/Célula de processamento P2P em Modo Eco (`0.0.0.0:8765`);
2. `ONIX_Shield.exe`  (console):     Auditoria instantânea FIM SHA-256 + auto-restauração + Safety Guard;
3. `ONIX_Trainer.exe` (console):     Auto-treino incremental do disco + GraphRAG + Evolução + Selagem FIM;
4. `ONIX_Doctor.exe`  (console):     Diagnóstico completo de hardware, Hora Certa, Windows AI e regressão.

Uso:
  python build_suite_exe.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ONIX_DIR = ROOT_DIR / "onix"
BIN_DIR = ONIX_DIR / "bin"

def localizar_csc() -> Path | None:
    for p in (
        Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
    ):
        if p.is_file():
            return p
    return None

TEMPLATE_CS = r'''
using System;
using System.Diagnostics;
using System.IO;

namespace OnixTool
{
    internal static class Program
    {
        private static int Main(string[] args)
        {
            string exeDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
            string onixDir = File.Exists(Path.Combine(exeDir, "onix_autonomous.py"))
                ? exeDir
                : Path.GetFullPath(Path.Combine(exeDir, ".."));

            string pythonExe = FindPython(__PREFER_PYTHONW__);
            if (pythonExe == null)
            {
                if (!__WINDOWLESS__) Console.Error.WriteLine("[ONIX] Python 3.10+ nao encontrado.");
                return 1;
            }

            Environment.SetEnvironmentVariable("PYTHONUTF8", "1");
            Environment.SetEnvironmentVariable("OLLAMA_MODELS", Path.Combine(onixDir, "models"));

            string cmdArgs = __CMD_ARGS__;
            if (args.Length > 0)
            {
                foreach (string a in args) cmdArgs += " \"" + a.Replace("\"", "\\\"") + "\"";
            }

            var psi = new ProcessStartInfo
            {
                FileName = pythonExe,
                Arguments = cmdArgs,
                WorkingDirectory = onixDir,
                UseShellExecute = false,
                CreateNoWindow = __WINDOWLESS__
            };

            var p = Process.Start(psi);
            if (p == null) return 1;
            try
            {
                if (__ECO_PRIORITY__) p.PriorityClass = ProcessPriorityClass.BelowNormal;
            }
            catch { }
            p.WaitForExit();
            if (!__WINDOWLESS__ && !Console.IsOutputRedirected && !Console.IsInputRedirected)
            {
                Console.WriteLine("\nPressione ENTER para fechar...");
                try { Console.ReadLine(); } catch { }
            }
            return p.ExitCode;
        }

        private static string FindPython(bool preferPythonw)
        {
            string[] names = preferPythonw
                ? new[] { "pythonw.exe", "python.exe" }
                : new[] { "python.exe" };
            string pathEnv = Environment.GetEnvironmentVariable("PATH") ?? "";
            foreach (string dir in pathEnv.Split(';'))
            {
                if (string.IsNullOrWhiteSpace(dir)) continue;
                foreach (string n in names)
                {
                    try
                    {
                        string full = Path.Combine(dir.Trim(), n);
                        if (File.Exists(full)) return full;
                    }
                    catch { }
                }
            }
            return null;
        }
    }
}
'''

SUITE_SPECS: list[dict[str, object]] = [
    {
        "name": "ONIX_Cell.exe",
        "windowless": False,
        "eco_priority": True,
        "cmd_args": "onix_autonomous.py --web --host 0.0.0.0 --port 8765",
        "desc": "Célula de processamento P2P em Modo Eco com status visível (porta 8765)",
    },
    {
        "name": "ONIX_Shield.exe",
        "windowless": False,
        "eco_priority": False,
        "cmd_args": '-c "import subprocess, sys; rc1 = subprocess.call([sys.executable, \'skills/cyber_shield.py\', \'defend\', \'--auto-restore\']); rc2 = subprocess.call([sys.executable, \'skills/safety_guard.py\', \'scan\', \'skills\']); sys.exit(rc1 or rc2)"',
        "desc": "Auditoria instantânea FIM SHA-256 + auto-restauração + Safety Guard",
    },
    {
        "name": "ONIX_Trainer.exe",
        "windowless": False,
        "eco_priority": True,
        "cmd_args": '-c "import subprocess, sys; rc1 = subprocess.call([sys.executable, \'onix_autonomous.py\', \'--train\']); rc2 = subprocess.call([sys.executable, \'skills/continuous_evolver.py\', \'--once\']); rc3 = subprocess.call([sys.executable, \'skills/cyber_shield.py\', \'seal\']); sys.exit(rc1 or rc2 or rc3)"',
        "desc": "Auto-treino incremental no disco + GraphRAG + Evolução + Selagem FIM",
    },
    {
        "name": "ONIX_Doctor.exe",
        "windowless": False,
        "eco_priority": False,
        "cmd_args": '-c "import subprocess, sys; subprocess.call([sys.executable, \'skills/hardware_profile.py\']); subprocess.call([sys.executable, \'skills/windows_ai_bridge.py\', \'status\']); subprocess.call([sys.executable, \'skills/standalone_voice.py\', \'devices\']); subprocess.call([sys.executable, \'skills/jarvis_core.py\', \'ask\', \'que horas são\']); rc = subprocess.call([sys.executable, \'skills/cyber_shield.py\', \'defend\']); sys.exit(rc)"',
        "desc": "Diagnóstico completo de Hardware, Windows AI, Microfone, Hora Certa e Escudo",
    },
    {
        "name": "ONIX_Hub.exe",
        "windowless": True,
        "eco_priority": False,
        "cmd_args": "skills/onix_hub.py",
        "desc": "Central gráfica sem prompt para controlar todos os executáveis da ONIX em 1 clique",
    },
]


def compilar_suite() -> list[tuple[Path, str]]:
    csc = localizar_csc()
    if csc is None:
        raise RuntimeError("Compilador csc.exe do .NET Framework não encontrado.")

    BIN_DIR.mkdir(parents=True, exist_ok=True)
    gerados: list[tuple[Path, str]] = []

    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        for spec in SUITE_SPECS:
            nome = str(spec["name"])
            windowless = bool(spec["windowless"])
            eco = bool(spec["eco_priority"])
            codigo = (
                TEMPLATE_CS.replace("__WINDOWLESS__", "true" if windowless else "false")
                .replace("__PREFER_PYTHONW__", "true" if windowless else "false")
                .replace("__ECO_PRIORITY__", "true" if eco else "false")
                .replace("__CMD_ARGS__", json.dumps(str(spec["cmd_args"])))
            )
            src = tdp / f"{nome}.cs"
            src.write_text(codigo, encoding="utf-8")
            destino = BIN_DIR / nome
            cmd = [
                str(csc),
                "/nologo",
                "/optimize+",
                "/target:winexe" if windowless else "/target:exe",
                f"/out:{destino}",
                str(src),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"Falha ao compilar {nome}:\n{proc.stdout}\n{proc.stderr}")
            gerados.append((destino, str(spec["desc"])))
    return gerados


def main() -> int:
    gerados = compilar_suite()
    print("=== Suíte de Executáveis de Eficiência da ONIX ===")
    for arq, desc in gerados:
        print(f"  [OK] {arq.name:18s} ({arq.stat().st_size // 1024} KB) -> {desc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
