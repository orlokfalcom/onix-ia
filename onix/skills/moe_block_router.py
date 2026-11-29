#!/usr/bin/env python3
"""
ONIX Skill — Roteador Mixture-of-Experts dos 16 Macro-Blocos (moe_block_router.py)

Usa a energia real de cada um dos 16 macro-blocos (B01..B16) do connectoma de
256 camadas para escolher, de forma esparsa (Top-K), quais especialistas da ONIX
devem responder a uma pergunta — no estilo dos roteadores MoE de LLMs modernos.

Cada bloco é ligado a uma skill especialista real:
  B04/B12 -> formal_logic_engine      B13 -> bncc_math_analyzer
  B05     -> wikipedia_learner        B14 -> world_model_cognition / simulador 4D
  B02/B15 -> threat_intel_defense     B16 -> hyper_6d_synthesizer

100% Python stdlib, zero dependências externas.

Uso CLI:
  python onix/skills/moe_block_router.py "calcule bhaskara 1 -3 2"
  python onix/skills/moe_block_router.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Optional

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

# Palavras-chave de roteamento por bloco (complementam a energia neural real)
_BLOCK_KEYWORDS: dict[str, tuple[str, ...]] = {
    "B02": ("ataque", "malware", "invasão", "invasao", "sqli", "xss", "injeção", "injecao"),
    "B04": ("lógica", "logica", "tautologia", "premissa", "silogismo", "sat", "contradição"),
    "B05": ("o que é", "quem foi", "defina", "wikipedia", "significa", "história de"),
    "B12": ("modal", "deôntica", "deontica", "abdução", "abducao", "paraconsistente"),
    "B13": ("bhaskara", "equação", "equacao", "juros", "derivada", "integral", "matriz", "bncc", "estatística", "primos"),
    "B14": ("simule", "simulação", "simulacao", "cenário", "cenario", "e se", "consequência", "consequencia", "física", "fisica"),
    "B15": ("owasp", "cve", "log4shell", "ssrf", "vulnerabilidade", "auditoria", "segurança", "seguranca"),
    "B16": ("6d", "multidimensional", "sintetize", "síntese", "sintese", "estratégia", "estrategia", "criativ"),
}


def _expert_logica(prompt: str) -> Optional[str]:
    from formal_logic_engine import tentar_resolver_logica_formal  # type: ignore[import-not-found]
    r = tentar_resolver_logica_formal(prompt)
    return str(r["reply"]) if r and r.get("reply") else None


def _expert_matematica(prompt: str) -> Optional[str]:
    from bncc_math_analyzer import tentar_resolver_matematica_avancada  # type: ignore[import-not-found]
    r = tentar_resolver_matematica_avancada(prompt)
    return str(r["reply"]) if r and r.get("reply") else None


def _expert_enciclopedia(prompt: str) -> Optional[str]:
    from wikipedia_learner import consultar_enciclopedia  # type: ignore[import-not-found]
    hits = consultar_enciclopedia(prompt, top_k=1)
    if hits:
        h = hits[0]
        resumo = str(h.get("summary", ""))[:420]
        return f"**{h.get('title', '')}** ({h.get('domain', '')}): {resumo}" if resumo else None
    return None


def _expert_simulador(prompt: str) -> Optional[str]:
    from tesseract_scenario_simulator import formatar_simulacao, simular_cenarios_4d  # type: ignore[import-not-found]
    return formatar_simulacao(simular_cenarios_4d(prompt))


def _expert_sintese_6d(prompt: str) -> Optional[str]:
    from hyper_6d_synthesizer import formatar_sintese_6d, sintetizar_6d  # type: ignore[import-not-found]
    return formatar_sintese_6d(sintetizar_6d(prompt))


def _expert_seguranca(prompt: str) -> Optional[str]:
    from threat_intel_defense import inspecionar_ataques_avancados  # type: ignore[import-not-found]
    achados = inspecionar_ataques_avancados(prompt, origem="moe_router")
    if achados:
        tipos = ", ".join(sorted({str(a.get("type") or a.get("category") or a.get("name") or "ataque") for a in achados}))
        return f"Escudo Cyber-Imune: {len(achados)} padrão(ões) de ataque detectado(s) e bloqueado(s) ({tipos})."
    return (
        "Escudo Cyber-Imune: nenhuma assinatura de ataque conhecida (OWASP Web/LLM Top 10, Log4Shell, SSRF, "
        "deserialização, prototype pollution) encontrada neste conteúdo."
    )


# Bloco -> (nome do especialista, função)
EXPERTS: dict[str, tuple[str, Callable[[str], Optional[str]]]] = {
    "B04": ("formal_logic_engine", _expert_logica),
    "B12": ("formal_logic_engine", _expert_logica),
    "B13": ("bncc_math_analyzer", _expert_matematica),
    "B05": ("wikipedia_learner", _expert_enciclopedia),
    "B14": ("tesseract_scenario_simulator", _expert_simulador),
    "B16": ("hyper_6d_synthesizer", _expert_sintese_6d),
    "B02": ("threat_intel_defense", _expert_seguranca),
    "B15": ("threat_intel_defense", _expert_seguranca),
}


def rotear_moe(prompt: str, top_k: int = 2, sinais_sensoriais: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """
    Calcula o gating MoE: score = 0.55 × energia neural do bloco + 0.45 × afinidade lexical.
    Retorna os Top-K blocos especialistas ordenados.
    """
    from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]

    tel = executar_rede_100_camadas(prompt, sinais_sensoriais=sinais_sensoriais, atualizar_plasticidade=False)
    energias: dict[str, float] = tel.get("macro_blocks_energy", {})
    low = (prompt or "").lower()

    scores: list[dict[str, Any]] = []
    for bid in EXPERTS:
        hits = sum(1 for kw in _BLOCK_KEYWORDS.get(bid, ()) if kw in low)
        afinidade = min(1.0, hits * 0.5)
        score = 0.55 * float(energias.get(bid, 0.0)) + 0.45 * afinidade
        scores.append({"block": bid, "expert": EXPERTS[bid][0], "score": round(score, 4), "lexical_hits": hits})

    scores.sort(key=lambda s: (s["lexical_hits"] > 0, s["score"]), reverse=True)
    # Deduplica especialistas (B04/B12 e B02/B15 compartilham a mesma skill)
    vistos: set[str] = set()
    selecionados: list[dict[str, Any]] = []
    for s in scores:
        if s["expert"] not in vistos:
            vistos.add(s["expert"])
            selecionados.append(s)
        if len(selecionados) >= max(1, top_k):
            break

    return {
        "top_experts": selecionados,
        "all_scores": scores,
        "dominant_dimension": tel.get("dominant_dimension"),
        "layers": tel.get("layers_traversed"),
    }


def responder_moe(prompt: str, top_k: int = 2, sinais_sensoriais: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Roteia e executa os especialistas Top-K; retorna a primeira resposta útil + rastro completo."""
    t0 = time.perf_counter()
    rota = rotear_moe(prompt, top_k=top_k, sinais_sensoriais=sinais_sensoriais)
    respostas: list[dict[str, Any]] = []
    for exp in rota["top_experts"]:
        if exp["lexical_hits"] == 0 and respostas:
            continue
        fn = EXPERTS[exp["block"]][1]
        try:
            out = fn(prompt)
        except Exception as exc:  # especialista falhou: registra e segue para o próximo
            out = None
            exp["error"] = str(exc)[:120]
        if out:
            respostas.append({"block": exp["block"], "expert": exp["expert"], "reply": out})

    if respostas:
        try:
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            notificar_evento_neuroplasticidade("moe_expert_routed", sucesso=True, detalhe=respostas[0]["expert"])
        except Exception:
            pass

    return {
        "ok": bool(respostas),
        "reply": respostas[0]["reply"] if respostas else None,
        "answers": respostas,
        "routing": rota["top_experts"],
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida o roteamento MoE para matemática, lógica e segurança."""
    r_mat = rotear_moe("calcule bhaskara da equação 1 -3 2")
    assert r_mat["top_experts"][0]["expert"] == "bncc_math_analyzer"
    r_seg = rotear_moe("auditoria OWASP de vulnerabilidade CVE log4shell")
    assert r_seg["top_experts"][0]["expert"] == "threat_intel_defense"
    res = responder_moe("bhaskara 1 -3 2")
    assert res["ok"] and "x₁" in str(res["reply"])
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Roteador Mixture-of-Experts dos 16 macro-blocos da ONIX.")
    parser.add_argument("prompt", nargs="*", help="Pergunta a ser roteada.")
    parser.add_argument("--top-k", type=int, default=2, help="Número de especialistas ativos.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("moe_block_router self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    q = " ".join(args.prompt).strip() or "calcule bhaskara 1 -3 2"
    print(json.dumps(responder_moe(q, top_k=args.top_k), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
