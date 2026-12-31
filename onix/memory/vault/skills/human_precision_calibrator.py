#!/usr/bin/env python3
"""
ONIX Skill — Calibrador de Interação Humana & Precisão Factual (human_precision_calibrator.py)

Aprimora em duas fases (< 3 ms, 100% Python stdlib) a humanidade e a precisão da ONIX:
  1. Pré-Geração (`construir_diretiva_humana_e_precisao`):
     - Combina `human_interaction_skills` (10 eixos) + `d6_emotional_empathy_social_engine`
       para gerar instruções de tom empático, escuta ativa, clareza didática e
       honestidade epistêmica estrita para o Córtex Executivo;
  2. Pós-Geração (`calibrar_resposta_humana_e_precisa`):
     - Remove clichês robóticos de IA e repetições;
     - Aplica validação emocional legítima quando há frustração/urgência sem minimizar;
     - Mede aderência factual às evidências recuperadas (RAG/Wiki/Disco) e ajusta
       a confiança (`EXATA`, `ALTA`, `ESTIMADA`, `INCERTA`) sem inventar fatos.

Uso CLI:
  python onix/skills/human_precision_calibrator.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Optional

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


_ROBOTIC_OPENERS_RE = re.compile(
    r"^(?:como\s+(?:uma?\s+)?(?:ia|intelig[eê]ncia\s+artificial|modelo\s+de\s+linguagem)[^.!\n]*[.!]\s*|"
    r"com\s+certeza[!,.]?\s*|claro[!,.]?\s+aqui\s+est[aá][^\n:]*[:.]\s*)",
    re.IGNORECASE,
)
_FRUSTRATED_RE = re.compile(
    r"\b(frustrad[oa]|n[aã]o\s+funciona|j[aá]\s+tentei\s+tudo|cansad[oa]|desesperad[oa]|travando|erro\s+cr[ií]tico|urgente)\b",
    re.IGNORECASE,
)
_STOPWORDS = {
    "de", "da", "do", "das", "dos", "e", "o", "a", "os", "as", "em", "no", "na",
    "um", "uma", "para", "com", "por", "que", "se", "como", "mais", "ao", "à",
    "uma", "são", "ser", "está", "tem", "isso", "esse", "esta", "muito", "bem",
}


def construir_diretiva_humana_e_precisao(prompt: str) -> dict[str, Any]:
    """
    Analisa intenção, emoção e necessidade de precisão do usuário para guiar
    a geração com tom humano natural e rigor factual.
    """
    txt = (prompt or "").strip()
    diretivas: list[str] = [
        "Responda em português do Brasil natural, direto e humano, sem clichês robóticos ('Como uma IA...').",
        "Baseie afirmações factuais apenas nas evidências do contexto ou conhecimento verificado; nunca invente números, versões ou links.",
    ]
    tom = "cordial_direto"
    skill_ids: list[str] = []

    try:
        from human_interaction_skills import selecionar_skills_interacao  # type: ignore[import-not-found]
        matched = selecionar_skills_interacao(txt, max_skills=2)
        for sk in matched:
            skill_ids.append(str(sk.get("id", "")))
            diretivas.append(f"[{sk.get('name', 'Skill')}]: {sk.get('directive', '')}")
    except Exception:
        pass

    try:
        from d6_emotional_empathy_social_engine import processar_d6_emocional_social  # type: ignore[import-not-found]
        d6 = processar_d6_emocional_social(txt)
        tom = str(d6.get("recommended_tone", tom))
    except Exception:
        if _FRUSTRATED_RE.search(txt):
            tom = "empatico_resolutivo"

    return {
        "ok": True,
        "recommended_tone": tom,
        "active_human_skills": skill_ids,
        "system_prompt": "\n".join(diretivas),
    }


def _calcular_aderencia_factual(resposta: str, evidencias: list[str]) -> float:
    """Mede cobertura lexical significativa entre a resposta e as evidências RAG/Wiki."""
    if not evidencias:
        return 0.65
    ev_txt = " ".join(evidencias).lower()
    ev_toks = {t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{4,}", ev_txt) if t not in _STOPWORDS}
    if not ev_toks:
        return 0.65
    resp_toks = {t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{4,}", (resposta or "").lower()) if t not in _STOPWORDS}
    if not resp_toks:
        return 0.35
    inter = len(resp_toks & ev_toks)
    ratio = inter / max(1.0, min(len(ev_toks), len(resp_toks), 10.0))
    return round(max(0.35, min(1.0, 0.45 + ratio * 0.55)), 4)


def calibrar_resposta_humana_e_precisa(
    pergunta: str,
    resposta: str,
    evidencias: Optional[list[str]] = None,
    confianca_atual: str = "ESTIMADA",
) -> dict[str, Any]:
    """
    Refina a resposta final:
      1. Remove aberturas robóticas e deduplica parágrafos idênticos;
      2. Aplica acolhimento curto e genuíno se o usuário demonstrou frustração/urgência;
      3. Calcula `precision_score` contra evidências e calibra nível de confiança.
    """
    t0 = time.perf_counter()
    txt = (resposta or "").strip()
    if not txt:
        txt = "Não encontrei base suficiente para afirmar com certeza. Pode me dar um pouco mais de contexto para eu responder com precisão?"

    # 1. Remove clichês robóticos no início
    txt_limpo = _ROBOTIC_OPENERS_RE.sub("", txt).strip()
    if txt_limpo:
        txt = txt_limpo[0].upper() + txt_limpo[1:] if len(txt_limpo) > 1 else txt_limpo

    # 2. Deduplica linhas/parágrafos repetidos mantendo ordem e preservando blocos de código (indentação intacta)
    vistos: set[str] = set()
    paragrafos_ok: list[str] = []
    em_codigo = False
    for p in txt.splitlines():
        stripped = p.strip()
        if stripped.startswith("```"):
            em_codigo = not em_codigo
            paragrafos_ok.append(stripped)
            continue
        if em_codigo:
            paragrafos_ok.append(p.rstrip())
            continue
        chave = re.sub(r"\s+", " ", stripped.lower())
        if not chave:
            if paragrafos_ok and paragrafos_ok[-1] != "":
                paragrafos_ok.append("")
            continue
        if chave not in vistos:
            vistos.add(chave)
            paragrafos_ok.append(stripped)
    txt = "\n".join(paragrafos_ok).strip()

    # 3. Validação empática breve quando usuário demonstra frustração e resposta foi seca
    eh_frustrado = bool(_FRUSTRATED_RE.search(pergunta or ""))
    ja_empatico = any(w in txt.lower()[:120] for w in ("entendo", "compreendo", "faz sentido", "prioridade", "frustrante"))
    if eh_frustrado and not ja_empatico:
        txt = f"Entendo como isso é frustrante — vamos resolver isso de forma objetiva.\n\n{txt}"

    # 4. Aderência factual & calibração de confiança
    evids = [e for e in (evidencias or []) if isinstance(e, str) and e.strip()]
    prec_score = _calcular_aderencia_factual(txt, evids)
    conf_final = confianca_atual
    if evids and prec_score >= 0.72 and confianca_atual in {"ESTIMADA", "MEDIA"}:
        conf_final = "ALTA"
    elif not evids and len(txt) > 380 and confianca_atual == "ESTIMADA":
        conf_final = "ESTIMADA"

    return {
        "ok": True,
        "reply": txt,
        "confidence": conf_final,
        "precision_score": prec_score,
        "human_calibrated": True,
        "empathy_applied": eh_frustrado,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida diretiva humana, remoção de clichê robótico, empatia e score factual."""
    dir_info = construir_diretiva_humana_e_precisao("estou frustrado porque isso não funciona!")
    assert dir_info["ok"] is True
    assert "Português" in dir_info["system_prompt"] or "português" in dir_info["system_prompt"]

    cal = calibrar_resposta_humana_e_precisa(
        "estou frustrado, o servidor deu erro!",
        "Como uma inteligência artificial, aqui está a solução.\nReinicie o serviço na porta 8765.\nReinicie o serviço na porta 8765.",
        evidencias=["Para corrigir o erro no servidor local, reinicie o serviço na porta 8765."],
        confianca_atual="ESTIMADA",
    )
    assert cal["ok"] is True
    assert "Como uma inteligência artificial" not in cal["reply"]
    assert "Entendo como isso é frustrante" in cal["reply"]
    assert cal["reply"].count("Reinicie o serviço") == 1
    assert cal["precision_score"] >= 0.70
    assert cal["confidence"] == "ALTA"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrador de Interação Humana & Precisão Factual da ONIX.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("human_precision_calibrator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(construir_diretiva_humana_e_precisao("olá"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
