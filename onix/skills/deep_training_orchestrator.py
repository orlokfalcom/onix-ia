#!/usr/bin/env python3
"""
ONIX Skill — Orquestrador Multi-Motor de Treinamento Profundo (deep_training_orchestrator.py)

Unifica e executa TODOS os 10 motores cognitivos e evolutivos da ONIX em um
pipeline coordenado de treinamento profundo (100% Python stdlib):
  1. Motor de Disco & GraphRAG (`disk_trainer` + `knowledge_graph`)
  2. Motor de Memória Semântica (`semantic_memory`)
  3. Motor Enciclopédico Wikipedia (`wikipedia_learner`)
  4. Motor Global de Notícias & Ciência (`global_news_knowledge_absorber`)
  5. Motor de Evolução Cruzada Multi-IA (`ai_cross_evolution`)
  6. Motor de Curadoria de Dados & RLHF (`ai_mastery_engine`)
  7. Motor de Aprendizado por Reforço & Modelo de Mundo (`world_model_cognition`)
  8. Motor de Calibração Lógica, Matemática & BNCC (`formal_logic_engine` + `bncc_math_analyzer`)
  9. Motor Connectoma 256 Camadas 4D & Replay 6D (`interlaced_neural_core` D0..D5)
 10. Motor de Neuroplasticidade Total & Defesa Cibernética (`neuroplasticity_hub` + `threat_intel_defense`)

Uso CLI:
  python onix/skills/deep_training_orchestrator.py --train
  python onix/skills/deep_training_orchestrator.py --train --online
  python onix/skills/deep_training_orchestrator.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
REPORT_FILE = MEMORY_DIR / "deep_training_report.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

_TRAIN_TRIGGER_RE = re.compile(
    r"\b(trein(ar|e)\s+(a\s+|o\s+)?onix|treinamento\s+profundo|executar\s+treinamento|aprimorar\s+treinamento|rodar\s+motores\s+de\s+treino)\b",
    re.IGNORECASE,
)


def executar_treinamento_profundo(
    incluir_online: bool = False,
    raiz_disco: Optional[Path] = None,
    max_files_disco: int = 350,
    exportar_mapa: bool = True,
) -> dict[str, Any]:
    """
    Executa o ciclo completo de treinamento profundo em todos os 10 motores da ONIX,
    fazendo replay Hebbiano nas 6 dimensões (D0..D5) do Connectoma 256 camadas.
    """
    t0 = time.perf_counter()
    motores: dict[str, dict[str, Any]] = {}

    # Motor 1: Disco & GraphRAG
    try:
        from disk_trainer import detectar_raiz_disco, treinar_com_disco  # type: ignore[import-not-found]
        alvo = raiz_disco if raiz_disco is not None else BASE_DIR
        tr = treinar_com_disco(raiz=alvo, max_files=max_files_disco)
        motores["motor_01_disco_graphrag"] = {
            "ok": True,
            "files_indexed": tr.get("files_total_indexed", 0),
            "files_updated": tr.get("files_new_or_updated", 0),
        }
    except Exception as exc:
        motores["motor_01_disco_graphrag"] = {"ok": False, "error": str(exc)}

    # Motor 2: Memória Semântica Vetorial
    try:
        from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
        sem = SemanticMemory(use_ollama=False)
        sem.adicionar(
            "Ciclo de treinamento profundo multi-motor executado para consolidar conhecimento e sinapses 256D.",
            tags=["treinamento_profundo", "connectoma_256", "fluxo_6d"],
        )
        motores["motor_02_memoria_semantica"] = {"ok": True, "records_est": sem.contar() if hasattr(sem, "contar") else "ativo"}
    except Exception as exc:
        motores["motor_02_memoria_semantica"] = {"ok": False, "error": str(exc)}

    # Motor 3: Enciclopédia Wikipedia
    try:
        from wikipedia_learner import aprender_lote_wikipedia, estatisticas_wiki  # type: ignore[import-not-found]
        learned_now = 0
        if incluir_online:
            w_lot = aprender_lote_wikipedia(limite=20, expandir_relacionados=True)
            learned_now = int(w_lot.get("learned_now", 0))
        st_w = estatisticas_wiki()
        motores["motor_03_wikipedia"] = {
            "ok": True,
            "learned_now": learned_now,
            "total_articles": st_w.get("total_articles", 0),
            "domains": len(st_w.get("domains", {})),
        }
    except Exception as exc:
        motores["motor_03_wikipedia"] = {"ok": False, "error": str(exc)}

    # Motor 4: Notícias & Ciência Global
    try:
        from global_news_knowledge_absorber import LEDGER_FILE as GL_FILE, absorver_conhecimento_global  # type: ignore[import-not-found]
        if incluir_online:
            gl = absorver_conhecimento_global(timeout_s=6.0, max_per_feed=5)
        elif GL_FILE.is_file():
            gl = json.loads(GL_FILE.read_text(encoding="utf-8"))
        else:
            gl = {"total_stored": 0, "sources_active": 0}
        motores["motor_04_noticias_ciencia_global"] = {
            "ok": True,
            "total_stored": gl.get("total_stored", 0),
            "sources_active": gl.get("sources_active", 0),
        }
    except Exception as exc:
        motores["motor_04_noticias_ciencia_global"] = {"ok": False, "error": str(exc)}

    # Motor 5: Evolução Cruzada Multi-IA
    try:
        from ai_cross_evolution import LEDGER_FILE as AI_FILE, evoluir_com_outras_ias  # type: ignore[import-not-found]
        if incluir_online:
            ai = evoluir_com_outras_ias(timeout_s=6.5)
        elif AI_FILE.is_file():
            ai = json.loads(AI_FILE.read_text(encoding="utf-8"))
        else:
            ai = {"discoveries_count": 0, "absorbed_traits": []}
        tr_list = ai.get("absorbed_traits", [])
        motores["motor_05_evolucao_cruzada_ias"] = {
            "ok": True,
            "discoveries": ai.get("discoveries_count", 0),
            "traits": len(tr_list) if isinstance(tr_list, (list, tuple, set, dict)) else 0,
        }
    except Exception as exc:
        motores["motor_05_evolucao_cruzada_ias"] = {"ok": False, "error": str(exc)}

    # Motor 6: Curadoria de Dados & RLHF Local
    try:
        from ai_mastery_engine import curar_qualidade_dados  # type: ignore[import-not-found]
        cur = curar_qualidade_dados()
        motores["motor_06_curadoria_rlhf"] = {
            "ok": True,
            "records_clean": cur.get("records_clean", 0),
            "quality_pct": cur.get("data_quality_score_pct", 100.0),
        }
    except Exception as exc:
        motores["motor_06_curadoria_rlhf"] = {"ok": False, "error": str(exc)}

    # Motor 7: Aprendizado por Reforço & Modelo de Mundo
    try:
        from world_model_cognition import registrar_recompensa_reforco  # type: ignore[import-not-found]
        rl = registrar_recompensa_reforco("deep_training_orchestrator", 1.0, "Treinamento profundo multi-motor")
        motores["motor_07_modelo_mundo_rl"] = {"ok": True, "samples": rl.get("samples", 0), "avg_reward": rl.get("avg_reward", 1.0)}
    except Exception as exc:
        motores["motor_07_modelo_mundo_rl"] = {"ok": False, "error": str(exc)}

    # Motor 8: Calibração Lógica Formal, Matemática & BNCC
    try:
        from formal_logic_engine import resolver_sat_proposicional  # type: ignore[import-not-found]
        from bncc_math_analyzer import resolver_bhaskara  # type: ignore[import-not-found]
        sat_ok = bool(resolver_sat_proposicional("((A -> B) & A) -> B").get("tautology", False))
        math_ok = bool(resolver_bhaskara(1, -5, 6).get("ok", False))
        motores["motor_08_logica_matematica_bncc"] = {"ok": sat_ok and math_ok, "sat": sat_ok, "math": math_ok}
    except Exception as exc:
        motores["motor_08_logica_matematica_bncc"] = {"ok": False, "error": str(exc)}

    # Motor 9: Replay Hebbiano 6D & Motores Dedicados (D0..D5) no Connectoma 256 Camadas
    try:
        from d0_semantic_engine import treinar_d0  # type: ignore[import-not-found]
        from d1_logic_causal_engine import treinar_d1  # type: ignore[import-not-found]
        from d2_temporal_context_engine import treinar_d2  # type: ignore[import-not-found]
        from d3_executive_ethics_engine import treinar_d3  # type: ignore[import-not-found]
        from d4_world_model_engine import treinar_d4  # type: ignore[import-not-found]
        from d5_metacognition_creative_engine import treinar_d5  # type: ignore[import-not-found]
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]

        d_calib = [treinar_d0(), treinar_d1(), treinar_d2(), treinar_d3(), treinar_d4(), treinar_d5()]
        last_tel = executar_rede_100_camadas("calibração global 6D D0 D1 D2 D3 D4 D5", atualizar_plasticidade=True)
        motores["motor_09_connectoma_256_replay_6d"] = {
            "ok": all(bool(x.get("ok")) for x in d_calib),
            "d0_d5_engines_trained": len(d_calib),
            "layers": last_tel.get("layers_traversed", 256),
            "synapses": last_tel.get("interlaced_synapses", 65536),
            "mean_activation": last_tel.get("mean_activation", 0.0),
            "tesseract_4d_coherence": last_tel.get("tesseract_4d_coherence", 0.0),
        }
    except Exception as exc:
        motores["motor_09_connectoma_256_replay_6d"] = {"ok": False, "error": str(exc)}

    # Motor 10: Neuroplasticidade Total & Auditoria Cibernética AST
    try:
        from neuroplasticity_hub import executar_ciclo_neuroplasticidade_total  # type: ignore[import-not-found]
        from threat_intel_defense import auditar_vulnerabilidades_codigo  # type: ignore[import-not-found]
        hub = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=exportar_mapa)
        ast_rep = auditar_vulnerabilidades_codigo(SKILLS_DIR)
        motores["motor_10_neuroplasticidade_seguranca"] = {
            "ok": hub.get("integration_pct", 0.0) == 100.0 and ast_rep.get("findings_count", 1) == 0,
            "hub_integration_pct": hub.get("integration_pct", 0.0),
            "ast_findings": ast_rep.get("findings_count", 0),
        }
    except Exception as exc:
        motores["motor_10_neuroplasticidade_seguranca"] = {"ok": False, "error": str(exc)}

    saudaveis = sum(1 for v in motores.values() if v.get("ok"))
    relatorio = {
        "ok": saudaveis == len(motores),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": "online+offline" if incluir_online else "offline_deep",
        "engines_total": len(motores),
        "engines_healthy": saudaveis,
        "training_score_pct": round((saudaveis / max(1, len(motores))) * 100.0, 1),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "engines": motores,
    }
    try:
        REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
        REPORT_FILE.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
    return relatorio


def responder_treinamento_se_aplicavel(texto: str) -> Optional[str]:
    """Permite acionar o Treinamento Profundo Multi-Motor diretamente pelo chat."""
    if not _TRAIN_TRIGGER_RE.search(texto or ""):
        return None
    online = any(k in (texto or "").lower() for k in ("online", "internet", "web", "global"))
    rep = executar_treinamento_profundo(incluir_online=online, max_files_disco=250, exportar_mapa=True)
    linhas = [
        f"**Treinamento Profundo Multi-Motor Concluído** (`{rep['engines_healthy']}/{rep['engines_total']}` motores • `{rep['training_score_pct']}%` • `{rep['latency_ms']} ms`)",
    ]
    for nome, info in rep["engines"].items():
        status = "OK" if info.get("ok") else f"FALHA ({info.get('error', '')})"
        linhas.append(f"- `{nome}`: **{status}**")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida todos os 10 motores do Orquestrador de Treinamento Profundo."""
    rep = executar_treinamento_profundo(incluir_online=False, max_files_disco=80, exportar_mapa=False)
    assert rep["engines_total"] == 10
    assert rep["engines_healthy"] == 10
    assert rep["training_score_pct"] == 100.0
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Orquestrador Multi-Motor de Treinamento Profundo da ONIX.")
    parser.add_argument("--train", action="store_true", help="Executa treinamento completo nos 10 motores.")
    parser.add_argument("--online", action="store_true", help="Inclui coleta online (Wikipedia, Notícias, Ciência, IAs).")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("deep_training_orchestrator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    rep = executar_treinamento_profundo(incluir_online=args.online, exportar_mapa=True)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
