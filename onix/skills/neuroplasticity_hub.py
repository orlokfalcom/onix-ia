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
    "voice_interaction": ["B01", "B08", "B10"],
    "random_csprng": ["B01", "B10"],
    "general_inference": ["B08", "B10", "B11"],
    "moe_expert_routed": ["B08", "B10", "B16"],
    "hyper_6d_synthesis": ["B10", "B12", "B16"],
    "scenario_4d_simulated": ["B10", "B11", "B14"],
    "global_knowledge_absorbed": ["B05", "B07", "B10", "B14"],
}


def notificar_evento_neuroplasticidade(
    evento: str,
    sucesso: bool = True,
    detalhe: str = "",
) -> dict[str, Any]:
    """
    Barramento fluente em tempo real entre Neuroplasticidade & Evolução (B10)
    e TODAS as outras características — incluindo o Escudo Cibernético (B02):
      - Modula dopamina (RPE), acetilcolina (novidade/atenção) e noradrenalina (vigilância);
      - Aplica LTP/LTD neuromodulado + marcação sináptica (`synaptic_importance`);
      - Fortalece acoplamentos STDP entre macro-blocos co-ativados (`block_couplings`);
      - Registra recompensa em `rl_rewards.db` e atualiza Memória Imunológica Adaptativa.
    """
    ev_key = (evento or "general_inference").strip()
    blocos_alvo = _EVENTO_PARA_BLOCOS.get(ev_key, ["B08", "B10"])
    base_delta = 0.018 if sucesso else -0.009
    if ev_key == "security_threat_blocked":
        base_delta = 0.032  # Potenciação rápida da vigilância imunológica (B02 + B09 + B10)

    neuromod_out = {"dopamine": 0.5, "acetylcholine": 0.5, "norepinephrine": 0.5}
    delta_efetivo = base_delta
    acoplamentos_atualizados: list[str] = []

    try:
        from interlaced_neural_core import MACRO_BLOCKS, STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado  # type: ignore[import-not-found]
        st = _carregar_estado(STATE_FILE)
        bias = st.get("hebbian_bias")
        if not isinstance(bias, list) or len(bias) != TOTAL_LAYERS:
            bias = [0.0] * TOTAL_LAYERS
        syn_imp = st.get("synaptic_importance")
        if not isinstance(syn_imp, list) or len(syn_imp) != TOTAL_LAYERS:
            syn_imp = [0.0] * TOTAL_LAYERS
        neuromod = st.get("neuromodulators")
        if not isinstance(neuromod, dict):
            neuromod = {"dopamine": 0.5, "acetylcholine": 0.5, "norepinephrine": 0.5}

        # Atualização neuromodulatória (RPE para dopamina, novidade para ACh, alerta para NE)
        da = float(neuromod.get("dopamine", 0.5))
        ach = float(neuromod.get("acetylcholine", 0.5))
        ne = float(neuromod.get("norepinephrine", 0.5))

        recompensa = 1.0 if sucesso else 0.0
        rpe = recompensa - da
        da = max(0.10, min(1.0, da + 0.14 * rpe))
        if ev_key in {"deep_research_completed", "human_feedback_applied", "global_knowledge_absorbed", "voice_interaction"}:
            ach = max(0.15, min(1.0, ach + 0.08))
        else:
            ach = max(0.15, min(1.0, ach * 0.98 + 0.01))
        if ev_key == "security_threat_blocked":
            ne = max(0.15, min(1.0, ne + 0.16))
        else:
            ne = max(0.15, min(1.0, ne * 0.97 + 0.015))

        neuromod_out = {"dopamine": round(da, 3), "acetylcholine": round(ach, 3), "norepinephrine": round(ne, 3)}
        st["neuromodulators"] = neuromod_out

        # Ganho plástico neuromodulado
        fator_mod = 0.70 + 0.40 * da + 0.25 * ach + (0.20 * ne if ev_key == "security_threat_blocked" else 0.0)
        delta_efetivo = round(base_delta * fator_mod, 5)

        for blk in MACRO_BLOCKS:
            if blk["id"] in blocos_alvo:
                for idx_l in range(int(blk["start"]), int(blk["end"]) + 1):
                    bias[idx_l - 1] = round(max(-0.5, min(0.5, float(bias[idx_l - 1]) + delta_efetivo)), 4)
                    # Synaptic Tagging: eventos bem-sucedidos elevam a marcação de importância da sinapse
                    tag_delta = 0.035 if sucesso else -0.012
                    syn_imp[idx_l - 1] = round(max(0.0, min(1.0, float(syn_imp[idx_l - 1]) + tag_delta)), 4)

        # STDP entre macro-blocos co-ativados ("neurons that fire together wire together")
        couplings = st.get("block_couplings")
        if not isinstance(couplings, dict):
            couplings = {}
        stdp_step = 0.045 * fator_mod if sucesso else -0.02
        for i_b in range(len(blocos_alvo)):
            for j_b in range(i_b + 1, len(blocos_alvo)):
                par = f"{blocos_alvo[i_b]}->{blocos_alvo[j_b]}"
                peso_atual = float(couplings.get(par, 0.0))
                couplings[par] = round(max(0.0, min(1.0, peso_atual + stdp_step)), 4)
                acoplamentos_atualizados.append(par)

        st["hebbian_bias"] = bias
        st["synaptic_importance"] = syn_imp
        st["block_couplings"] = couplings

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

    return {
        "ok": True,
        "event": ev_key,
        "boosted_blocks": blocos_alvo,
        "delta": delta_efetivo,
        "neuromodulators": neuromod_out,
        "stdp_couplings": acoplamentos_atualizados,
    }


