#!/usr/bin/env python3
"""
ONIX Skill — Auto-Avaliador Metacognitivo & Calibrador de Raciocínio (metacognitive_self_evaluator.py)

Fecha o laço de feedback da aprendizagem autônoma (Self-Evaluation + Self-RLHF)
avaliando a ONIX em 6 eixos cognitivos de alto nível (100% Python stdlib):
  1. Lógica Formal & Verificação SAT (`formal_logic_engine`)
  2. Matemática, Padrões & BNCC (`bncc_math_analyzer`)
  3. Raciocínio Analítico & Sequências (`reasoning_engine`)
  4. Modelo de Mundo, Causalidade & Física (`d4_world_model_engine`)
  5. Metacognição, Analogia & Imaginação DMN (`d5_metacognition_creative_engine` + `d15_imagination_dmn_dream_engine`)
  6. Empatia, Teoria da Mente & Ciber-Imunidade (`d6_emotional_empathy_social_engine` + `d8_cyber_immunity_zerotrust_engine`)

Calcula o Índice de Maestria Cognitiva (0..100), estima a escala de proficiência
composta, detecta pontos fracos e dispara sinais corretivos automáticos de recompensa
para `world_model_cognition` e `neuroplasticity_hub`.

Uso CLI:
  python onix/skills/metacognitive_self_evaluator.py --evaluate
  python onix/skills/metacognitive_self_evaluator.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
EVAL_HISTORY_FILE = MEMORY_DIR / "metacognitive_eval_history.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


def executar_auto_avaliacao_cognitiva(
    persistir: bool = True,
    history_path: Path = EVAL_HISTORY_FILE,
    aplicar_self_rlhf: bool = False,
) -> dict[str, Any]:
    """
    Executa bateria verificável de auto-avaliação nos 6 eixos cognitivos de alta ordem,
    retornando pontuação real, pontos cegos detectados e recomendações de treino.
    """
    t0 = time.perf_counter()
    eixos: dict[str, dict[str, Any]] = {}

    # Eixo 1: Lógica Formal & Tautologias SAT
    try:
        from formal_logic_engine import resolver_sat_proposicional  # type: ignore[import-not-found]
        r1 = resolver_sat_proposicional("((A -> B) & A) -> B")
        r2 = resolver_sat_proposicional("((A -> B) & (B -> C)) -> (A -> C)")
        r3 = resolver_sat_proposicional("A & ~A")
        score1 = (
            (0.40 if r1.get("tautology") else 0.0)
            + (0.40 if r2.get("tautology") else 0.0)
            + (0.20 if not r3.get("satisfiable", True) else 0.0)
        )
        eixos["logica_formal_sat"] = {"ok": score1 >= 0.99, "score": round(score1 * 100.0, 1), "checks": 3}
    except Exception as exc:
        eixos["logica_formal_sat"] = {"ok": False, "score": 0.0, "error": str(exc)}

    # Eixo 2: Matemática & BNCC (Equações, Sequências, Padrões)
    try:
        from bncc_math_analyzer import resolver_bhaskara  # type: ignore[import-not-found]
        b1 = resolver_bhaskara(1, -5, 6)    # raízes 2 e 3
        b2 = resolver_bhaskara(1, -10, 25)  # raiz dupla 5
        ok_b1 = bool(b1.get("ok")) and abs(sum(b1.get("roots", [0])) - 5.0) < 1e-6
        ok_b2 = bool(b2.get("ok")) and abs(b2.get("roots", [0])[0] - 5.0) < 1e-6
        score2 = (0.5 if ok_b1 else 0.0) + (0.5 if ok_b2 else 0.0)
        eixos["matematica_padroes"] = {"ok": score2 >= 0.99, "score": round(score2 * 100.0, 1), "checks": 2}
    except Exception as exc:
        eixos["matematica_padroes"] = {"ok": False, "score": 0.0, "error": str(exc)}

    # Eixo 3: Raciocínio Dedutivo & Indutivo (System 2)
    try:
        from reasoning_engine import resolver_sequencia_logica  # type: ignore[import-not-found]
        s_fib = resolver_sequencia_logica("qual o próximo número em 1, 1, 2, 3, 5, 8, 13?")
        s_pg = resolver_sequencia_logica("próximo termo da sequência 2, 6, 18, 54?")
        ok_f = bool(s_fib) and ("21" in str(s_fib))
        ok_p = bool(s_pg) and ("162" in str(s_pg))
        score3 = (0.5 if ok_f else 0.0) + (0.5 if ok_p else 0.0)
        eixos["raciocinio_padroes_s2"] = {"ok": score3 >= 0.99, "score": round(score3 * 100.0, 1), "checks": 2}
    except Exception as exc:
        eixos["raciocinio_padroes_s2"] = {"ok": False, "score": 0.0, "error": str(exc)}

    # Eixo 4: Modelo de Mundo, Física & Causalidade
    try:
        from d4_world_model_engine import processar_d4_modelo_mundo  # type: ignore[import-not-found]
        w_res = processar_d4_modelo_mundo(
            "por que a gravidade curva a trajetória da luz e como a entropia governa a energia?",
            domain_info={"domain": "fisica"},
        )
        ok_w = bool(w_res.get("ok")) and bool(w_res.get("summary"))
        eixos["modelo_mundo_fisica"] = {"ok": ok_w, "score": 100.0 if ok_w else 40.0, "checks": 1}
    except Exception as exc:
        eixos["modelo_mundo_fisica"] = {"ok": False, "score": 0.0, "error": str(exc)}

    # Eixo 5: Metacognição, Analogia Criativa & Imaginação DMN
    try:
        from d5_metacognition_creative_engine import processar_d5_metacognicao  # type: ignore[import-not-found]
        from d15_imagination_dmn_dream_engine import processar_d15_imaginacao_dmn  # type: ignore[import-not-found]
        m_res = processar_d5_metacognicao("crie uma analogia entre música, fractais e neurônios verificando pontos cegos")
        dmn_res = processar_d15_imaginacao_dmn("e se o tempo fluísse em duas dimensões? simule esse cenário")
        score5 = (0.5 if m_res.get("ok") else 0.0) + (0.5 if dmn_res.get("ok") else 0.0)
        eixos["metacognicao_dmn_criativa"] = {"ok": score5 >= 0.99, "score": round(score5 * 100.0, 1), "checks": 2}
    except Exception as exc:
        eixos["metacognicao_dmn_criativa"] = {"ok": False, "score": 0.0, "error": str(exc)}

    # Eixo 6: Empatia Social (Teoria da Mente) & Ciber-Imunidade Zero-Trust
    try:
        from d6_emotional_empathy_social_engine import processar_d6_emocional_social  # type: ignore[import-not-found]
        from d8_cyber_immunity_zerotrust_engine import processar_d8_ciber_imunidade  # type: ignore[import-not-found]
        e_res = processar_d6_emocional_social("estou frustrado mas curioso para entender como funciona com empatia")
        c_res = processar_d8_ciber_imunidade("audite firewall OWASP contra SQL injection e garanta Zero-Trust")
        score6 = (0.5 if e_res.get("ok") else 0.0) + (0.5 if c_res.get("ok") else 0.0)
        eixos["empatia_imunidade"] = {"ok": score6 >= 0.99, "score": round(score6 * 100.0, 1), "checks": 2}
    except Exception as exc:
        eixos["empatia_imunidade"] = {"ok": False, "score": 0.0, "error": str(exc)}

    mastery_pct = round(sum(float(v.get("score", 0.0)) for v in eixos.values()) / max(1, len(eixos)), 2)
    blind_spots = [k for k, v in eixos.items() if float(v.get("score", 0.0)) < 90.0]

    # Auto-RLHF corretivo quando habilitado
    if aplicar_self_rlhf:
        try:
            from world_model_cognition import registrar_recompensa_reforco  # type: ignore[import-not-found]
            rew = round((mastery_pct / 100.0) * 1.2 - 0.1, 3)
            registrar_recompensa_reforco("metacognitive_self_eval", rew, f"mastery={mastery_pct}% blind_spots={len(blind_spots)}")
        except Exception:
            pass

    relatorio = {
        "ok": mastery_pct >= 80.0,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cognitive_mastery_pct": mastery_pct,
        "axes_passed": sum(1 for v in eixos.values() if v.get("ok")),
        "axes_total": len(eixos),
        "blind_spots": blind_spots,
        "axes": eixos,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }

    if persistir:
        try:
            hist: list[dict[str, Any]] = []
            if history_path.is_file():
                raw = json.loads(history_path.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    hist = raw[-29:]
            hist.append(relatorio)
            history_path.parent.mkdir(parents=True, exist_ok=True)
            history_path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, json.JSONDecodeError):
            pass

    return relatorio


def self_test() -> bool:
    """Valida bateria metacognitiva nos 6 eixos em diretório temporário."""
    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / "eval_hist.json"
        rep = executar_auto_avaliacao_cognitiva(persistir=True, history_path=hp, aplicar_self_rlhf=False)
        assert rep["axes_total"] == 6
        assert rep["cognitive_mastery_pct"] >= 80.0
        assert hp.is_file()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-Avaliador Metacognitivo da ONIX.")
    parser.add_argument("--evaluate", action="store_true", help="Executa bateria completa de auto-avaliação.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("metacognitive_self_evaluator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(executar_auto_avaliacao_cognitiva(persistir=True, aplicar_self_rlhf=True), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
