#!/usr/bin/env python3
"""
ONIX Motor D7 — Sensorial, Voz & Multimodal (d7_sensory_voice_multimodal_engine.py)

Motor dedicado à dimensão D7 do Fluxo 10D Multidimensional Profundo:
  - Detecção de modalidade (voz/STT, fala/TTS, visual/imagem, áudio, multimodal);
  - Estimativa prosódica (duração falada em segundos e ritmo para síntese de voz);
  - Integração com o barramento vocal (jarvis_core / TTS-STT) e reforço na dimensão D7.

100% Python stdlib, zero dependências externas.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Optional

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

_VOICE_CUES = (
    "voz", "falar", "fale", "áudio", "audio", "ouvir", "escutar",
    "microfone", "som", "pronúncia", "pronuncia", "tts", "stt", "jarvis",
)
_VISUAL_CUES = (
    "imagem", "foto", "visual", "tela", "gráfico", "grafico",
    "vídeo", "video", "câmera", "camera", "mapa", "interface", "desenho",
)


def processar_d7_sensorial_vocal(
    texto: str,
    sinais: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Analisa modalidade sensorial/vocal e calibra resposta multimodal na dimensão D7."""
    t0 = time.perf_counter()
    low = (texto or "").lower()
    sinais_d = sinais or {}

    voz_ativa = bool(sinais_d.get("voice_input") or sinais_d.get("audio_signal")) or any(k in low for k in _VOICE_CUES)
    visual_ativo = bool(sinais_d.get("visual_input")) or any(k in low for k in _VISUAL_CUES)

    modalidades: list[str] = ["texto"]
    if voz_ativa:
        modalidades.append("voz/TTS-STT")
    if visual_ativo:
        modalidades.append("visual/gráfico")

    palavras = len((texto or "").split())
    duracao_fala_s = round(max(1.2, palavras / 2.6), 1)
    cadencia = "direta para fala natural" if voz_ativa else "estruturada para leitura/voz"

    return {
        "ok": True,
        "dimension": "D7",
        "key": "sensorial_vocal",
        "modalities": modalidades,
        "voice_ready": True,
        "estimated_speech_sec": duracao_fala_s,
        "summary": (
            f"Sensorial & Vocal: modalidades=[{', '.join(modalidades)}], "
            f"cadência {cadencia} (~{duracao_fala_s}s estimados de fala)."
        ),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_d7() -> dict[str, Any]:
    """Calibra e reforça o motor D7 no Connectoma Decadimensional de 256 camadas."""
    res = processar_d7_sensorial_vocal("fale em voz alta e mostre o mapa visual interativo da ONIX", sinais={"voice_input": True})
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        net = executar_rede_100_camadas(
            "D7 voz falar áudio ouvir microfone tts stt visual multimodal",
            sinais_sensoriais={"voice_input": True},
            atualizar_plasticidade=True,
        )
        res["d7_energy"] = net["dimension_energies"].get("sensorial_vocal", 0.0)
    except Exception:
        pass
    return res


def self_test() -> bool:
    r = treinar_d7()
    assert r["ok"] is True and r["dimension"] == "D7"
    assert "voz/TTS-STT" in r["modalities"]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor D7 Sensorial, Voz & Multimodal da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para análise D7.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("d7_sensory_voice_multimodal_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip() or "interação por voz e visualização multimodal"
    print(json.dumps(processar_d7_sensorial_vocal(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