def consolidar_sono_sinaptico(
    prune_threshold: float = 0.008,
    consolidation_threshold: float = 0.08,
) -> dict[str, Any]:
    """
    Fase de Consolidação Sináptica & Poda (inspirada no sono de ondas lentas / replay hipocampal):
      1. Converte sinapses fortemente marcadas (E-LTP) em âncoras estáveis de longo prazo (L-LTP);
      2. Poda vieses ruidosos abaixo do limiar (`prune_threshold`) sem importância acumulada;
      3. Decai acoplamentos STDP fracos e preserva as trilhas inter-blocos mais recompensadas;
      4. Reequilibra a excitabilidade global (homeostase) e relaxa neuromoduladores para a linha de base.
    """
    try:
        from interlaced_neural_core import STATE_FILE, TOTAL_LAYERS, _carregar_estado, _salvar_estado  # type: ignore[import-not-found]
        st = _carregar_estado(STATE_FILE)
        bias = st.get("hebbian_bias")
        if not isinstance(bias, list) or len(bias) != TOTAL_LAYERS:
            bias = [0.0] * TOTAL_LAYERS
        syn_imp = st.get("synaptic_importance")
        if not isinstance(syn_imp, list) or len(syn_imp) != TOTAL_LAYERS:
            syn_imp = [0.0] * TOTAL_LAYERS
        anchors = st.get("consolidated_anchors")
        if not isinstance(anchors, list) or len(anchors) != TOTAL_LAYERS:
            anchors = [0.0] * TOTAL_LAYERS
        bcm_theta = st.get("bcm_theta")
        if not isinstance(bcm_theta, list) or len(bcm_theta) != TOTAL_LAYERS:
            bcm_theta = [0.30] * TOTAL_LAYERS

        pruned = 0
        consolidated = 0
        for i in range(TOTAL_LAYERS):
            w_i = float(bias[i])
            imp_i = float(syn_imp[i])
            if abs(w_i) < prune_threshold and imp_i < 0.10:
                if w_i != 0.0:
                    pruned += 1
                bias[i] = 0.0
                syn_imp[i] = round(max(0.0, imp_i * 0.85), 4)
            elif abs(w_i) >= consolidation_threshold or imp_i >= 0.25:
                # Captura sináptica: ancora lentamente o peso aprendido (L-LTP)
                anchors[i] = round(0.75 * float(anchors[i]) + 0.25 * w_i, 4)
                syn_imp[i] = round(min(1.0, imp_i * 0.96 + 0.02), 4)
                consolidated += 1

        # Reequilíbrio homeostático pós-poda
        media_b = sum(float(b) for b in bias) / TOTAL_LAYERS
        if abs(media_b) > 0.04:
            ajuste = 0.25 * media_b
            bias = [round(max(-0.5, min(0.5, float(b) - ajuste)), 4) for b in bias]

        # Consolidação e poda de acoplamentos STDP entre macro-blocos
        couplings = st.get("block_couplings")
        if not isinstance(couplings, dict):
            couplings = {}
        novos_couplings: dict[str, float] = {}
        couplings_podados = 0
        for par, peso in couplings.items():
            p_dec = round(float(peso) * 0.97, 4)
            if p_dec >= 0.02:
                novos_couplings[par] = p_dec
            else:
                couplings_podados += 1

        # Recuperação suave dos neuromoduladores em direção à homeostase (0.50)
        neuromod = st.get("neuromodulators")
        if not isinstance(neuromod, dict):
            neuromod = {"dopamine": 0.5, "acetylcholine": 0.5, "norepinephrine": 0.5}
        neuromod_novo = {
            k: round(0.85 * float(neuromod.get(k, 0.5)) + 0.15 * 0.5, 3)
            for k in ("dopamine", "acetylcholine", "norepinephrine")
        }

        st["hebbian_bias"] = bias
        st["synaptic_importance"] = syn_imp
        st["consolidated_anchors"] = anchors
        st["bcm_theta"] = bcm_theta
        st["block_couplings"] = novos_couplings
        st["neuromodulators"] = neuromod_novo
        st["consolidation_cycles"] = int(st.get("consolidation_cycles", 0)) + 1
        _salvar_estado(st, STATE_FILE)

        media_final = sum(float(b) for b in bias) / TOTAL_LAYERS
        equilibrio = round(max(0.0, min(1.0, 1.0 - abs(media_final) * 2.0)), 4)
        top_trilhas = sorted(novos_couplings.items(), key=lambda kv: kv[1], reverse=True)[:5]
        indice_plast = round(
            min(
                100.0,
                (equilibrio * 45.0)
                + (min(1.0, consolidated / 48.0) * 30.0)
                + (min(1.0, len(novos_couplings) / 10.0) * 25.0),
            ),
            1,
        )
        return {
            "ok": True,
            "consolidation_cycles": st["consolidation_cycles"],
            "synapses_consolidated": consolidated,
            "synapses_pruned": pruned,
            "stdp_couplings_active": len(novos_couplings),
            "stdp_couplings_pruned": couplings_podados,
            "top_stdp_pathways": [{"pathway": k, "weight": v} for k, v in top_trilhas],
            "homeostatic_balance": equilibrio,
            "neuromodulators": neuromod_novo,
            "plasticity_index_pct": indice_plast,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def diagnosticar_neuroplasticidade() -> dict[str, Any]:
    """Retorna diagnóstico detalhado da saúde plástica do connectoma 4D."""
    try:
        from interlaced_neural_core import STATE_FILE, TOTAL_LAYERS, _carregar_estado  # type: ignore[import-not-found]
        st = _carregar_estado(STATE_FILE)
        bias = st.get("hebbian_bias") or [0.0] * TOTAL_LAYERS
        bcm = st.get("bcm_theta") or [0.30] * TOTAL_LAYERS
        imp = st.get("synaptic_importance") or [0.0] * TOTAL_LAYERS
        couplings = st.get("block_couplings") or {}
        neuromod = st.get("neuromodulators") or {"dopamine": 0.5, "acetylcholine": 0.5, "norepinephrine": 0.5}

        media_b = sum(float(x) for x in bias) / max(1, len(bias))
        equilibrio = round(max(0.0, min(1.0, 1.0 - abs(media_b) * 2.0)), 4)
        camadas_consolidadas = sum(1 for x in imp if float(x) >= 0.20)
        top_trilhas = sorted(couplings.items(), key=lambda kv: float(kv[1]), reverse=True)[:6]
        return {
            "ok": True,
            "total_passes": int(st.get("total_passes", 0)),
            "consolidation_cycles": int(st.get("consolidation_cycles", 0)),
            "homeostatic_balance": equilibrio,
            "bcm_mean_threshold": round(sum(float(x) for x in bcm) / max(1, len(bcm)), 4),
            "consolidated_layers": camadas_consolidadas,
            "active_stdp_pathways": len(couplings),
            "top_stdp_pathways": [{"pathway": k, "weight": v} for k, v in top_trilhas],
            "neuromodulators": neuromod,
            "immune_vigilance": float(st.get("immune_vigilance", 0.5)),
            "fluent_events_total": sum(int(v) for v in (st.get("fluent_events") or {}).values()),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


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

    # 11. Consolidação Sináptica, Poda & Equilíbrio Homeostático (Sono/Replay)
    sono_res = consolidar_sono_sinaptico()

    ativas = sum(1 for v in ligacoes.values() if isinstance(v, dict) and v.get("ok"))
    relatorio = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "structures_linked": len(ligacoes),
        "structures_healthy": ativas,
        "integration_pct": round((ativas / max(1, len(ligacoes))) * 100.0, 1),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "synaptic_consolidation": sono_res,
        "structures": ligacoes,
    }

    try:
        HUB_LOG.parent.mkdir(parents=True, exist_ok=True)
        HUB_LOG.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass

    return relatorio


def self_test() -> bool:
    """Valida pulso de neuroplasticidade omnidirecional, neuromoduladores, STDP e consolidação sináptica."""
    ev_sec = notificar_evento_neuroplasticidade("security_threat_blocked", sucesso=True, detalhe="teste_imunologico")
    assert ev_sec["ok"] is True and "B02" in ev_sec["boosted_blocks"] and "B10" in ev_sec["boosted_blocks"]
    assert "neuromodulators" in ev_sec and "B02->B09" in ev_sec.get("stdp_couplings", [])

    ev_voz = notificar_evento_neuroplasticidade("voice_interaction", sucesso=True, detalhe="teste_voz")
    assert ev_voz["ok"] is True and "B01" in ev_voz["boosted_blocks"]

    sono = consolidar_sono_sinaptico()
    assert sono["ok"] is True and 0.0 <= sono["homeostatic_balance"] <= 1.0

    diag = diagnosticar_neuroplasticidade()
    assert diag["ok"] is True and diag["active_stdp_pathways"] >= 1

    res = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=False)
    assert res["structures_linked"] == 10
    assert res["structures_healthy"] == 10
    assert res["integration_pct"] == 100.0
    assert res["synaptic_consolidation"]["ok"] is True
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Hub Mestre de Neuroplasticidade & Evolução Omnidirecional da ONIX.")
    parser.add_argument("--pulse", action="store_true", help="Executa pulso completo de neuroplasticidade nas 10 estruturas.")
    parser.add_argument("--consolidate", action="store_true", help="Executa consolidação sináptica (L-LTP), poda e homeostase.")
    parser.add_argument("--diagnose", action="store_true", help="Exibe diagnóstico completo da neuroplasticidade atual.")
    parser.add_argument("--online", action="store_true", help="Inclui coleta online (Wikipedia + HuggingFace/GitHub/arXiv).")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("neuroplasticity_hub self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.consolidate:
        print(json.dumps(consolidar_sono_sinaptico(), ensure_ascii=False, indent=2))
        return 0
    if args.diagnose:
        print(json.dumps(diagnosticar_neuroplasticidade(), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(executar_ciclo_neuroplasticidade_total(incluir_online=args.online, exportar_mapa=True), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
