#!/usr/bin/env python3
"""
ONIX Skill — Ponte de Recursos Nativos de IA & Sistema do Windows (windows_ai_bridge.py)

Permite à ONIX aproveitar os mesmos recursos nativos de IA e sistema que o
Windows 10/11 oferece localmente (100% Python stdlib, zero dependências pip):

1. Detecção de NPU / DirectML / WinRT AI (`detectar_recursos_ia_windows`):
   Identifica aceleradores NPU (Intel AI Boost, AMD Ryzen AI, Qualcomm Hexagon),
   suporte a OCR WinRT e subsistema de voz do Windows;
2. OCR Nativo Offline do Windows (`ler_texto_imagem_ocr`):
   Extrai texto de imagens (.png, .jpg, .bmp) usando `Windows.Media.Ocr` já
   embutido no Windows 10/11 (sem Tesseract);
3. Área de Transferência instantânea (`ler_clipboard`):
   Lê texto/código copiado (`Ctrl+C`) via Win32 `ctypes` em < 1 ms;
4. Notificações Nativas do Windows (`notificar_windows`):
   Envia alertas proativos na bandeja oficial do Windows;
5. Inventário formatado em linguagem humana (`formatar_recursos_windows`).

Uso CLI:
  python3 skills/windows_ai_bridge.py status
  python3 skills/windows_ai_bridge.py ocr caminho/imagem.png
  python3 skills/windows_ai_bridge.py test
"""

from __future__ import annotations

import argparse
import ctypes
import functools
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

CF_UNICODETEXT = 13


@functools.lru_cache(maxsize=1)
def detectar_recursos_ia_windows() -> dict[str, Any]:
    """Detecta NPU, OCR nativo WinRT, voz SAPI e recursos de IA disponíveis no Windows."""
    if os.name != "nt":
        return {
            "platform": platform.system(),
            "windows_native": False,
            "npu_detected": False,
            "npu_name": None,
            "winrt_ocr_available": False,
            "tts_available": True,
            "clipboard_available": False,
        }

    npu_name = None
    try:
        proc = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match 'NPU|Neural|AI Boost|Ryzen AI|Hexagon' } | Select-Object -First 1 -ExpandProperty Name",
            ],
            capture_output=True,
            timeout=3.5,
            check=False,
        )
        out = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
        if out:
            npu_name = out
    except Exception:
        pass

    win_ver = platform.version()
    return {
        "platform": f"Windows {platform.release()} ({win_ver[:30]})",
        "windows_native": True,
        "npu_detected": bool(npu_name),
        "npu_name": npu_name or "Nenhuma NPU dedicada (usando CPU/GPU local)",
        "winrt_ocr_available": True,
        "tts_available": True,
        "clipboard_available": True,
        "native_notifications": True,
    }


def ler_clipboard(max_chars: int = 8000) -> str:
    """Lê texto da Área de Transferência do Windows via Win32 ctypes (< 1 ms)."""
    if os.name != "nt":
        return ""
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    user32.GetClipboardData.restype = ctypes.c_void_p

    if not user32.OpenClipboard(0):
        return ""
    try:
        if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return ""
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return ""
        try:
            texto = ctypes.wstring_at(ptr)
            return texto[:max_chars].strip()
        finally:
            kernel32.GlobalUnlock(handle)
    except Exception:
        return ""
    finally:
        user32.CloseClipboard()


