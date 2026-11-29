#!/usr/bin/env python3
"""
ONIX Skill — Central de Controle & Eficiência (onix_hub.py)

Painel gráfico nativo (100% Python stdlib `tkinter`, sem tela de prompt) para
gerenciar todos os executáveis e módulos da ONIX em 1 clique:
- Abrir ONIX (Janela Própria);
- Iniciar/Verificar Célula P2P (ONIX_Cell.exe);
- Rodar Escudo Cibernético FIM + Safety Guard (ONIX_Shield.exe);
- Rodar Auto-Treinamento + GraphRAG (ONIX_Trainer.exe);
- Rodar Diagnóstico Completo (ONIX_Doctor.exe).

Uso CLI:
  python3 skills/onix_hub.py --test
"""

from __future__ import annotations

import argparse
import socket
import subprocess
import sys
import threading
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BIN_DIR = BASE_DIR / "bin"


def _porta_ativa(porta: int = 8765) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", porta), timeout=0.25):
            return True
    except OSError:
        return False


def abrir_hub() -> bool:
    try:
        import tkinter as tk
        from tkinter import scrolledtext
    except Exception:
        return False

    try:
        from skills.hardware_profile import _detectar_memoria_detalhes
        from skills.jarvis_core import obter_data_hora_certa
    except ImportError:
        from hardware_profile import _detectar_memoria_detalhes  # type: ignore[import-not-found]
        from jarvis_core import obter_data_hora_certa  # type: ignore[import-not-found]

    root = tk.Tk()
    root.title("ONIX Hub — Central de Eficiência")
    root.geometry("820x560")
    root.minsize(720, 480)
    root.configure(bg="#0a0d14")

    hdr = tk.Frame(root, bg="#121722", padx=16, pady=12)
    hdr.pack(fill="x")
    tk.Label(hdr, text="ONIX HUB", fg="#60a5fa", bg="#121722", font=("Segoe UI", 14, "bold")).pack(side="left")
    lbl_info = tk.Label(hdr, text="Carregando...", fg="#34d399", bg="#121722", font=("Consolas", 9, "bold"))
    lbl_info.pack(side="right")

    bar = tk.Frame(root, bg="#0a0d14", padx=14, pady=12)
    bar.pack(fill="x")

    out = scrolledtext.ScrolledText(
        root,
        bg="#0d121d",
        fg="#dbeafe",
        relief="flat",
        font=("Consolas", 9),
        wrap="word",
        state="disabled",
        padx=10,
        pady=10,
    )
    out.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def _log(txt: str) -> None:
        out.configure(state="normal")
        out.insert("end", txt.rstrip() + "\n\n")
        out.see("end")
        out.configure(state="disabled")

    def _rodar_exe(nome: str, caminho: Path, capturar: bool = True) -> None:
        if not caminho.is_file():
            _log(f"[AVISO] Executável não encontrado: {caminho}")
            return
        _log(f"▶ Executando {nome}...")

        def _w() -> None:
            try:
                if capturar:
                    proc = subprocess.run(
                        [str(caminho)],
                        capture_output=True,
                        cwd=str(BASE_DIR),
                        timeout=180,
                        check=False,
                        creationflags=0x08000000 if sys.platform == "win32" else 0,
                    )
                    saida = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
                    err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
                    res = saida or err or f"{nome} finalizado (rc={proc.returncode})."
                else:
                    subprocess.Popen([str(caminho)], cwd=str(BASE_DIR))
                    res = f"{nome} iniciado em segundo plano."
            except Exception as exc:
                res = f"Erro ao executar {nome}: {exc}"
            root.after(0, lambda: _log(res))

        threading.Thread(target=_w, daemon=True).start()

    acoes = [
        ("🚀 Abrir ONIX", BASE_DIR / "ONIX_standalone.exe", False),
        ("🌐 Célula P2P", BIN_DIR / "ONIX_Cell.exe", False),
        ("🛡️ Escudo FIM", BIN_DIR / "ONIX_Shield.exe", True),
        ("🧠 Treinar ONIX", BIN_DIR / "ONIX_Trainer.exe", True),
        ("🩺 Diagnóstico", BIN_DIR / "ONIX_Doctor.exe", True),
    ]
    for rotulo, arq, cap in acoes:
        tk.Button(
            bar,
            text=rotulo,
            command=lambda r=rotulo, a=arq, c=cap: _rodar_exe(r, a, c),
            bg="#182030",
            fg="#eef2f7",
            activebackground="#263147",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side="left", padx=(0, 8))

    def _tick() -> None:
        try:
            mem = _detectar_memoria_detalhes()
            agora, _ = obter_data_hora_certa()
            porta_st = "ATIVA (8765)" if _porta_ativa(8765) else "INATIVA"
            lbl_info.configure(
                text=f"Célula: {porta_st}  |  RAM: {mem.get('available_gb', 0)} GB livres ({mem.get('used_pct', 0)}%)  |  {agora.strftime('%H:%M:%S')}"
            )
        except Exception:
            pass
        root.after(5000, _tick)

    _tick()
    _log("ONIX Hub pronto. Selecione qualquer módulo acima para executar com 1 clique.")
    root.mainloop()
    return True


def self_test() -> bool:
    import tkinter  # noqa: F401
    return callable(abrir_hub)


def main() -> int:
    parser = argparse.ArgumentParser(description="Central de Controle & Eficiência da ONIX.")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("onix_hub self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    abrir_hub()
    return 0


if __name__ == "__main__":
    sys.exit(main())
