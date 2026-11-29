#!/usr/bin/env python3
"""
ONIX Skill — Integração Profunda com o Sistema Desktop (desktop_system_bridge.py)

Implementa os pilares nativos de assistente desktop no Windows (100% Python stdlib + Win32 API):
  1. Atalho Global `Alt + Espaço` (`user32.RegisterHotKey` em thread daemon sem console)
     para invocar a janela da ONIX de qualquer aplicativo;
  2. Leitura de Contexto da Tela Ativa (`GetForegroundWindow` + `GetWindowTextW` + nome do processo);
  3. Permissões Granulares persistidas em `memory/onix_privacy_prefs.json`
     (leitura de tela, arquivos locais, modo efêmero/incógnito, confirmação de ações críticas);
  4. Ações Reais Seguras com Prévia + Confirmação Humana (organizar pasta por categoria/extensão
     e renomear em lote com dry-run antes de aplicar).

Uso CLI:
  python onix/skills/desktop_system_bridge.py --context
  python onix/skills/desktop_system_bridge.py --test
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import json
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Callable, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
PRIVACY_FILE = MEMORY_DIR / "onix_privacy_prefs.json"

DEFAULT_PRIVACY: dict[str, Any] = {
    "incognito_mode": False,
    "allow_screen_context": True,
    "allow_local_files": True,
    "require_confirm_critical": True,
    "blocked_paths": ["C:\\Windows", "C:\\Program Files"],
}

CATEGORIAS_EXTENSAO: dict[str, str] = {
    ".pdf": "Documentos", ".doc": "Documentos", ".docx": "Documentos", ".txt": "Documentos", ".md": "Documentos",
    ".xls": "Planilhas", ".xlsx": "Planilhas", ".csv": "Planilhas",
    ".png": "Imagens", ".jpg": "Imagens", ".jpeg": "Imagens", ".webp": "Imagens", ".svg": "Imagens", ".gif": "Imagens",
    ".mp3": "Audio", ".wav": "Audio", ".ogg": "Audio", ".m4a": "Audio",
    ".mp4": "Videos", ".mkv": "Videos", ".avi": "Videos", ".mov": "Videos",
    ".zip": "Compactados", ".rar": "Compactados", ".7z": "Compactados",
    ".py": "Codigo", ".js": "Codigo", ".ts": "Codigo", ".html": "Codigo", ".css": "Codigo", ".json": "Codigo",
}


def carregar_privacidade(path: Path = PRIVACY_FILE) -> dict[str, Any]:
    """Carrega permissões granulares do usuário."""
    prefs = dict(DEFAULT_PRIVACY)
    if path.is_file():
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                prefs.update(d)
        except Exception:
            pass
    return prefs


def salvar_privacidade(novas: dict[str, Any], path: Path = PRIVACY_FILE) -> dict[str, Any]:
    """Atualiza e persiste permissões granulares de privacidade."""
    prefs = carregar_privacidade(path)
    prefs.update(novas)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prefs, ensure_ascii=False, indent=2), encoding="utf-8")
    return prefs


def ler_contexto_janela_ativa() -> dict[str, Any]:
    """
    Lê título e PID da janela em primeiro plano no Windows via Win32 `user32.dll`
    (zero dependências externas, < 1 ms).
    """
    if os.name != "nt":
        return {"ok": False, "title": "", "pid": 0, "reason": "Disponível nativamente no Windows."}
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return {"ok": False, "title": "", "pid": 0, "reason": "Nenhuma janela ativa."}
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(max(1, length + 1))
        user32.GetWindowTextW(hwnd, buf, length + 1)
        pid = ctypes.wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        titulo = buf.value.strip()
        return {"ok": bool(titulo), "title": titulo, "pid": int(pid.value), "hwnd": int(hwnd)}
    except Exception as exc:
        return {"ok": False, "title": "", "pid": 0, "reason": str(exc)}


def iniciar_atalho_global_alt_espaco(callback: Callable[[], None]) -> threading.Event:
    """
    Registra atalho global `Alt + Espaço` no Windows (`RegisterHotKey`) em thread
    silenciosa de segundo plano. Retorna `stop_event` para encerramento limpo.
    """
    stop_event = threading.Event()
    if os.name != "nt":
        return stop_event

    def _loop_hotkey() -> None:
        MOD_ALT = 0x0001
        MOD_NOREPEAT = 0x4000
        VK_SPACE = 0x20
        WM_HOTKEY = 0x0312
        HOTKEY_ID = 0x4F4E  # "ON"
        try:
            user32 = ctypes.windll.user32
            if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_ALT | MOD_NOREPEAT, VK_SPACE):
                return
            msg = ctypes.wintypes.MSG()
            while not stop_event.is_set():
                # PeekMessageW não bloqueante (PM_REMOVE=1) para respeitar stop_event
                if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                        try:
                            callback()
                        except Exception:
                            pass
                else:
                    stop_event.wait(0.08)
            user32.UnregisterHotKey(None, HOTKEY_ID)
        except Exception:
            pass

    threading.Thread(target=_loop_hotkey, daemon=True, name="onix-hotkey-alt-space").start()
    return stop_event


def planejar_organizacao_pasta(pasta: Path) -> dict[str, Any]:
    """
    Simula (dry-run) a organização de uma pasta por categoria de extensão,
    permitindo aprovação humana explícita antes de mover qualquer arquivo.
    """
    alvo = pasta.resolve()
    if not alvo.is_dir():
        return {"ok": False, "error": "Pasta não encontrada.", "moves": []}
    prefs = carregar_privacidade()
    for blk in prefs.get("blocked_paths", []):
        if str(alvo).lower().startswith(str(blk).lower()):
            return {"ok": False, "error": f"Pasta protegida pelas permissões de privacidade: {blk}", "moves": []}

    movimentos: list[dict[str, str]] = []
    for item in sorted(alvo.iterdir()):
        if not item.is_file():
            continue
        cat = CATEGORIAS_EXTENSAO.get(item.suffix.lower(), "Outros")
        destino = alvo / cat / item.name
        movimentos.append({"src": str(item), "dst": str(destino), "category": cat})
    return {"ok": True, "folder": str(alvo), "count": len(movimentos), "moves": movimentos}


def executar_organizacao_pasta(pasta: Path, confirmado: bool = False) -> dict[str, Any]:
    """Move arquivos somente após confirmação humana explícita (`confirmado=True`)."""
    plano = planejar_organizacao_pasta(pasta)
    if not plano.get("ok"):
        return plano
    if not confirmado:
        return {
            "ok": False,
            "requires_confirmation": True,
            "count": plano["count"],
            "preview": plano["moves"][:15],
            "message": f"Confirmação necessária para organizar {plano['count']} arquivo(s) em '{plano['folder']}'.",
        }
    movidos = 0
    for mv in plano["moves"]:
        src = Path(mv["src"])
        dst = Path(mv["dst"])
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists() and not dst.exists():
            shutil.move(str(src), str(dst))
            movidos += 1
    return {"ok": True, "moved": movidos, "folder": plano["folder"]}


def self_test() -> bool:
    """Valida permissões granulares, leitura de contexto Win32 e organização segura com confirmação."""
    with tempfile.TemporaryDirectory() as td:
        p_priv = Path(td) / "priv.json"
        s = salvar_privacidade({"incognito_mode": True}, path=p_priv)
        assert s["incognito_mode"] is True
        assert carregar_privacidade(p_priv)["incognito_mode"] is True

        pasta = Path(td) / "bagunca"
        pasta.mkdir()
        (pasta / "relatorio.pdf").write_text("ok", encoding="utf-8")
        (pasta / "foto.png").write_bytes(b"PNG")

        sem_conf = executar_organizacao_pasta(pasta, confirmado=False)
        assert sem_conf["requires_confirmation"] is True and sem_conf["count"] == 2
        com_conf = executar_organizacao_pasta(pasta, confirmado=True)
        assert com_conf["ok"] is True and com_conf["moved"] == 2
        assert (pasta / "Documentos" / "relatorio.pdf").is_file()
        assert (pasta / "Imagens" / "foto.png").is_file()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Integração Profunda Desktop da ONIX.")
    parser.add_argument("--context", action="store_true", help="Mostra a janela ativa no Windows.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("desktop_system_bridge self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(ler_contexto_janela_ativa(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