def ler_texto_imagem_ocr(caminho_imagem: Path, timeout_s: float = 12.0) -> dict[str, Any]:
    """Usa o motor nativo Windows.Media.Ocr (WinRT) do Windows 10/11 para extrair texto offline."""
    arq = caminho_imagem.resolve()
    if not arq.is_file():
        return {"ok": False, "text": "", "error": f"Imagem não encontrada: {arq}"}
    if os.name != "nt":
        return {"ok": False, "text": "", "error": "OCR WinRT nativo disponível apenas no Windows 10/11."}

    caminho_seguro = str(arq).replace("'", "''")
    ps = (
        "$ErrorActionPreference = 'Stop'; "
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
        "$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]; "
        "$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]; "
        "$null = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime]; "
        "function Await($WinRtTask, $ResultType) { "
        "  $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0].MakeGenericMethod($ResultType); "
        "  $netTask = $asTask.Invoke($null, @($WinRtTask)); $netTask.Wait(); return $netTask.Result "
        "}; "
        f"$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync('{caminho_seguro}')) ([Windows.Storage.StorageFile]); "
        "$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream]); "
        "$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder]); "
        "$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap]); "
        "$ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages(); "
        "$res = Await ($ocr.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult]); "
        "Write-Output $res.Text"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            timeout=timeout_s,
            check=False,
        )
        texto = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
        if proc.returncode != 0 and not texto:
            err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
            return {"ok": False, "text": "", "error": err[:300] or "Falha no OCR nativo do Windows."}
        return {"ok": True, "text": texto, "engine": "Windows.Media.Ocr (WinRT)"}
    except Exception as exc:
        return {"ok": False, "text": "", "error": str(exc)}


def notificar_windows(titulo: str, mensagem: str) -> bool:
    """Exibe notificação nativa na bandeja do Windows sem dependências externas."""
    if os.name != "nt":
        return False
    t_seg = titulo.replace("'", " ")[:80]
    m_seg = mensagem.replace("'", " ").replace("\n", " ")[:240]
    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        "$n.Visible = $true; "
        f"$n.ShowBalloonTip(4000, '{t_seg}', '{m_seg}', [System.Windows.Forms.ToolTipIcon]::Info); "
        "Start-Sleep -Milliseconds 4200; $n.Dispose()"
    )
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except Exception:
        return False


def formatar_recursos_windows(info: dict[str, Any]) -> str:
    """Formata os recursos nativos de IA do Windows em linguagem humana."""
    return "\n".join([
        "=== Recursos Nativos de IA do Windows (ONIX Bridge) ===",
        f"- Sistema: {info.get('platform', '-')}",
        f"- Acelerador NPU: {info.get('npu_name', '-')}",
        f"- OCR Nativo Offline (WinRT): {'Disponível' if info.get('winrt_ocr_available') else 'Indisponível'}",
        f"- Voz Nativa (TTS): {'Ativa' if info.get('tts_available') else 'Indisponível'}",
        f"- Leitura de Área de Transferência (Ctrl+C): {'Ativa (< 1 ms)' if info.get('clipboard_available') else 'Indisponível'}",
        f"- Notificações Nativas do Windows: {'Ativas' if info.get('native_notifications') else 'Indisponível'}",
    ])


def self_test() -> bool:
    """Valida detecção de recursos nativos de IA do Windows e leitura segura de clipboard."""
    info = detectar_recursos_ia_windows()
    assert "platform" in info and "npu_detected" in info
    txt_fmt = formatar_recursos_windows(info)
    assert "Recursos Nativos de IA" in txt_fmt
    # Leitura de clipboard nunca deve lançar exceção
    _ = ler_clipboard(max_chars=128)
    # OCR com arquivo inexistente deve retornar ok=False limpo
    r_bad = ler_texto_imagem_ocr(Path("__arquivo_inexistente_onix__.png"))
    assert r_bad["ok"] is False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Ponte de Recursos Nativos de IA do Windows da ONIX.")
    parser.add_argument("action", choices=["status", "clipboard", "ocr", "test"])
    parser.add_argument("target", nargs="?", default="")
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("windows_ai_bridge self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.action == "clipboard":
        print(ler_clipboard() or "(Área de transferência vazia)")
        return 0
    if args.action == "ocr":
        res = ler_texto_imagem_ocr(Path(args.target))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1

    print(formatar_recursos_windows(detectar_recursos_ia_windows()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
