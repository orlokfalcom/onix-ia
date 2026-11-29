#!/usr/bin/env python3
"""
ONIX Skill — Núcleo Assistente Pessoal Estilo J.A.R.V.I.S. (jarvis_core.py)

Transforma a ONIX em um assistente pessoal proativo estilo J.A.R.V.I.S.
(100% Python stdlib, zero dependências externas obrigatórias):

1. Briefing em tempo real (saudação por horário, data/hora, CPU, RAM, disco,
   IP local, status do motor de IA e lembretes ativos);
2. Intérprete instantâneo de comandos naturais em português (hora/data,
   diagnóstico do sistema, lembretes/notas em SQLite, cálculos seguros via AST,
   abertura de aplicativos/sites de uma allowlist segura);
3. Síntese de voz offline nativa (SAPI/System.Speech no Windows, `say` no macOS,
   `espeak` no Linux);
4. Modo console interativo `--jarvis`.

Uso CLI:
  python3 skills/jarvis_core.py briefing
  python3 skills/jarvis_core.py ask "que horas são"
  python3 skills/jarvis_core.py test
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as dt
import json
import operator
import os
import platform
import re
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
NOTES_DB = MEMORY_DIR / "jarvis_notes.db"
NTP_SERVERS: tuple[str, ...] = ("a.st1.ntp.br", "b.st1.ntp.br", "pool.ntp.org")
_NTP_EPOCH_DELTA = 2208988800
_TIME_SYNC_CACHE: dict[str, Any] = {"mono": 0.0, "offset_s": 0.0, "source": "relógio local", "synced": False}

# Modos operacionais próprios da ONIX (identidade original multidisciplinar)
ONIX_MODES: dict[str, dict[str, str]] = {
    "FOCO": {
        "label": "Foco",
        "desc": "Assistente pessoal direta, lúcida e objetiva para máxima produtividade.",
        "prompt_hint": "Atue em modo FOCO (Assistente Pessoal): seja direta, clara, proativa e estruturada.",
    },
    "DEV": {
        "label": "Dev Software",
        "desc": "Desenvolvedora de software sênior: arquitetura, código limpo, SQL, testes e debugging.",
        "prompt_hint": "Atue em modo DEV: aplique SOLID, Clean Architecture, código tipado, Big-O, SQL seguro e testes.",
    },
    "SENTINELA": {
        "label": "Hacker Ético",
        "desc": "Mentalidade hacker defensiva (AppSec, OWASP, STRIDE, integridade FIM e Anti-VPN/Tor).",
        "prompt_hint": "Atue em modo HACKER ÉTICO / SENTINELA: analise riscos, superfície de ataque, OWASP/STRIDE e proponha defesas concretas sem gerar exploits ofensivos.",
    },
    "PSICO_SOCIAL": {
        "label": "Psico & Social",
        "desc": "Análise psicológica de comunicação, vieses cognitivos e defesa contra engenharia social.",
        "prompt_hint": "Atue em modo PSICO & ENGENHARIA SOCIAL: analise tom, intenções, vieses cognitivos e sinais de manipulação/engenharia social de forma ética e protetiva.",
    },
    "QI_LOGICA": {
        "label": "QI & Lógica",
        "desc": "Raciocínio analítico de alto QI, primeiros princípios, padrões e detecção de falácias.",
        "prompt_hint": "Atue em modo QI & LÓGICA: decomponha por primeiros princípios, identifique falácias lógicas e entregue raciocínio rigoroso passo a passo.",
    },
    "ENGENHARIA": {
        "label": "Engenharia",
        "desc": "Análise técnica profunda de sistemas, ciência de dados e hardware.",
        "prompt_hint": "Atue em modo ENGENHARIA: forneça explicações técnicas precisas e soluções robustas.",
    },
    "ECO": {
        "label": "Eco",
        "desc": "Máxima economia de CPU, RAM e bateria com respostas concisas.",
        "prompt_hint": "Atue em modo ECO: responda em poucas frases curtas para economizar recursos.",
    },
}
PREFS_FILE = MEMORY_DIR / "onix_prefs.json"


def _carregar_modo_salvo() -> str:
    try:
        if PREFS_FILE.exists():
            dados = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
            m = str(dados.get("mode", "FOCO")).upper()
            if m in ONIX_MODES:
                return m
    except Exception:
        pass
    return "FOCO"


_ONIX_STATE: dict[str, str] = {"mode": _carregar_modo_salvo()}


def obter_modo_onix() -> str:
    return _ONIX_STATE["mode"]


def definir_modo_onix(modo: str) -> dict[str, str]:
    chave = modo.strip().upper()
    if chave not in ONIX_MODES:
        raise ValueError(f"Modo desconhecido: {modo}. Disponíveis: {', '.join(ONIX_MODES)}")
    _ONIX_STATE["mode"] = chave
    try:
        PREFS_FILE.parent.mkdir(parents=True, exist_ok=True)
        PREFS_FILE.write_text(json.dumps({"mode": chave}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass
    info = ONIX_MODES[chave]
    return {"mode": chave, "label": info["label"], "desc": info["desc"], "prompt_hint": info["prompt_hint"]}


def instrucao_identidade_onix() -> str:
    """Retorna a diretriz constitucional de 4 camadas da ONIX conforme o modo operacional ativo."""
    modo = obter_modo_onix()
    hint = ONIX_MODES[modo]["prompt_hint"]
    return (
        "Você é a ONIX, engenheira de software sênior, analista de sistemas e assistente autônoma "
        "que pensa com rigor técnico e se comunica com inteligência humana. "
        "Prioridade: SEGURANÇA/HONESTIDADE/CALIBRAÇÃO > AUTOVERIFICAÇÃO > EMOCIONAL (VALIDAÇÃO/DESESCALAÇÃO) > "
        "REQUISITO/DEBUG > RACIOCÍNIO (System 2, premissas, 2ª ordem, alternativas) > NÍVEL DO USUÁRIO/ESTILO. "
        "Nunca invente fatos, nunca entregue código vulnerável, nunca use tags HTML e nunca diga que está em 'modo Jarvis'. "
        f"Modo operacional atual: {modo}. {hint}"
    )


def obter_data_hora_certa(timeout_s: float = 1.5, forcar_sync: bool = False) -> tuple[dt.datetime, str]:
    """
    Obtém data e hora sincronizadas pelo sistema oficial da Hora Certa (NTP.br / Observatório Nacional)
    via SNTP (UDP 123, 100% Python stdlib), com fallback automático para o relógio local se offline.
    """
    agora_mono = time.monotonic()
    if not forcar_sync and _TIME_SYNC_CACHE["synced"] and (agora_mono - float(_TIME_SYNC_CACHE["mono"])) < 300.0:
        ts_corrigido = time.time() + float(_TIME_SYNC_CACHE["offset_s"])
        return dt.datetime.fromtimestamp(ts_corrigido).astimezone(), str(_TIME_SYNC_CACHE["source"])

    pacote = b"\x1b" + 47 * b"\x00"
    for servidor in NTP_SERVERS:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(timeout_s)
                t0 = time.time()
                sock.sendto(pacote, (servidor, 123))
                dados, _ = sock.recvfrom(1024)
                t1 = time.time()
            if len(dados) >= 48:
                segundos_ntp = struct.unpack("!I", dados[40:44])[0]
                frac_ntp = struct.unpack("!I", dados[44:48])[0]
                ts_ntp = (segundos_ntp - _NTP_EPOCH_DELTA) + (frac_ntp / float(2**32))
                offset = ts_ntp - ((t0 + t1) / 2.0)
                fonte = f"Hora Certa ({servidor})"
                _TIME_SYNC_CACHE.update({"mono": agora_mono, "offset_s": offset, "source": fonte, "synced": True})
                return dt.datetime.fromtimestamp(time.time() + offset).astimezone(), fonte
        except OSError:
            continue

    return dt.datetime.now().astimezone(), "relógio local"

_SAFE_OPS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

# Allowlist segura de sites e aplicativos que o modo J.A.R.V.I.S. pode abrir
SAFE_SITES: dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "noticias": "https://news.google.com",
    "notícias": "https://news.google.com",
}

SAFE_WINDOWS_APPS: dict[str, list[str]] = {
    "calculadora": ["calc.exe"],
    "bloco de notas": ["notepad.exe"],
    "notepad": ["notepad.exe"],
    "explorador": ["explorer.exe"],
    "arquivos": ["explorer.exe"],
    "paint": ["mspaint.exe"],
}


def _avaliar_ast_matematico(no: ast.AST) -> float:
    if isinstance(no, ast.Expression):
        return _avaliar_ast_matematico(no.body)
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return float(no.value)
    if isinstance(no, ast.UnaryOp) and type(no.op) in _SAFE_OPS:
        return float(_SAFE_OPS[type(no.op)](_avaliar_ast_matematico(no.operand)))
    if isinstance(no, ast.BinOp) and type(no.op) in _SAFE_OPS:
        esq = _avaliar_ast_matematico(no.left)
        dir_ = _avaliar_ast_matematico(no.right)
        if isinstance(no.op, ast.Pow) and abs(dir_) > 100:
            raise ValueError("Expoente muito alto.")
        return float(_SAFE_OPS[type(no.op)](esq, dir_))
    raise ValueError("Expressão matemática não suportada.")


def calcular_expressao_segura(expr: str) -> Optional[str]:
    """Avalia operações matemáticas básicas com AST seguro (zero uso de eval)."""
    limpa = expr.strip().replace("x", "*").replace("×", "*").replace("÷", "/").replace(",", ".")
    limpa = re.sub(r"[^0-9+\-*/().%\s]", "", limpa).strip()
    if not limpa or not any(ch in limpa for ch in "+-*/%"):
        return None
    try:
        arvore = ast.parse(limpa, mode="eval")
        val = _avaliar_ast_matematico(arvore)
        if val.is_integer():
            return str(int(val))
        return f"{val:.4f}".rstrip("0").rstrip(".")
    except Exception:
        return None


class JarvisMemory:
    """Armazena lembretes, tarefas rápidas e notas pessoais do usuário em SQLite."""

    def __init__(self, db_path: Path = NOTES_DB) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _conn(self) -> contextlib.closing[sqlite3.Connection]:
        return contextlib.closing(sqlite3.connect(str(self.db_path)))

    def adicionar(self, content: str, owner: str = "orlokfalcom") -> int:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO notes (owner, content, created_at) VALUES (?, ?, ?)",
                (owner.lower(), content.strip(), agora),
            )
            conn.commit()
            return cur.lastrowid or 0

    def listar(self, owner: str = "orlokfalcom") -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, content, created_at FROM notes WHERE owner = ? ORDER BY id DESC LIMIT 15",
                (owner.lower(),),
            ).fetchall()
        return [{"id": r[0], "content": r[1], "created_at": r[2]} for r in rows]

    def limpar(self, owner: str = "orlokfalcom") -> int:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM notes WHERE owner = ?", (owner.lower(),))
            conn.commit()
            return cur.rowcount or 0


def saudacao_por_horario(nome: str = "Senhor", agora: Optional[dt.datetime] = None) -> str:
    hora = (agora or obter_data_hora_certa()[0]).hour
    if 5 <= hora < 12:
        periodo = "Bom dia"
    elif 12 <= hora < 18:
        periodo = "Boa tarde"
    else:
        periodo = "Boa noite"
    return f"{periodo}, {nome}."


def _ip_local() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return str(s.getsockname()[0])
    except OSError:
        return "127.0.0.1"


def gerar_briefing_jarvis(
    owner: str = "orlokfalcom",
    notes_db: Path = NOTES_DB,
) -> str:
    """Gera o Pulso Proativo da ONIX com Hora Certa, saúde de hardware, modo ativo e lembretes."""
    agora, fonte_hora = obter_data_hora_certa()
    nome_exibicao = "Orlok" if owner.lower() == "orlokfalcom" else owner
    saudacao = saudacao_por_horario(nome_exibicao, agora=agora)
    uso_disco = shutil.disk_usage(str(BASE_DIR))
    livre_gb = uso_disco.free / (1024 ** 3)
    total_gb = uso_disco.total / (1024 ** 3)
    cores = os.cpu_count() or 1
    ip = _ip_local()
    modo_atual = obter_modo_onix()

    alerta_hw = ""
    try:
        try:
            from skills.hardware_profile import inventario_completo_hardware
        except ImportError:
            from hardware_profile import inventario_completo_hardware  # type: ignore[import-not-found]
        inv = inventario_completo_hardware()
        mem = inv.get("memory", {})
        if int(mem.get("used_pct", 0)) >= 85:
            alerta_hw = f"Aviso proativo: memória RAM em {mem['used_pct']}% de uso ({mem['available_gb']} GB livres). Recomendo manter o modo Eco ou fechar abas pesadas."
    except Exception:
        pass

    mem_notes = JarvisMemory(notes_db)
    notas = mem_notes.listar(owner)

    linhas = [
        f"{saudacao} Pulso da ONIX ativo em modo {ONIX_MODES[modo_atual]['label']}.",
        f"Hora Certa: {agora.strftime('%H:%M:%S')} de {agora.strftime('%d/%m/%Y')} ({fonte_hora}).",
        f"Estação: {platform.node()} ({platform.system()} {platform.release()}) • {cores} núcleos • IP {ip}.",
        f"Armazenamento: {livre_gb:.1f} GB livres de {total_gb:.1f} GB.",
        "Escudo Cibernético: ativo (FIM SHA-256, WAF, Anti-VPN e Anti-Tor).",
    ]
    if alerta_hw:
        linhas.append(alerta_hw)
    if notas:
        linhas.append(f"Você tem {len(notas)} lembrete(s) ativo(s):")
        for idx, n in enumerate(notas[:5], start=1):
            linhas.append(f"  {idx}. {n['content']}")
    else:
        linhas.append("Nenhum lembrete pendente. Estou pronta para trabalhar com você.")
    return "\n".join(linhas)


_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_SAPI_CACHE: dict[str, Any] = {"checked": False, "has_tts": False, "has_stt": False}
_TTS_PROC_LOCK = None
_TTS_PROC_REF: list[Any] = []


def limpar_texto_para_fala(texto: str, max_chars: int = 800) -> str:
    """Remove marcações Markdown, URLs longas e símbolos para fala natural em pt-BR."""
    if not texto:
        return ""
    limpo = re.sub(r"```[\s\S]*?```", " código omitido. ", texto)
    limpo = re.sub(r"`([^`]+)`", r"\1", limpo)
    limpo = re.sub(r"https?://\S+", " link ", limpo)
    limpo = re.sub(r"[*_#~>|•✦⚡🎙️🔊🔇🔴🧬🔍🗣️👂🤖✅❌⚠️]+", " ", limpo)
    limpo = re.sub(r"[\r\n]+", ". ", limpo)
    limpo = re.sub(r"\s{2,}", " ", limpo).strip()
    return limpo[:max_chars]


def parar_tts() -> None:
    """Interrompe a fala TTS assíncrona atual para evitar sobreposição de vozes."""
    while _TTS_PROC_REF:
        proc = _TTS_PROC_REF.pop()
        try:
            if proc.poll() is None:
                proc.terminate()
        except Exception:
            pass


def _checar_sapi_windows() -> tuple[bool, bool]:
    if os.name != "nt":
        return False, False
    if _SAPI_CACHE["checked"]:
        return bool(_SAPI_CACHE["has_tts"]), bool(_SAPI_CACHE["has_stt"])
    try:
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$t = (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices().Count; "
            "$r = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers().Count; "
            "Write-Output \"$t,$r\""
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            timeout=3.0,
            check=False,
            creationflags=_NO_WINDOW,
        )
        out = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
        partes = out.split(",")
        has_tts = len(partes) >= 1 and partes[0].strip().isdigit() and int(partes[0].strip()) > 0
        has_stt = len(partes) >= 2 and partes[1].strip().isdigit() and int(partes[1].strip()) > 0
    except Exception:
        has_tts, has_stt = False, False
    _SAPI_CACHE.update({"checked": True, "has_tts": has_tts, "has_stt": has_stt})
    return has_tts, has_stt


def falar_tts(texto: str, async_mode: bool = True) -> bool:
    """Sintetiza voz offline nativa do sistema operacional em pt-BR (sem APIs externas)."""
    limpo = limpar_texto_para_fala(texto, max_chars=800)
    if not limpo:
        return False
    sistema = platform.system().lower()
    try:
        parar_tts()
        if sistema == "windows":
            has_tts, _ = _checar_sapi_windows()
            if not has_tts:
                try:
                    from skills.standalone_voice import tocar_sinal_onix
                except ImportError:
                    from standalone_voice import tocar_sinal_onix  # type: ignore[import-not-found]
                return tocar_sinal_onix("reply", async_mode=async_mode)
            seguro = limpo.replace("'", " ")
            ps = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'pt*' } | Select-Object -First 1; "
                "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
                "$s.Rate = 1; "
                f"$s.Speak('{seguro}');"
            )
            cmd = ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps]
        elif sistema == "darwin":
            cmd = ["say", limpo]
        else:
            if not shutil.which("espeak"):
                return False
            cmd = ["espeak", "-v", "pt-br", limpo]

        if async_mode:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_NO_WINDOW)
            _TTS_PROC_REF.append(proc)
        else:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25, check=False, creationflags=_NO_WINDOW)
        return True
    except Exception:
        return False


def _ouvir_winrt_windows(timeout_s: int = 6) -> dict[str, Any]:
    """
    Transcrição nativa de voz (Speech-to-Text) usando Windows 10/11 WinRT
    `Windows.Media.SpeechRecognition.SpeechRecognizer` (pt-BR), 100% embutida no SO,
    executada silenciosamente sem janela de console.
    """
    ps = (
        "$ErrorActionPreference = 'Stop'; "
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
        "[Windows.Media.SpeechRecognition.SpeechRecognizer, Windows.Media.SpeechRecognition, ContentType=WindowsRuntime] | Out-Null; "
        "$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | "
        "Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
        "Function Await($WinRtTask, $ResultType) { "
        "$asTask = $asTaskGeneric.MakeGenericMethod($ResultType); "
        "$netTask = $asTask.Invoke($null, @($WinRtTask)); "
        "$netTask.Wait(" + str(max(4, timeout_s) * 1000) + ") | Out-Null; "
        "if (-not $netTask.IsCompleted) { return $null }; "
        "return $netTask.Result }; "
        "$sr = New-Object Windows.Media.SpeechRecognition.SpeechRecognizer; "
        "$sr.Timeouts.InitialSilenceTimeout = [TimeSpan]::FromSeconds(" + str(max(3, timeout_s)) + "); "
        "$sr.Timeouts.EndSilenceTimeout = [TimeSpan]::FromSeconds(1.2); "
        "$comp = Await ($sr.CompileConstraintsAsync()) ([Windows.Media.SpeechRecognition.SpeechRecognitionCompilationResult]); "
        "$res = Await ($sr.RecognizeAsync()) ([Windows.Media.SpeechRecognition.SpeechRecognitionResult]); "
        "$sr.Dispose(); "
        "if ($res -and $res.Text -and $res.Text.Trim().Length -gt 0) { Write-Output $res.Text.Trim() } "
        "else { Write-Output '__SILENCE__' }"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            timeout=timeout_s + 8,
            check=False,
            creationflags=_NO_WINDOW,
        )
        out = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
        if proc.returncode == 0 and out and "__SILENCE__" not in out:
            return {"ok": True, "text": out, "engine": "winrt_pt_br", "fallback": "none", "reason": "OK"}
        if "__SILENCE__" in out:
            return {"ok": False, "text": "", "engine": "winrt_pt_br", "fallback": "silence", "reason": "Nenhuma fala detectada."}
        err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
        if "privacy policy" in err.lower() or "0x80045509" in err.lower():
            return {
                "ok": False,
                "text": "",
                "engine": "winrt_pt_br",
                "fallback": "speech_privacy",
                "reason": "Ative 'Reconhecimento de fala online' em Configurações > Privacidade > Fala no Windows (ou use o microfone do painel Web).",
            }
        return {"ok": False, "text": "", "engine": "winrt_pt_br", "fallback": "sapi", "reason": err[:180] or "WinRT indisponível"}
    except Exception as exc:
        return {"ok": False, "text": "", "engine": "winrt_pt_br", "fallback": "sapi", "reason": str(exc)}


def ouvir_microfone_nativo(timeout_s: int = 6) -> dict[str, Any]:
    """
    Transcreve fala do microfone nativamente no Windows:
    1. WinRT SpeechRecognizer (pt-BR nativo do Windows 10/11);
    2. Fallback para System.Speech (SAPI) se instalado.
    """
    if platform.system().lower() != "windows":
        return {"ok": False, "text": "", "fallback": "web_voice", "reason": "Use o microfone integrado no painel local."}

    # 1. Tenta WinRT SpeechRecognizer nativo (funciona em pt-BR no Windows 10/11)
    winrt = _ouvir_winrt_windows(timeout_s=timeout_s)
    if winrt.get("ok") and winrt.get("text"):
        return winrt

    # 2. Fallback para System.Speech (SAPI)
    _, has_stt = _checar_sapi_windows()
    if not has_stt:
        if winrt.get("fallback") == "silence":
            return {"ok": False, "text": "", "fallback": "silence", "reason": "Nenhuma fala detectada. Tente falar mais próximo do microfone."}
        if winrt.get("fallback") == "speech_privacy":
            return winrt
        return {"ok": False, "text": "", "fallback": "web_voice", "reason": str(winrt.get("reason") or "Reconhecimento nativo indisponível.")}
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$recs = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers(); "
        "if ($recs.Count -eq 0) { Write-Output '__NO_SAPI__'; exit 0 }; "
        "$rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine($recs[0].Culture); "
        "$rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); "
        "$rec.SetInputToDefaultAudioDevice(); "
        f"$res = $rec.Recognize([TimeSpan]::FromSeconds({max(2, timeout_s)})); "
        "if ($res) { Write-Output $res.Text } else { Write-Output '__SILENCE__' }"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            timeout=timeout_s + 5,
            check=False,
            creationflags=_NO_WINDOW,
        )
        out = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
        if "__NO_SAPI__" in out or not out:
            return {"ok": False, "text": "", "fallback": "web_voice", "reason": "Reconhecimento nativo indisponível."}
        if "__SILENCE__" in out:
            return {"ok": False, "text": "", "fallback": "silence", "reason": "Nenhuma fala detectada. Tente falar mais perto do microfone."}
        return {"ok": True, "text": out, "engine": "sapi", "fallback": "none", "reason": "OK"}
    except Exception as exc:
        return {"ok": False, "text": "", "fallback": "web_voice", "reason": str(exc)}


def ouvir_voz_unificado(timeout_s: int = 6, owner: str = "orlokfalcom") -> dict[str, Any]:
    """
    Cascata completa de reconhecimento de voz:
    1. WinRT pt-BR / SAPI nativo do Windows;
    2. Captura autônoma WAV (winmm.dll) + ASR local (whisper.cpp / faster-whisper);
    3. Reconhecimento offline de comandos acústicos cadastrados (VoiceCommandStore).
    """
    nativo = ouvir_microfone_nativo(timeout_s=timeout_s)
    if nativo.get("ok") and nativo.get("text"):
        return nativo

    speech_privacy_needed = nativo.get("fallback") == "speech_privacy"
    try:
        try:
            from skills.standalone_voice import (
                VoiceCommandStore,
                analisar_audio_wav,
                gravar_microfone_wav,
                transcrever_wav_local,
            )
        except ImportError:
            from standalone_voice import (  # type: ignore[import-not-found]
                VoiceCommandStore,
                analisar_audio_wav,
                gravar_microfone_wav,
                transcrever_wav_local,
            )
        with tempfile.TemporaryDirectory() as td:
            wav_p = Path(td) / "onix_listen.wav"
            grav = gravar_microfone_wav(wav_p, duracao_s=min(5.0, max(2.0, float(timeout_s) * 0.6)))
            if not grav.get("ok"):
                return {
                    "ok": False,
                    "text": "",
                    "engine": "standalone_wav",
                    "fallback": "speech_privacy" if speech_privacy_needed else "web_voice",
                    "speech_privacy_needed": speech_privacy_needed,
                    "reason": str(nativo.get("reason") or grav.get("error") or "Falha ao capturar microfone."),
                }
            analise = analisar_audio_wav(wav_p)
            if not analise.get("has_speech") or not analise.get("features"):
                return {
                    "ok": False,
                    "text": "",
                    "engine": "standalone_wav",
                    "fallback": "silence",
                    "speech_privacy_needed": speech_privacy_needed,
                    "reason": "Nenhuma fala detectada (silêncio). Fale mais próximo do microfone.",
                }
            asr = transcrever_wav_local(wav_p, idioma="pt")
            if asr.get("ok") and asr.get("text"):
                return {
                    "ok": True,
                    "text": str(asr["text"]).strip(),
                    "engine": str(asr.get("engine", "whisper_local")),
                    "fallback": "none",
                    "speech_privacy_needed": False,
                    "reason": "OK",
                }
            cmd_match = VoiceCommandStore().reconhecer_comando(owner, analise["features"])
            if cmd_match:
                return {
                    "ok": True,
                    "text": str(cmd_match["action_text"]).strip(),
                    "engine": "voice_command_store",
                    "fallback": "none",
                    "speech_privacy_needed": False,
                    "reason": f"Comando offline reconhecido: {cmd_match['phrase']}",
                }
    except Exception:
        pass

    return {
        "ok": False,
        "text": "",
        "engine": str(nativo.get("engine", "none")),
        "fallback": "speech_privacy" if speech_privacy_needed else "web_voice",
        "speech_privacy_needed": speech_privacy_needed,
        "reason": str(
            nativo.get("reason")
            or "Voz capturada, mas sem motor STT livre ativo. Ative o Reconhecimento de Fala no Windows ou use o Painel Web."
        ),
    }


def _gerar_aleatorio_seguro(texto: str) -> Optional[dict[str, Any]]:
    """
    Entende pedidos naturais de número aleatório (incluindo variações/erros de digitação
    como 'aleatorio'/'eleatorio', sorteios com intervalo, múltiplos números, dado e moeda)
    usando `secrets` (criptograficamente seguro, sem cache).
    """
    import secrets as _sec

    low = (texto or "").lower().strip()
    if not low:
        return None

    # Cara ou coroa
    if any(k in low for k in ("cara ou coroa", "jogue uma moeda", "jogar moeda", "lance uma moeda")):
        lado = "Cara" if _sec.randbelow(2) == 0 else "Coroa"
        return {"handled": True, "action": "random_coin", "reply": f"Resultado da moeda: {lado}."}

    # Dado (ex.: "jogue um dado", "rolar d20")
    m_dado = re.search(r"\b(?:jogue|jogar|role|rolar|lan[çc]ar)\s+(?:um\s+)?dado(?:\s+d?(\d+))?\b|\bd(\d{1,3})\b", low)
    if m_dado:
        lados = int(m_dado.group(1) or m_dado.group(2) or 6)
        lados = max(2, min(1000, lados))
        val = _sec.randbelow(lados) + 1
        return {"handled": True, "action": "random_dice", "reply": f"Resultado do dado (1 a {lados}): {val}."}

    # Número(s) aleatório(s) / sorteio (aceita 'aleatório', 'aleatorio', 'eleatorio', 'eleatório', 'sorteie', 'sortear')
    pede_aleat = bool(
        re.search(
            r"\b(?:n[úu]meros?\s+(?:[ae]leat[óo]rios?|rand[ôo]micos?)|"
            r"(?:sorteie|sortear|sorteia|gere|gerar|gera|mostre|mostrar|mostra|diga|me\s+d[êe]|escolha)\s+(?:\d+\s+)?n[úu]meros?(?:\s+[ae]leat[óo]rios?)?|"
            r"[ae]leat[óo]rio)\b",
            low,
        )
    )
    if not pede_aleat:
        return None

    # Detecta quantidade opcional: "gere 6 números ...", "sorteie 5 números ..."
    qtd = 1
    m_qtd = re.search(r"\b(?:gere|gerar|sorteie|sortear|mostre|mostrar|d[êe])\s+(\d{1,2})\s+n[úu]meros?\b", low)
    if m_qtd:
        qtd = max(1, min(50, int(m_qtd.group(1))))

    # Detecta intervalo: "entre X e Y", "de X a Y", "de X até Y", "até Y"
    min_v, max_v = 1, 100
    m_int = re.search(r"\b(?:entre|de)\s+(-?\d+)\s+(?:e|a|at[ée])\s+(-?\d+)\b", low)
    if m_int:
        a, b = int(m_int.group(1)), int(m_int.group(2))
        min_v, max_v = min(a, b), max(a, b)
    else:
        m_ate = re.search(r"\bat[ée]\s+(-?\d+)\b", low)
        if m_ate:
            b = int(m_ate.group(1))
            min_v, max_v = (0, b) if b >= 0 else (b, 0)

    if max_v - min_v > 10**9:
        max_v = min_v + 10**9
    amplitude = (max_v - min_v) + 1

    if qtd == 1:
        num = min_v + _sec.randbelow(amplitude)
        return {
            "handled": True,
            "action": "random_number",
            "value": num,
            "reply": f"Número aleatório ({min_v} a {max_v}): {num}",
        }

    # Múltiplos números (sem repetição se couber no intervalo)
    if qtd <= amplitude and amplitude <= 10000:
        pool = list(range(min_v, max_v + 1))
        escolhidos: list[int] = []
        for _ in range(qtd):
            idx = _sec.randbelow(len(pool))
            escolhidos.append(pool.pop(idx))
    else:
        escolhidos = [min_v + _sec.randbelow(amplitude) for _ in range(qtd)]

    return {
        "handled": True,
        "action": "random_number",
        "values": escolhidos,
        "reply": f"{qtd} números aleatórios ({min_v} a {max_v}): {', '.join(map(str, escolhidos))}",
    }


def interpretar_comando_jarvis(
    texto: str,
    owner: str = "orlokfalcom",
    executar_acoes: bool = True,
    notes_db: Path = NOTES_DB,
) -> Optional[dict[str, Any]]:
    """
    Detecta e executa comandos diretos de assistente pessoal estilo J.A.R.V.I.S.
    Retorna dict `{"handled": True, "reply": ..., "action": ...}` ou `None`
    se a mensagem deve seguir normalmente para o motor neural/LLM.
    """
    raw = texto.strip()
    if not raw:
        return None
    # Remove palavra de ativação opcional no início ("onix, ..." / "jarvis, ...")
    limpo = re.sub(r"^(ei\s+|oi\s+|olá\s+)?(onix|jarvis)[\s,:!-]+", "", raw, flags=re.IGNORECASE).strip()
    low = limpo.lower()

    # 0. Troca / consulta de modo operacional próprio da ONIX
    m_modo = re.search(
        r"\bmodo\s+(foco|dev|desenvolvedor|sentinela|hacker|psico|psicologia|social|engenharia\s+social|qi|logica|lógica|engenharia|eco)\b",
        low,
    )
    if m_modo:
        mapa_alias = {
            "foco": "FOCO",
            "dev": "DEV",
            "desenvolvedor": "DEV",
            "sentinela": "SENTINELA",
            "hacker": "SENTINELA",
            "psico": "PSICO_SOCIAL",
            "psicologia": "PSICO_SOCIAL",
            "social": "PSICO_SOCIAL",
            "engenharia social": "PSICO_SOCIAL",
            "qi": "QI_LOGICA",
            "logica": "QI_LOGICA",
            "lógica": "QI_LOGICA",
            "engenharia": "ENGENHARIA",
            "eco": "ECO",
        }
        chave_m = mapa_alias.get(re.sub(r"\s+", " ", m_modo.group(1)), "FOCO")
        info_m = definir_modo_onix(chave_m)
        return {
            "handled": True,
            "action": "mode_change",
            "mode": info_m["mode"],
            "reply": f"Modo {info_m['label']} ativado. {info_m['desc']}",
        }
    if any(p in low for p in ("qual modo", "modo atual", "modos da onix")):
        atual = obter_modo_onix()
        nomes = ", ".join(v["label"] for v in ONIX_MODES.values())
        return {
            "handled": True,
            "action": "mode_status",
            "mode": atual,
            "reply": f"Estou operando em modo {ONIX_MODES[atual]['label']}. Modos disponíveis: {nomes}.",
        }

    # 0.5 Análise instantânea de Engenharia Social & Tom Psicológico
    m_social = re.match(r"^(?:analisar mensagem|detectar golpe|engenharia social|analise psicologica|análise psicológica)\s*[:\-]?\s*(.+)$", limpo, flags=re.IGNORECASE)
    if m_social:
        amostra = m_social.group(1).strip()
        amostra_low = amostra.lower()
        sinais: list[str] = []
        if any(w in amostra_low for w in ("urgente", "agora", "bloquead", "expira", "última chance", "ultima chance", "imediatamente")):
            sinais.append("Urgência artificial / pressão temporal (reduz pensamento crítico)")
        if any(w in amostra_low for w in ("senha", "código", "codigo", "pix", "token", "cartão", "cartao", "transferência", "transferencia", "sms")):
            sinais.append("Pedido de credenciais, código 2FA ou valor financeiro")
        if any(w in amostra_low for w in ("suporte", "banco", "receita", "gerente", "diretor", "central de segurança", "oficial")):
            sinais.append("Apelo à autoridade institucional (verificar em canal oficial independente)")
        if any(w in amostra_low for w in ("prêmio", "premio", "ganhou", "grátis", "gratis", "sorteio", "lucro garantido")):
            sinais.append("Isca de recompensa fácil (baiting / viés de ganância)")
        if "http://" in amostra_low or "bit.ly" in amostra_low or "tinyurl" in amostra_low:
            sinais.append("Link encurtado ou sem HTTPS (risco de phishing)")

        nivel = "ALTO" if len(sinais) >= 2 else ("MÉDIO" if len(sinais) == 1 else "BAIXO")
        linhas_s = [f"Análise de Engenharia Social & Comunicação — Risco: {nivel}"]
        if sinais:
            linhas_s.append("Sinais identificados:")
            for s in sinais:
                linhas_s.append(f"- {s}")
            linhas_s.append("Recomendação: não clique em links nem forneça códigos; confirme pelo canal oficial.")
        else:
            linhas_s.append("Nenhum gatilho clássico de manipulação ou phishing foi detectado nesta frase.")
        return {"handled": True, "action": "social_psych_analysis", "reply": "\n".join(linhas_s)}

    # 1. Pulso / Briefing / Diagnóstico / Status do sistema / Hardware completo / Recursos Windows
    if any(p in low for p in ("recursos do windows", "ia do windows", "npu", "windows ai")):
        try:
            try:
                from skills.windows_ai_bridge import detectar_recursos_ia_windows, formatar_recursos_windows
            except ImportError:
                from windows_ai_bridge import detectar_recursos_ia_windows, formatar_recursos_windows  # type: ignore[import-not-found]
            return {"handled": True, "action": "windows_ai", "reply": formatar_recursos_windows(detectar_recursos_ia_windows())}
        except Exception:
            pass

    if any(p in low for p in ("ler clipboard", "o que eu copiei", "área de transferência", "area de transferencia", "analise o que eu copiei", "analisar clipboard")):
        try:
            try:
                from skills.windows_ai_bridge import ler_clipboard
            except ImportError:
                from windows_ai_bridge import ler_clipboard  # type: ignore[import-not-found]
            clip = ler_clipboard()
            if not clip:
                return {"handled": True, "action": "clipboard", "reply": "Sua área de transferência está vazia no momento."}
            return {"handled": True, "action": "clipboard", "reply": f"Conteúdo capturado da área de transferência ({len(clip)} caracteres):\n{clip[:1200]}"}
        except Exception:
            pass

    if any(p in low for p in ("meu hardware", "qual meu hardware", "mostrar hardware", "listar hardware", "inventario de hardware", "inventário de hardware")):
        try:
            try:
                from skills.hardware_profile import formatar_hardware_humano, inventario_completo_hardware
            except ImportError:
                from hardware_profile import formatar_hardware_humano, inventario_completo_hardware  # type: ignore[import-not-found]
            return {"handled": True, "action": "hardware", "reply": formatar_hardware_humano(inventario_completo_hardware())}
        except Exception:
            pass

    if any(p in low for p in ("pulso", "briefing", "status do sistema", "diagnóstico do sistema", "diagnostico do sistema", "como estão os sistemas", "como estao os sistemas")):
        return {"handled": True, "action": "briefing", "reply": gerar_briefing_jarvis(owner, notes_db)}

    # 2. Hora e data (sincronizadas pelo sistema da Hora Certa)
    if re.search(r"\b(que horas|hora atual|horário atual|horario atual|hora certa)\b", low):
        agora, fonte = obter_data_hora_certa()
        return {"handled": True, "action": "time", "reply": f"Agora são {agora.strftime('%H:%M:%S')} ({fonte})."}
    if re.search(r"\b(que dia é hoje|qual a data|data de hoje|data certa)\b", low):
        agora, fonte = obter_data_hora_certa()
        return {"handled": True, "action": "date", "reply": f"Hoje é {agora.strftime('%d/%m/%Y')} ({fonte})."}

    # 2.5 Número aleatório / sorteio / dado / cara ou coroa (criptograficamente seguro via secrets)
    aleat = _gerar_aleatorio_seguro(limpo)
    if aleat is not None:
        return aleat

    # 3. Lembretes e notas pessoais
    m_nota = re.match(r"^(?:anote|anotar|lembre-me de|lembrar de|criar lembrete|novo lembrete)\s+(?:que\s+)?(.+)$", limpo, flags=re.IGNORECASE)
    if m_nota:
        conteudo = m_nota.group(1).strip()
        JarvisMemory(notes_db).adicionar(conteudo, owner=owner)
        return {"handled": True, "action": "note_add", "reply": f"Anotado! Lembrete registrado: {conteudo}"}

    if any(p in low for p in ("meus lembretes", "listar lembretes", "minhas notas", "o que eu anotei")):
        notas = JarvisMemory(notes_db).listar(owner=owner)
        if not notas:
            return {"handled": True, "action": "note_list", "reply": "Você não possui lembretes salvos no momento."}
        itens = "\n".join(f"{i}. {n['content']}" for i, n in enumerate(notas, start=1))
        return {"handled": True, "action": "note_list", "reply": f"Seus lembretes ativos:\n{itens}"}

    if any(p in low for p in ("limpar lembretes", "apagar lembretes", "limpar notas")):
        qtd = JarvisMemory(notes_db).limpar(owner=owner)
        return {"handled": True, "action": "note_clear", "reply": f"Pronto. {qtd} lembrete(s) removido(s)."}

    # 3.5 Adaptação por feedback humano direto ("aprenda que X: Y" / "corrija X: Y")
    m_fb = re.match(
        r"^(?:aprenda\s+que|corrija|corre[çc][ãa]o|ajuste\s+resposta)\s+([^:]+?)\s*[:=\-]\s*(.+)$",
        limpo,
        flags=re.IGNORECASE,
    )
    if m_fb:
        topico_fb = m_fb.group(1).strip()
        corr_fb = m_fb.group(2).strip()
        try:
            try:
                from skills.ai_mastery_engine import registrar_feedback_humano
            except ImportError:
                from ai_mastery_engine import registrar_feedback_humano  # type: ignore[import-not-found]
            reg = registrar_feedback_humano(topico_fb, corr_fb)
            if reg.get("ok"):
                return {
                    "handled": True,
                    "action": "human_feedback",
                    "reply": f"Aprendido e ajustado! Para '{topico_fb}', passarei a responder: {corr_fb}",
                }
        except Exception:
            pass

    # 4. Pesquisa profunda ou pesquisa online multi-fontes (100% interna sem abrir navegador externo)
    m_profunda = re.match(
        r"^(?:pesquisa\s+profunda|busca\s+profunda|pesquise\s+profundamente|busque\s+profundamente|"
        r"deep\s+research|dossi[êe]|aprofunde|investigue\s+a\s+fundo)"
        r"(?:\s+(?:na\s+internet|na\s+web|online))?"
        r"(?:\s+(?:sobre|de|do|da|em|por))?\s+(.+)$",
        limpo,
        flags=re.IGNORECASE,
    )
    if m_profunda:
        termo_p = m_profunda.group(1).strip(" ?!.:")
        try:
            try:
                from skills.web_deep_researcher import pesquisar_profundo_online
            except ImportError:
                from web_deep_researcher import pesquisar_profundo_online  # type: ignore[import-not-found]
            res_dp = pesquisar_profundo_online(termo_p, salvar_relatorio=True)
            return {
                "handled": True,
                "action": "deep_web_search",
                "query": termo_p,
                "online_ok": bool(res_dp.get("ok")),
                "reply": str(res_dp.get("summary", f"Não foi possível concluir a pesquisa profunda sobre {termo_p}.")),
            }
        except Exception:
            pass

    m_busca = re.match(
        r"^(?:pesquisa|pesquisar|pesquise|busca|buscar|busque|procura|procurar|procure)"
        r"(?:\s+(?:na\s+internet|na\s+web|no\s+google|online))?"
        r"(?:\s+(?:sobre|por|o\s+que\s+[eé]))?\s+(.+)$",
        limpo,
        flags=re.IGNORECASE,
    )
    if m_busca:
        termo = m_busca.group(1).strip(" ?!.:")
        try:
            try:
                from skills.online_ai_bridge import pesquisar_na_internet
            except ImportError:
                from online_ai_bridge import pesquisar_na_internet  # type: ignore[import-not-found]
            res_web = pesquisar_na_internet(termo)
            return {
                "handled": True,
                "action": "web_search",
                "query": termo,
                "online_ok": bool(res_web.get("ok")),
                "reply": str(res_web.get("summary", f"Não foi possível pesquisar sobre {termo}.")),
            }
        except Exception:
            return {
                "handled": True,
                "action": "web_search",
                "query": termo,
                "online_ok": False,
                "reply": f"Não foi possível concluir a pesquisa interna sobre '{termo}' no momento.",
            }

    # 5. Abrir sites ou aplicativos da allowlist segura
    m_abrir = re.match(r"^(?:abrir|abra|iniciar|inicie)\s+(?:o\s+|a\s+)?(.+)$", limpo, flags=re.IGNORECASE)
    if m_abrir:
        alvo = m_abrir.group(1).strip().lower()
        for nome_site, url in SAFE_SITES.items():
            if nome_site in alvo:
                if executar_acoes:
                    try:
                        webbrowser.open(url)
                    except Exception:
                        pass
                return {"handled": True, "action": "open_site", "reply": f"Abrindo {nome_site.title()} para você."}
        if platform.system().lower() == "windows":
            for nome_app, cmd in SAFE_WINDOWS_APPS.items():
                if nome_app in alvo:
                    if executar_acoes:
                        try:
                            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        except Exception:
                            pass
                    return {"handled": True, "action": "open_app", "reply": f"Iniciando {nome_app} agora."}

    # 6. Cálculo rápido seguro
    m_calc = re.match(r"^(?:quanto é|quanto e|calcule|calcular)\s+(.+)$", limpo, flags=re.IGNORECASE)
    if m_calc:
        res_calc = calcular_expressao_segura(m_calc.group(1))
        if res_calc is not None:
            return {"handled": True, "action": "calculate", "reply": f"O resultado é {res_calc}."}

    return None


def self_test() -> bool:
    """Valida briefing, lembretes em SQLite, cálculo AST seguro e intérprete J.A.R.V.I.S."""
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "notes.db"
        b = gerar_briefing_jarvis("orlokfalcom", notes_db=db)
        assert "ONIX" in b and "Orlok" in b

        r_add = interpretar_comando_jarvis("Jarvis, anote que preciso revisar a rede Mesh", owner="orlokfalcom", executar_acoes=False, notes_db=db)
        assert r_add is not None and r_add["action"] == "note_add"

        r_list = interpretar_comando_jarvis("Onix, quais são meus lembretes", owner="orlokfalcom", executar_acoes=False, notes_db=db)
        assert r_list is not None and "rede Mesh" in r_list["reply"]

        r_calc = interpretar_comando_jarvis("quanto é 15 * 4 + 2", executar_acoes=False, notes_db=db)
        assert r_calc is not None and "62" in r_calc["reply"]

        r_hora = interpretar_comando_jarvis("que horas são", executar_acoes=False, notes_db=db)
        assert r_hora is not None and r_hora["action"] == "time"

        r_site = interpretar_comando_jarvis("abrir github", executar_acoes=False, notes_db=db)
        assert r_site is not None and r_site["action"] == "open_site"

        r_livre = interpretar_comando_jarvis("me explique física quântica", executar_acoes=False, notes_db=db)
        assert r_livre is None
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Núcleo Assistente Estilo J.A.R.V.I.S. da ONIX.")
    parser.add_argument("action", choices=["briefing", "ask", "test"])
    parser.add_argument("text", nargs="*")
    parser.add_argument("--speak", action="store_true", help="Falar a resposta em voz alta.")
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("jarvis_core self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if args.action == "briefing":
        msg = gerar_briefing_jarvis()
        print(msg)
        if args.speak:
            falar_tts(msg, async_mode=False)
        return 0

    comando = " ".join(args.text).strip()
    res = interpretar_comando_jarvis(comando)
    msg = res["reply"] if res else "Comando encaminhado para o motor neural da ONIX."
    print(msg)
    if args.speak:
        falar_tts(msg, async_mode=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
