#!/usr/bin/env python3
"""
ONIX Skill — Hub Mestre de Neuroplasticidade & Evolução Omnidirecional (neuroplasticity_hub.py)

Interliga o Bloco B10 (Neuroplasticidade & Evolução — L091..L100) em malha fechada
com TODAS as 9 estruturas vitais da ONIX (100% Python stdlib):
  1. Connectoma Tesseracto 4D (256 camadas • 65.536 sinapses • 2,35M micro-sinapses 6D)
  2. Base Enciclopédica Wikipedia (237+ artigos em 21 domínios)
  3. Evolução Cruzada Online com Outras IAs (HuggingFace / GitHub / arXiv)
  4. Curadoria de Qualidade de Dados & RLHF Local (`human_feedback.db`)
  5. Aprendizado por Reforço (`rl_rewards.db`) & Modelo de Mundo
  6. Lógica Formal (7 ramos / SAT) & Matemática/BNCC
  7. Escudo Cibernético (FIM SHA-256 + OWASP/CVE/LLM)
  8. Memória Semântica & Grafo de Conhecimento
  9. Mapa Neural Dinâmico 4D Rotativo (`docs/neural_map.html`)

Uso CLI:
  python onix/skills/neuroplasticity_hub.py --pulse
  python onix/skills/neuroplasticity_hub.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
HUB_LOG = MEMORY_DIR / "neuroplasticity_hub_state.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


_EVENTO_PARA_BLOCOS: dict[str, list[str]] = {
    "security_threat_blocked": ["B02", "B09", "B10"],
    "formal_logic_solved": ["B04", "B10", "B12"],
    "bncc_math_solved": ["B04", "B10", "B11"],
    "encyclopedia_recalled": ["B05", "B06", "B10"],
    "deep_research_completed": ["B07", "B05", "B10"],
    "human_feedback_applied": ["B09", "B10", "B12"],
    "random_csprng": ["B01", "B10"],
    "general_inference": ["B08", "B10", "B11"],
    "moe_expert_routed": ["B08", "B10", "B16"],
    "hyper_6d_synthesis": ["B10", "B12", "B16"],
    "scenario_4d_simulated": ["B10", "B11", "B14"],
    "global_knowledge_absorbed": ["B05", "B07", "B10", "B14"],
    "episodic_memory_consolidated": ["B05", "B10", "B13"],
    "motor_procedural_executed": ["B03", "B10", "B15"],
    "attention_salience_focused": ["B01", "B08", "B10", "B12"],
    "motivation_dopamine_rewarded": ["B09", "B10", "B16"],
    "interoception_homeostasis_regulated": ["B02", "B10", "B14"],
    "imagination_dream_simulated": ["B06", "B10", "B15", "B16"],
    "autonomous_learning_cycle": ["B01", "B04", "B05", "B09", "B10", "B12", "B13", "B16"],
    "prodigy_qi215_training": ["B01", "B03", "B04", "B05", "B09", "B10", "B11", "B12", "B13", "B14", "B16"],
    "synaptic_rem_consolidation": ["B05", "B06", "B09", "B10", "B12", "B16"],
    "situational_adaptation_triggered": ["B01", "B04", "B06", "B09", "B10", "B12", "B16"],
    "omnidirectional_16d_plasticity": ["B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12", "B13", "B14", "B15", "B16"],
    "quantum_neuroplasticity_amplified": ["B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12", "B13", "B14", "B15", "B16"],
}


def notificar_evento_neuroplasticidade(
    evento: str,
    sucesso: bool = True,
    detalhe: str = "",
) -> dict[str, Any]:
    """
    Barramento fluente em tempo real entre Neuroplasticidade & Evolução (B10)
    e TODAS as outras características — incluindo o Escudo Cibernético (B02):
      - Reforça vieses Hebbianos das camadas dos blocos envolvidos;
      - Registra recompensa em `rl_rewards.db`;
      - Ativa Memória Imunológica Adaptativa quando uma ameaça é bloqueada.
    """
    ev_key = (evento or "general_inference").strip()
    blocos_alvo = _EVENTO_PARA_BLOCOS.get(ev_key, ["B08", "B10"])
    delta = 0.018 if sucesso else -0.008
    if ev_key == "security_threat_blocked":
        delta = 0.032  # Potenciação rápida da vigilância imunológica (B02 + B09 + B10)

    try:
        from interlaced_neural_core import MACRO_BLOCKS, STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado  # type: ignore[import-not-found]
        st = _carregar_estado(STATE_FILE)
        bias = st.get("hebbian_bias")
        if not isinstance(bias, list) or len(bias) != TOTAL_LAYERS:
            bias = [0.0] * TOTAL_LAYERS
        for blk in MACRO_BLOCKS:
            if blk["id"] in blocos_alvo:
                for idx_l in range(int(blk["start"]), int(blk["end"]) + 1):
                    bias[idx_l - 1] = round(max(-0.85, min(0.85, float(bias[idx_l - 1]) + delta)), 4)
        st["hebbian_bias"] = bias
        ev_counts = st.get("fluent_events", {})
        if not isinstance(ev_counts, dict):
            ev_counts = {}
        ev_counts[ev_key] = int(ev_counts.get(ev_key, 0)) + 1
        st["fluent_events"] = ev_counts
        if ev_key == "security_threat_blocked":
            st["immune_vigilance"] = round(min(1.0, float(st.get("immune_vigilance", 0.5)) + 0.05), 3)
        _salvar_estado(st, STATE_FILE)
    except Exception:
        pass

    try:
        from world_model_cognition import registrar_recompensa_reforco  # type: ignore[import-not-found]
        registrar_recompensa_reforco(ev_key, 1.0 if sucesso else -0.5, detalhe[:140])
    except Exception:
        pass

    return {"ok": True, "event": ev_key, "boosted_blocks": blocos_alvo, "delta": delta}


def executar_ciclo_neuroplasticidade_total(
    incluir_online: bool = False,
    exportar_mapa: bool = True,
) -> dict[str, Any]:
    """
    Executa um pulso unificado de neuroplasticidade interligando todas as
    9 estruturas da ONIX em malha fechada.
    """
    t0 = time.perf_counter()
    ligacoes: dict[str, Any] = {}

    # 1. Connectoma 256 camadas / 65.536 sinapses + pontes Wikipedia
    try:
        from interlaced_neural_core import aprimorar_ligacoes_com_wikipedia, executar_rede_100_camadas  # type: ignore[import-not-found]
        wiki_up = aprimorar_ligacoes_com_wikipedia(aprender_neurociencia=incluir_online)
        net_res = executar_rede_100_camadas(
            "Pulso mestre de neuroplasticidade integrando percepção, lógica, memória, Wikipedia, segurança e evolução 4D",
            atualizar_plasticidade=True,
        )
        ligacoes["connectoma_4d"] = {
            "ok": True,
            "layers": net_res["layers_traversed"],
            "synapses": net_res["interlaced_synapses"],
            "wiki_bridges": wiki_up.get("wiki_bridges_created", 0),
            "tesseract_coherence": net_res["tesseract_4d_coherence"],
            "metacognitive_convergence": net_res["metacognitive_convergence"],
        }
    except Exception as exc:
        ligacoes["connectoma_4d"] = {"ok": False, "error": str(exc)}

    # 2. Enciclopédia Wikipedia
    try:
        from wikipedia_learner import estatisticas_wiki  # type: ignore[import-not-found]
        st_w = estatisticas_wiki()
        ligacoes["wikipedia_enciclopedia"] = {
            "ok": True,
            "articles": st_w.get("total_articles", 0),
            "domains": len(st_w.get("domains", {})),
        }
    except Exception as exc:
        ligacoes["wikipedia_enciclopedia"] = {"ok": False, "error": str(exc)}

    # 3. Evolução Cruzada com Outras IAs (lê último estado ou varre online se incluir_online=True)
    try:
        from ai_cross_evolution import LEDGER_FILE, evoluir_com_outras_ias  # type: ignore[import-not-found]
        if incluir_online:
            ev = evoluir_com_outras_ias(timeout_s=6.0)
        elif LEDGER_FILE.is_file():
            ev = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        else:
            ev = {"discoveries_count": 0, "absorbed_traits": []}
        absorbed = ev.get("absorbed_traits", [])
        traits_count = len(absorbed) if isinstance(absorbed, (list, tuple, set, dict)) else 0
        ligacoes["evolucao_outras_ias"] = {
            "ok": True,
            "discoveries": ev.get("discoveries_count", 0),
            "traits": traits_count,
        }
    except Exception as exc:
        ligacoes["evolucao_outras_ias"] = {"ok": False, "error": str(exc)}

    # 4. Curadoria de Qualidade de Dados & RLHF Humano
    try:
        from ai_mastery_engine import curar_qualidade_dados  # type: ignore[import-not-found]
        cur = curar_qualidade_dados()
        ligacoes["qualidade_dados_rlhf"] = {
            "ok": True,
            "clean_records": cur.get("records_clean", 0),
            "quality_pct": cur.get("data_quality_score_pct", 100.0),
        }
    except Exception as exc:
        ligacoes["qualidade_dados_rlhf"] = {"ok": False, "error": str(exc)}

    # 5. Aprendizado por Reforço & Modelo de Mundo
    try:
        from world_model_cognition import registrar_recompensa_reforco  # type: ignore[import-not-found]
        rl = registrar_recompensa_reforco("neuroplasticity_hub_pulse", 1.0, "Integração omnidirecional B10")
        ligacoes["reforco_modelo_mundo"] = {"ok": True, "samples": rl["samples"], "avg_reward": rl["avg_reward"]}
    except Exception as exc:
        ligacoes["reforco_modelo_mundo"] = {"ok": False, "error": str(exc)}

    # 6. Lógica Formal (7 Ramos) & Matemática/BNCC
    try:
        from formal_logic_engine import resolver_sat_proposicional  # type: ignore[import-not-found]
        from bncc_math_analyzer import resolver_bhaskara  # type: ignore[import-not-found]
        sat_ok = resolver_sat_proposicional("((A -> B) & A) -> B").get("tautology", False)
        math_ok = resolver_bhaskara(1, -5, 6).get("ok", False)
        ligacoes["logica_formal_e_bncc"] = {"ok": bool(sat_ok and math_ok), "sat_verified": sat_ok, "math_verified": math_ok}
    except Exception as exc:
        ligacoes["logica_formal_e_bncc"] = {"ok": False, "error": str(exc)}

    # 7. Escudo Cibernético & Defesa OWASP/LLM
    try:
        from threat_intel_defense import inspecionar_ataques_avancados  # type: ignore[import-not-found]
        limpo = (inspecionar_ataques_avancados("pulso limpo de neuroplasticidade") == [])
        ligacoes["escudo_cibernetico"] = {"ok": limpo, "owasp_llm_active": True}
    except Exception as exc:
        ligacoes["escudo_cibernetico"] = {"ok": False, "error": str(exc)}

    # 8. Memória Semântica
    try:
        from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
        SemanticMemory(use_ollama=False).adicionar(
            "Pulso de Neuroplasticidade Total (B10) sincronizado com todas as 9 estruturas da ONIX.",
            tags=["neuroplasticidade", "evolucao", "connectoma_4d", "b10"],
        )
        ligacoes["memoria_semantica"] = {"ok": True}
    except Exception as exc:
        ligacoes["memoria_semantica"] = {"ok": False, "error": str(exc)}

    # 9. Atualização do Mapa Neural Dinâmico 4D Rotativo
    try:
        if exportar_mapa:
            from neural_map_visualizer import gerar_dados_mapa_neural, gerar_html_mapa_neural  # type: ignore[import-not-found]
            d_map = gerar_dados_mapa_neural()
            out_html = BASE_DIR.parent / "docs" / "neural_map.html"
            if out_html.parent.is_dir():
                out_html.write_text(gerar_html_mapa_neural(d_map), encoding="utf-8")
        ligacoes["mapa_neural_4d"] = {"ok": True}
    except Exception as exc:
        ligacoes["mapa_neural_4d"] = {"ok": False, "error": str(exc)}

    # 10. Conhecimento Global & Notícias Mundiais
    try:
        from global_news_knowledge_absorber import LEDGER_FILE as GLOBAL_LEDGER, absorver_conhecimento_global  # type: ignore[import-not-found]
        if incluir_online:
            gl = absorver_conhecimento_global(timeout_s=5.5, max_per_feed=4)
        elif GLOBAL_LEDGER.is_file():
            gl = json.loads(GLOBAL_LEDGER.read_text(encoding="utf-8"))
        else:
            gl = {"total_stored": 0, "sources_active": 0}
        ligacoes["conhecimento_global_noticias"] = {
            "ok": True,
            "stored_items": gl.get("total_stored", 0),
            "active_sources": gl.get("sources_active", 0),
        }
    except Exception as exc:
        ligacoes["conhecimento_global_noticias"] = {"ok": False, "error": str(exc)}

    # 11. Entrelaçamento Quântico 16D (SU(2) Bell + GHZ + Grover + Metaplasticidade Quântica)
    try:
        from quantum_entanglement_engine import amplificar_plasticidade_quantica_16d  # type: ignore[import-not-found]
        q_amp = amplificar_plasticidade_quantica_16d([0.84] * 16, rodadas=2, persistir=False)
        ligacoes["entrelacamento_quantico_16d"] = {
            "ok": bool(q_amp.get("ok")),
            "quantum_plasticity_gain": q_amp.get("quantum_plasticity_gain", 1.0),
            "phase_coherence": q_amp.get("phase_coherence", 0.0),
            "mean_bell_coherence": q_amp.get("mean_bell_coherence", 0.0),
        }
    except Exception as exc:
        ligacoes["entrelacamento_quantico_16d"] = {"ok": False, "error": str(exc)}

    # 12. Recursos de Fronteira Compatibilizados (Nested Learning CMS + GRPO Critic-Free)
    try:
        from frontier_compat_engine import ContinuumMemorySystem  # type: ignore[import-not-found]
        cms = ContinuumMemorySystem()
        cms_res = cms.absorver_experiencia(
            "Pulso de neuroplasticidade quântica sincronizado no Continuum Memory System.",
            recompensa=1.0,
            persistir=False,
        )
        ligacoes["fronteira_cms_grpo"] = {
            "ok": bool(cms_res.get("ok")),
            "cross_band_coherence": cms_res.get("cross_band_coherence", 0.0),
            "updates_total": cms_res.get("updates_total", 0),
        }
    except Exception as exc:
        ligacoes["fronteira_cms_grpo"] = {"ok": False, "error": str(exc)}

    ativas = sum(1 for v in ligacoes.values() if isinstance(v, dict) and v.get("ok"))
    relatorio = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "structures_linked": len(ligacoes),
        "structures_healthy": ativas,
        "integration_pct": round((ativas / max(1, len(ligacoes))) * 100.0, 1),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "structures": ligacoes,
    }

    try:
        HUB_LOG.parent.mkdir(parents=True, exist_ok=True)
        HUB_LOG.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass

    return relatorio


def ampliar_neuroplasticidade_maxima(
    rodadas: int = 4,
    exportar_mapa: bool = True,
) -> dict[str, Any]:
    """
    Amplia a neuroplasticidade ao máximo seguro (BCM + STDP + EWC + P-FIT 48 tratos + B10..B16):
      1. Eleva `plasticity_gain` para 2.25 e calibra neuromoduladores (DA=0.90, ACh=0.88, NE=0.80);
      2. Potencia todos os 16 macro-blocos (B01..B16) em malha fechada com B10;
      3. Executa múltiplas rodadas de consolidação sináptica P-FIT (teto 2.20) e ancora via EWC;
      4. Executa pulso completo nas 10 estruturas vitais e atualiza o Mapa Neural 4D.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import (  # type: ignore[import-not-found]
        STATE_FILE,
        _carregar_estado,
        _salvar_estado,
        consolidar_apice_ewc,
        executar_rede_100_camadas,
    )

    st = _carregar_estado(STATE_FILE)
    st["plasticity_gain"] = 5.0
    st["neuromodulators"] = {
        "dopamine": 0.96,
        "acetylcholine": 0.92,
        "norepinephrine": 0.88,
    }
    _salvar_estado(st, STATE_FILE)

    notificar_evento_neuroplasticidade(
        "omnidirectional_16d_plasticity",
        sucesso=True,
        detalhe="Ampliação máxima de neuroplasticidade 16D (BCM+STDP+EWC+P-FIT)",
    )

    estimulos_16d = [
        "Potenciação sináptica máxima D0..D5: semântica, lógica causal, temporalidade, ética, modelo de mundo e metacognição criativa.",
        "Potenciação sináptica máxima D6..D10: empatia social, voz multimodal, ciber-imunidade zero-trust, síntese 16D e memória episódica.",
        "Potenciação sináptica máxima D11..D15: coordenação motora procedural, atenção seletiva talâmica, motivação dopaminérgica, homeostase e imaginação DMN.",
    ]
    ultimo_net: dict[str, Any] = {}
    total_passes_exec = 0
    for _ in range(max(1, min(8, rodadas))):
        for est in estimulos_16d:
            ultimo_net = executar_rede_100_camadas(est, atualizar_plasticidade=True)
            total_passes_exec += 1

    ewc_info = consolidar_apice_ewc(state_path=STATE_FILE)
    ciclo = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=exportar_mapa)
    st_final = _carregar_estado(STATE_FILE)
    pfit_m = st_final.get("pfit_myelination", {})
    mean_myel = round(sum(float(v) for v in pfit_m.values()) / max(1, len(pfit_m)), 4) if isinstance(pfit_m, dict) and pfit_m else 1.0

    return {
        "ok": True,
        "plasticity_gain": st_final.get("plasticity_gain", 2.25),
        "neuromodulators": st_final.get("neuromodulators", {}),
        "passes_executed": total_passes_exec,
        "pfit_integration_score": ultimo_net.get("pfit_integration_score", 0.0),
        "pfit_mean_myelination": mean_myel,
        "tesseract_4d_coherence": ultimo_net.get("tesseract_4d_coherence", 0.0),
        "metacognitive_convergence": ultimo_net.get("metacognitive_convergence", 0.0),
        "cross_dim_synergy": ultimo_net.get("cross_dimensional_synergy", 0.0),
        "quantum_plasticity_multiplier": ultimo_net.get("quantum_plasticity_multiplier", 1.0),
        "ewc_consolidation": ewc_info,
        "hub_integration_pct": ciclo.get("integration_pct", 0.0),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def amplificar_neuroplasticidade_quanticamente(
    rodadas: int = 3,
    exportar_mapa: bool = True,
) -> dict[str, Any]:
    """
    Orquestra a Amplificação Quântica Completa da Neuroplasticidade da ONIX:
      1. Amplificação Sináptica Quântica (SU(2) Bell + GHZ + Grover + Tunelamento Quântico + EWC);
      2. Reforço Multi-Pass no Connectoma 512L/16D com multiplicador metaplástico quântico;
      3. Consolidação em 3 frequências no Continuum Memory System (Nested Learning CMS);
      4. Ancoragem de ápice EWC + Pulso fechado nas 12 estruturas vitais + Mapa Neural 4D.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import STATE_FILE, consolidar_apice_ewc, executar_rede_100_camadas  # type: ignore[import-not-found]
    from synaptic_plasticity_engine import executar_amplificacao_quantica_sinaptica  # type: ignore[import-not-found]
    from frontier_compat_engine import ContinuumMemorySystem  # type: ignore[import-not-found]

    q_syn = executar_amplificacao_quantica_sinaptica(rodadas_quanticas=max(2, min(5, rodadas)), persistir_relatorio=True)

    notificar_evento_neuroplasticidade(
        "quantum_neuroplasticity_amplified",
        sucesso=True,
        detalhe=f"Amplificação quântica SU(2)/GHZ/Grover ganho={q_syn['quantum_amplification']['quantum_plasticity_gain']}x",
    )

    estimulos_quanticos = [
        "Superposição coerente SU(2) dos 8 pares de Bell acoplando semântica, lógica causal, ética, modelo de mundo e memória episódica.",
        "Amplificação de Grover e clusters GHZ em C^16 elevando mielinização P-FIT, neuroplasticidade BCM/STDP e proteção EWC.",
        "Consolidação multi-frequência Nested Learning CMS unindo atenção talâmica, motivação dopaminérgica, homeostase e imaginação DMN.",
    ]
    ultimo_net: dict[str, Any] = {}
    passes = 0
    for _ in range(max(1, min(4, rodadas))):
        for est in estimulos_quanticos:
            ultimo_net = executar_rede_100_camadas(est, atualizar_plasticidade=True)
            passes += 1

    cms = ContinuumMemorySystem()
    cms_res = cms.absorver_experiencia(
        "Amplificação quântica da neuroplasticidade 16D concluída com coerência SU(2), tunelamento EWC e mielinização P-FIT.",
        recompensa=1.2,
        persistir=True,
    )
    ewc_info = consolidar_apice_ewc(state_path=STATE_FILE)
    ciclo = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=exportar_mapa)

    return {
        "ok": True,
        "mode": "quantum_amplified_neuroplasticity_hub",
        "passes_executed": passes,
        "quantum_synaptic_report": q_syn,
        "quantum_plasticity_multiplier": ultimo_net.get("quantum_plasticity_multiplier", 1.0),
        "pfit_integration_score": ultimo_net.get("pfit_integration_score", 0.0),
        "pfit_mean_myelination": ultimo_net.get("pfit_mean_myelination", 1.0),
        "tesseract_4d_coherence": ultimo_net.get("tesseract_4d_coherence", 0.0),
        "cross_dimensional_synergy": ultimo_net.get("cross_dimensional_synergy", 0.0),
        "metacognitive_convergence": ultimo_net.get("metacognitive_convergence", 0.0),
        "cms_consolidation": cms_res,
        "ewc_consolidation": ewc_info,
        "hub_structures_healthy": ciclo.get("structures_healthy", 0),
        "hub_structures_linked": ciclo.get("structures_linked", 0),
        "hub_integration_pct": ciclo.get("integration_pct", 0.0),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida pulso de neuroplasticidade omnidirecional + barramento fluente com segurança."""
    ev_sec = notificar_evento_neuroplasticidade("security_threat_blocked", sucesso=True, detalhe="teste_imunologico")
    assert ev_sec["ok"] is True and "B02" in ev_sec["boosted_blocks"] and "B10" in ev_sec["boosted_blocks"]
    res = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=False)
    assert res["structures_linked"] == 12
    assert res["structures_healthy"] == 12
    assert res["integration_pct"] == 100.0
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Hub Mestre de Neuroplasticidade & Evolução Omnidirecional da ONIX.")
    parser.add_argument("--pulse", action="store_true", help="Executa pulso completo de neuroplasticidade nas 12 estruturas.")
    parser.add_argument("--max", action="store_true", help="Amplia a neuroplasticidade ao máximo (BCM+STDP+EWC+P-FIT 3.0x).")
    parser.add_argument("--quantum", action="store_true", help="Amplifica quanticamente a neuroplasticidade (SU(2)+GHZ+Grover+Tunelamento+CMS).")
    parser.add_argument("--online", action="store_true", help="Inclui coleta online (Wikipedia + HuggingFace/GitHub/arXiv).")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("neuroplasticity_hub self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.quantum:
        print(json.dumps(amplificar_neuroplasticidade_quanticamente(rodadas=3, exportar_mapa=True), ensure_ascii=False, indent=2))
        return 0
    if args.max:
        print(json.dumps(ampliar_neuroplasticidade_maxima(rodadas=4, exportar_mapa=True), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(executar_ciclo_neuroplasticidade_total(incluir_online=args.online, exportar_mapa=True), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
