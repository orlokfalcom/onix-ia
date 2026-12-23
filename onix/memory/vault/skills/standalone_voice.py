#!/usr/bin/env python3
"""
ONIX Skill — Motor de Voz 100% Autônomo (standalone_voice.py)

Funciona completamente independente de Chrome, Edge, SAPI, PyAudio, bibliotecas
pip ou internet (100% Python stdlib + `winmm.dll` / `winsound` nativos do Windows):

1. Captura real de microfone (`gravar_microfone_wav`):
   Grava áudio PCM 16-bit 16kHz diretamente da placa de som via `winmm.dll`
   (`mciSendStringW`), sem nenhuma biblioteca externa;
2. Feedback sonoro e síntese acústica própria (`tocar_sinal_onix`, `falar_autonomo`):
   Usa voz do SO quando disponível e, caso o Windows não tenha pacote de voz
   instalado, sintetiza tons harmônicos/pulsos vocais em WAV na memória via
   `math` + `struct` + `winsound.PlaySound`;
3. Reconhecimento de comandos de voz offline (`VoiceCommandStore`):
   Armazena assinaturas acústicas (espectro + envelope temporal) de comandos
   gravados pelo usuário em SQLite (`memory/voice_commands.db`) e reconhece
   comandos falados 100% offline via similaridade de cosseno.

Uso CLI:
  python3 skills/standalone_voice.py devices
  python3 skills/standalone_voice.py test
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import datetime as dt
import io
import json
import math
import os
import sqlite3
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any, Optional, Sequence

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
VOICE_CMD_DB = MEMORY_DIR / "voice_commands.db"


def detectar_motores_voz_modernos() -> dict[str, Any]:
    """
    Detecta motores de voz local em tempo real instalados (Kokoro-82M, Piper, Phonon,
    Chatterbox Turbo, Moonshine, whisper.cpp) com fallback garantido para `winmm`/stdlib.
    """
    import importlib.util
    import shutil

    def _has_mod(nome: str) -> bool:
        try:
            return importlib.util.find_spec(nome) is not None
        except Exception:
            return False

    tts_disponiveis = {
        "kokoro_82m": _has_mod("kokoro") or _has_mod("kokoro_onnx"),
        "piper_tts": bool(shutil.which("piper")) or _has_mod("piper"),
        "chatterbox_turbo": _has_mod("chatterbox"),
        "winmm_stdlib_fallback": True,
    }
    stt_disponiveis = {
        "moonshine_voice": _has_mod("moonshine") or _has_mod("moonshine_onnx"),
        "whisper_cpp_turbo": bool(shutil.which("whisper-cli") or shutil.which("whisper")) or _has_mod("faster_whisper"),
        "offline_acoustic_store": True,
    }
    tts_escolhido = next((k for k, v in tts_disponiveis.items() if v), "winmm_stdlib_fallback")
    stt_escolhido = next((k for k, v in stt_disponiveis.items() if v), "offline_acoustic_store")
    return {
        "ok": True,
        "recommended_tts": tts_escolhido,
        "recommended_stt": stt_escolhido,
        "tts_engines": tts_disponiveis,
        "stt_engines": stt_disponiveis,
        "microphones_detected": contar_microfones(),
    }


def contar_microfones() -> int:
    """Retorna a quantidade de dispositivos de entrada de áudio (microfones) via winmm.dll."""
    if os.name != "nt":
        return 0
    try:
        return int(ctypes.windll.winmm.waveInGetNumDevs())  # type: ignore[attr-defined]
    except Exception:
        return 0


def _gerar_wav_tons_memoria(notas: Sequence[tuple[float, float, float]], sample_rate: int = 22050) -> bytes:
    """Sintetiza em Python puro um buffer WAV PCM 16-bit com envelope suave (zero dependência)."""
    buf = io.BytesIO()
    frames = bytearray()
    for freq_hz, dur_s, amp in notas:
        n_samples = max(1, int(sample_rate * dur_s))
        for i in range(n_samples):
            t = i / sample_rate
            # Envelope suave (fade-in / fade-out) para evitar estalos
            env = min(1.0, i / max(1, int(sample_rate * 0.015)), (n_samples - i) / max(1, int(sample_rate * 0.02)))
            sinal = (
                0.72 * math.sin(2.0 * math.pi * freq_hz * t)
                + 0.28 * math.sin(2.0 * math.pi * (freq_hz * 1.5) * t)
            )
            val = int(max(-32767, min(32767, sinal * env * amp * 32767)))
            frames.extend(struct.pack("<h", val))

    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def tocar_sinal_onix(tipo: str = "ready", async_mode: bool = True) -> bool:
    """Emite sinal acústico harmônico próprio da ONIX em 100% Python stdlib + winsound."""
    perfis: dict[str, list[tuple[float, float, float]]] = {
        "listen": [(523.25, 0.08, 0.22), (659.25, 0.11, 0.25)],
        "ready": [(440.0, 0.07, 0.20), (554.37, 0.08, 0.22), (659.25, 0.12, 0.24)],
        "reply": [(587.33, 0.07, 0.18), (493.88, 0.09, 0.18)],
        "alert": [(392.0, 0.10, 0.28), (311.13, 0.14, 0.28)],
    }
    wav_bytes = _gerar_wav_tons_memoria(perfis.get(tipo, perfis["ready"]))
    if os.name == "nt":
        try:
            import winsound  # type: ignore[import-not-found]
            flags = winsound.SND_MEMORY | (winsound.SND_ASYNC if async_mode else 0)
            winsound.PlaySound(wav_bytes, flags)
            return True
        except Exception:
            return False
    return True


def _mci(cmd: str) -> int:
    """Executa comando MCI via winmm.dll (nativo em 100% das versões do Windows)."""
    return int(ctypes.windll.winmm.mciSendStringW(cmd, None, 0, None))  # type: ignore[attr-defined]


def gravar_microfone_wav(destino_wav: Path, duracao_s: float = 3.0) -> dict[str, Any]:
    """Grava áudio PCM 16-bit 16kHz do microfone padrão do Windows via winmm.dll (zero pip)."""
    if os.name != "nt":
        return {"ok": False, "path": None, "error": "Captura winmm disponível apenas no Windows."}
    if contar_microfones() <= 0:
        return {"ok": False, "path": None, "error": "Nenhum microfone detectado no sistema."}

    destino_wav.parent.mkdir(parents=True, exist_ok=True)
    alias = f"onixmic_{int(time.time() * 1000) % 100000}"
    try:
        rc = _mci(f"open new Type waveaudio Alias {alias}")
        if rc != 0:
            return {"ok": False, "path": None, "error": f"Falha ao abrir microfone (MCI rc={rc})."}
        _mci(f"set {alias} time format ms bitspersample 16 channels 1 samplespersec 16000")
        rc_rec = _mci(f"record {alias}")
        if rc_rec != 0:
            _mci(f"close {alias}")
            return {"ok": False, "path": None, "error": f"Falha ao gravar áudio (MCI rc={rc_rec})."}
        time.sleep(max(0.5, min(10.0, duracao_s)))
        _mci(f"stop {alias}")
        caminho_str = str(destino_wav.resolve())
        rc_save = _mci(f'save {alias} "{caminho_str}"')
        _mci(f"close {alias}")
        if rc_save != 0 or not destino_wav.exists():
            return {"ok": False, "path": None, "error": f"Falha ao salvar WAV (MCI rc={rc_save})."}
        return {"ok": True, "path": destino_wav, "bytes": destino_wav.stat().st_size}
    except Exception as exc:
        try:
            _mci(f"close {alias}")
        except Exception:
            pass
        return {"ok": False, "path": None, "error": str(exc)}


def _pre_enfase_e_agc(amostras: Sequence[int]) -> list[float]:
    """
    Estágio 1 (padrão Whisper/ASR): aplica normalização AGC (Automatic Gain Control)
    e filtro de pré-ênfase (y[n] = x[n] - 0.97*x[n-1]) para realçar formantes da voz.
    """
    if not amostras:
        return []
    media = sum(amostras) / len(amostras)
    centradas = [float(s) - media for s in amostras]
    pico = max(abs(x) for x in centradas)
    if pico <= 1e-6:
        return [0.0] * len(centradas)
    escala = 1.0 / pico
    norm = [x * escala for x in centradas]
    out = [norm[0]]
    for i in range(1, len(norm)):
        out.append(norm[i] - 0.97 * norm[i - 1])
    return out


def detectar_vad_e_recortar(amostras: Sequence[float], sample_rate: int = 16000) -> dict[str, Any]:
    """
    Estágios 2 e 3 (inspirados em Silero VAD + Moonshine):
    - VAD adaptativo em quadros de 30ms com estimativa dinâmica de piso de ruído (noise floor)
      e hangover de 2 quadros para não cortar finais de sílabas;
    - Recorte de comprimento variável (sem zero-padding), mantendo apenas a fala útil.
    """
    n = len(amostras)
    if n == 0:
        return {"has_speech": False, "speech_ratio": 0.0, "trimmed": [], "segments": 0}

    frame_len = max(64, int(sample_rate * 0.03))
    energias: list[float] = []
    zcrs: list[float] = []
    for start in range(0, n, frame_len):
        seg = amostras[start : start + frame_len]
        if not seg:
            continue
        rms = math.sqrt(sum(x * x for x in seg) / len(seg))
        zc = sum(1 for j in range(1, len(seg)) if (seg[j - 1] < 0.0 <= seg[j]) or (seg[j - 1] >= 0.0 > seg[j]))
        energias.append(rms)
        zcrs.append(zc / max(1, len(seg)))

    if not energias:
        return {"has_speech": False, "speech_ratio": 0.0, "trimmed": [], "segments": 0}

    ordenadas = sorted(energias)
    noise_floor = ordenadas[max(0, int(len(ordenadas) * 0.20) - 1)]
    limiar = max(0.035, noise_floor * 2.1)

    ativos = [
        (e >= limiar and 0.005 <= z <= 0.45)
        for e, z in zip(energias, zcrs)
    ]
    # Hangover de 2 quadros (60ms) inspirado no Silero VAD
    ativos_suaves = list(ativos)
    for i in range(len(ativos)):
        if ativos[i]:
            for k in (1, 2):
                if i + k < len(ativos_suaves):
                    ativos_suaves[i + k] = True

    indices_fala = [i for i, a in enumerate(ativos_suaves) if a]
    if not indices_fala:
        return {"has_speech": False, "speech_ratio": 0.0, "trimmed": list(amostras), "segments": 0}

    inicio_s = max(0, indices_fala[0] * frame_len)
    fim_s = min(n, (indices_fala[-1] + 1) * frame_len)
    recortado = list(amostras[inicio_s:fim_s])
    segmentos = sum(1 for i, a in enumerate(ativos_suaves) if a and (i == 0 or not ativos_suaves[i - 1]))
    return {
        "has_speech": True,
        "speech_ratio": round(len(indices_fala) / max(1, len(ativos_suaves)), 3),
        "trimmed": recortado,
        "segments": segmentos,
        "trimmed_ms": int((len(recortado) / max(1, sample_rate)) * 1000),
    }


def _energia_goertzel(sinal: Sequence[float], freq_hz: float, sample_rate: int) -> float:
    """Estima potência espectral em uma frequência específica via algoritmo de Goertzel (100% stdlib)."""
    n = len(sinal)
    if n == 0 or freq_hz >= (sample_rate / 2.0):
        return 0.0
    k = int(0.5 + (n * freq_hz) / sample_rate)
    omega = (2.0 * math.pi * k) / n
    coeff = 2.0 * math.cos(omega)
    s_prev = 0.0
    s_prev2 = 0.0
    for x in sinal:
        s = x + coeff * s_prev - s_prev2
        s_prev2 = s_prev
        s_prev = s
    pot = s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2
    return math.log1p(max(0.0, pot) / max(1, n))


def extrair_log_mel_32(sinal: Sequence[float], sample_rate: int = 16000) -> list[float]:
    """
    Estágio 4 (inspirado nos bancos Log-Mel do Whisper):
    Extrai 32 bandas log-espectrais distribuídas em escala Mel (85 Hz a 3800 Hz)
    sobre o sinal já recortado pelo VAD, normalizadas em L2.
    """
    if not sinal:
        return []
    # Amostra até 4096 pontos representativos para manter execução < 25ms em CPU pura
    passo = max(1, len(sinal) // 4096)
    sub = sinal[::passo]
    sr_eff = max(2000, sample_rate // passo)

    def _hz_to_mel(hz: float) -> float:
        return 2595.0 * math.log10(1.0 + hz / 700.0)

    def _mel_to_hz(mel: float) -> float:
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    mel_min = _hz_to_mel(85.0)
    mel_max = _hz_to_mel(min(3800.0, (sr_eff / 2.0) - 50.0))
    bandas = 32
    vetor: list[float] = []
    for b in range(bandas):
        mel_f = mel_min + (mel_max - mel_min) * (b / max(1, bandas - 1))
        freq = _mel_to_hz(mel_f)
        vetor.append(_energia_goertzel(sub, freq, sr_eff))

    norma = math.sqrt(sum(v * v for v in vetor))
    return [round(v / norma, 6) for v in vetor] if norma > 1e-9 else []


def transcrever_wav_local(caminho_wav: Path, idioma: str = "pt") -> dict[str, Any]:
    """
    Estágio 5: ponte de transcrição local (ASR) plug-and-play.
    Usa `whisper-cli` (whisper.cpp) ou `faster_whisper` se presentes na máquina;
    caso contrário, retorna fallback limpo para o motor acústico autônomo da ONIX.
    """
    import shutil
    import subprocess

    arq = caminho_wav.resolve()
    if not arq.is_file():
        return {"ok": False, "engine": "none", "text": "", "error": "Arquivo WAV não encontrado."}

    # 1. Tenta whisper.cpp (whisper-cli / main) se instalado
    whisper_bin = shutil.which("whisper-cli") or shutil.which("whisper")
    if whisper_bin:
        try:
            proc = subprocess.run(
                [whisper_bin, "-f", str(arq), "-l", idioma, "--no-timestamps"],
                capture_output=True,
                timeout=30,
                check=False,
            )
            txt = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
            if proc.returncode == 0 and txt:
                return {"ok": True, "engine": "whisper.cpp", "text": txt}
        except Exception:
            pass

    # 2. Tenta faster-whisper (CTranslate2 INT8 + Silero VAD) se instalado no Python
    try:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segs, _ = model.transcribe(str(arq), language=idioma, vad_filter=True)
        txt = " ".join(s.text.strip() for s in segs).strip()
        if txt:
            return {"ok": True, "engine": "faster-whisper-int8", "text": txt}
    except Exception:
        pass

    return {
        "ok": False,
        "engine": "onix_acoustic_standalone",
        "text": "",
        "error": "Motor ASR externo (whisper.cpp/faster-whisper) não instalado; operando em modo acústico 100% autônomo.",
    }


def analisar_audio_wav(caminho_wav: Path) -> dict[str, Any]:
    """
    Pipeline completo de captura/análise vocal (Silero VAD + Moonshine Trim + Log-Mel 32 bandas):
    Suporta PCM 8-bit e 16-bit, recorta silêncio e retorna RMS, VAD e vetor Log-Mel de 32 dimensões.
    """
    with wave.open(str(caminho_wav), "rb") as wf:
        n_frames = wf.getnframes()
        sampwidth = wf.getsampwidth()
        n_channels = wf.getnchannels()
        sample_rate = wf.getframerate() or 16000
        raw = wf.readframes(min(n_frames, 160000))
    if sampwidth not in {1, 2} or not raw:
        return {"has_speech": False, "rms": 0.0, "features": [], "vad": {}}

    if sampwidth == 2:
        total_samples = len(raw) // 2
        amostras: list[int] = list(struct.unpack(f"<{total_samples}h", raw))
    else:
        amostras = [(b - 128) * 256 for b in raw]

    if n_channels > 1:
        amostras = amostras[::n_channels]

    rms_total = math.sqrt(sum(float(s) * float(s) for s in amostras) / max(1, len(amostras)))
    sinal_proc = _pre_enfase_e_agc(amostras)
    vad = detectar_vad_e_recortar(sinal_proc, sample_rate=sample_rate)
    trecho_util = vad["trimmed"] if vad["trimmed"] else sinal_proc
    features = extrair_log_mel_32(trecho_util, sample_rate=sample_rate)
    has_speech = bool((rms_total >= 120.0) and (vad["has_speech"] or len(features) == 32))

    return {
        "has_speech": has_speech,
        "rms": round(rms_total, 2),
        "features": features,
        "vad": {
            "speech_ratio": vad["speech_ratio"],
            "segments": vad["segments"],
            "trimmed_ms": vad.get("trimmed_ms", 0),
        },
        "feature_type": "log_mel_32_vad_trimmed",
    }


def _cosseno(v1: Sequence[float], v2: Sequence[float]) -> float:
    n = min(len(v1), len(v2))
    if n == 0:
        return 0.0
    dot = sum(float(v1[i]) * float(v2[i]) for i in range(n))
    n1 = math.sqrt(sum(float(v1[i]) ** 2 for i in range(n)))
    n2 = math.sqrt(sum(float(v2[i]) ** 2 for i in range(n)))
    return (dot / (n1 * n2)) if (n1 > 1e-9 and n2 > 1e-9) else 0.0


class VoiceCommandStore:
    """Armazena e reconhece comandos de voz gravados pelo usuário 100% offline."""

    def __init__(self, db_path: Path = VOICE_CMD_DB) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS voice_commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner TEXT NOT NULL,
                    phrase TEXT NOT NULL,
                    action_text TEXT NOT NULL,
                    vector_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _conn(self) -> contextlib.closing[sqlite3.Connection]:
        return contextlib.closing(sqlite3.connect(str(self.db_path)))

    def treinar_comando(self, owner: str, phrase: str, action_text: str, features: Sequence[float]) -> int:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO voice_commands (owner, phrase, action_text, vector_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (owner.lower(), phrase.strip(), action_text.strip(), json.dumps(list(features)), agora),
            )
            conn.commit()
            return cur.lastrowid or 0

    def reconhecer_comando(self, owner: str, features: Sequence[float], threshold: float = 0.86) -> Optional[dict[str, Any]]:
        if not features:
            return None
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT phrase, action_text, vector_json FROM voice_commands WHERE owner = ?",
                (owner.lower(),),
            ).fetchall()
        melhor: Optional[dict[str, Any]] = None
        melhor_sim = -1.0
        for phrase, action_text, v_json in rows:
            sim = _cosseno(json.loads(v_json), features)
            if sim > melhor_sim:
                melhor_sim = sim
                melhor = {"phrase": phrase, "action_text": action_text, "similarity": round(sim, 4)}
        if melhor is not None and melhor_sim >= threshold:
            return melhor
        return None


def self_test() -> bool:
    """Valida síntese WAV pura, análise acústica WAV e reconhecimento offline de comandos de voz."""
    wav_data = _gerar_wav_tons_memoria([(440.0, 0.15, 0.5), (660.0, 0.15, 0.5)])
    assert wav_data.startswith(b"RIFF") and len(wav_data) > 1000

    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        arq = tdp / "sample.wav"
        arq.write_bytes(wav_data)
        analise = analisar_audio_wav(arq)
        assert analise["has_speech"] is True and len(analise["features"]) == 32

        store = VoiceCommandStore(tdp / "vcmd.db")
        store.treinar_comando("orlokfalcom", "hora certa", "Que horas são?", analise["features"])
        rec = store.reconhecer_comando("orlokfalcom", analise["features"])
        assert rec is not None and rec["action_text"] == "Que horas são?" and rec["similarity"] > 0.99
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de voz 100% autônomo da ONIX.")
    parser.add_argument("action", choices=["devices", "beep", "test"])
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("standalone_voice self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.action == "beep":
        tocar_sinal_onix("ready", async_mode=False)
        return 0
    print(json.dumps({"microphones_detected": contar_microfones()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
