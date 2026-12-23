#!/usr/bin/env python3
"""
ONIX Skill — Mapa Neural Dinâmico 4D/16D Rotativo (512 Camadas • 262.144 Sinapses) (neural_map_visualizer.py)

Renderiza o connectoma de 512 camadas (Hiper-Tesseracto 4D: 4×4×4×8) e 262.144 sinapses
(25.165.824 micro-sinapses tensoriais 16D) em projeção perspectiva real 4D → 3D → 2D com
múltiplas geometrias (Tesseracto 4D, Córtex Cerebral 3D, Esfera Hiperdimensional 16D e
Matriz 32×16), telemetria viva de neuroplasticidade (Hebbian, BCM, EWC, P-FIT, neuromoduladores)
e simulador interativo de estímulos cognitivos 16D (100% Python stdlib + HTML5 Canvas / tkinter.Canvas):
  1. JSON vivo (`/api/neural/map`);
  2. HTML5 Canvas HiDPI 60fps com morfismo suave entre geometrias, rotação 4D automática,
     arraste/toque, zoom, busca de camadas, filtros de blocos/tratos/hiperplanos W0..W7,
     modos de mapa de calor, radar 16D e simulador de pulsos cognitivos (`/neural-map` e `docs/neural_map.html`);
  3. Janela gráfica nativa `tkinter.Canvas` com rotação 4D ao vivo, modos de visão, zoom e inspeção.

Uso CLI:
  python onix/skills/neural_map_visualizer.py --export docs/neural_map.html
  python onix/skills/neural_map_visualizer.py --open
  python onix/skills/neural_map_visualizer.py --test
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"


def gerar_dados_mapa_neural() -> dict[str, Any]:
    """Coleta a topologia real das 512 camadas (Hiper-Tesseracto 4D 4×4×4×8) + métricas vivas da ONIX."""
    if str(SKILLS_DIR) not in sys.path:
        sys.path.insert(0, str(SKILLS_DIR))

    skills_total = len([p for p in SKILLS_DIR.glob("*.py") if not p.name.startswith("_")]) if SKILLS_DIR.is_dir() else 0
    wiki_total = 0
    wiki_domains: dict[str, int] = {}
    try:
        from wikipedia_learner import estatisticas_wiki  # type: ignore[import-not-found]
        st = estatisticas_wiki()
        wiki_total = int(st.get("total_articles", 0))
        wiki_domains = dict(st.get("domains", {}))
    except Exception:
        pass

    from interlaced_neural_core import descrever_topologia_100_camadas, _carregar_estado  # type: ignore[import-not-found]
    topo = descrever_topologia_100_camadas()
    st_100 = _carregar_estado()
    relatorios_deep = len(list((MEMORY_DIR / "research_reports").glob("deep_*.md"))) if (MEMORY_DIR / "research_reports").is_dir() else 0

    total_layers = int(topo["total_layers"])
    hebbian_bias = st_100.get("hebbian_bias", [])
    bcm_theta = st_100.get("bcm_theta", [])
    ewc_imp = st_100.get("ewc_importance", [])
    ewc_anc = st_100.get("ewc_anchor", [])
    active_blocks = set(st_100.get("last_active_blocks", []) or [])

    # Enriquece uma cópia segura das camadas com telemetria real de neuroplasticidade
    enriched_layers: list[dict[str, Any]] = []
    for raw_l in topo["layers"]:
        l_copy = dict(raw_l)
        idx0 = int(l_copy["index"]) - 1
        hb = float(hebbian_bias[idx0]) if isinstance(hebbian_bias, list) and idx0 < len(hebbian_bias) else 0.0
        bt = float(bcm_theta[idx0]) if isinstance(bcm_theta, list) and idx0 < len(bcm_theta) else 0.25
        ei = float(ewc_imp[idx0]) if isinstance(ewc_imp, list) and idx0 < len(ewc_imp) else 0.15
        ea = float(ewc_anc[idx0]) if isinstance(ewc_anc, list) and idx0 < len(ewc_anc) else 0.0
        energy = max(0.22, min(0.99, 0.52 + 0.34 * math.tanh(hb * 1.45) + 0.14 * min(1.0, ei * 4.0)))
        l_copy["hebbian_bias"] = round(hb, 4)
        l_copy["bcm_theta"] = round(bt, 4)
        l_copy["ewc_importance"] = round(ei, 4)
        l_copy["ewc_anchor"] = round(ea, 4)
        l_copy["energy"] = round(energy, 4)
        l_copy["is_active_block"] = l_copy.get("block_id") in active_blocks
        enriched_layers.append(l_copy)

    # Mapeia motivos das pontes Wikipedia e mielinização P-FIT para arestas
    wiki_reason_map: dict[tuple[str, str], str] = {}
    for br in st_100.get("wiki_associative_bridges", []) or []:
        if isinstance(br, dict):
            fi = int(br.get("from_idx", 0))
            ti = int(br.get("to_idx", 0))
            if 1 <= fi <= total_layers and 1 <= ti <= total_layers:
                wiki_reason_map[(f"L{fi:03d}", f"L{ti:03d}")] = str(br.get("reason", ""))

    pfit_myel_raw = st_100.get("pfit_myelination", {})
    pfit_myel: dict[str, float] = dict(pfit_myel_raw) if isinstance(pfit_myel_raw, dict) else {}
    pfit_vals = [float(v) for v in pfit_myel.values() if isinstance(v, (int, float))]
    pfit_myel_avg = round(sum(pfit_vals) / len(pfit_vals), 3) if pfit_vals else 2.2

    enriched_edges: list[dict[str, Any]] = []
    for raw_e in topo["edges"]:
        e_copy = dict(raw_e)
        kind = e_copy.get("kind", "")
        if kind == "wiki_associative_bridge":
            reason = wiki_reason_map.get((e_copy["from"], e_copy["to"]))
            if reason:
                e_copy["reason"] = reason
        elif kind == "pfit_frontoparietal":
            s_num = int(e_copy["from"][1:])
            t_num = int(e_copy["to"][1:])
            m_val = pfit_myel.get(f"{s_num}->{t_num}")
            if isinstance(m_val, (int, float)):
                e_copy["myelination"] = round(float(m_val), 2)
        enriched_edges.append(e_copy)

    neuromod_raw = st_100.get("neuromodulators", {})
    neuromod = {
        "dopamine": round(float(neuromod_raw.get("dopamine", 0.85)), 4) if isinstance(neuromod_raw, dict) else 0.85,
        "acetylcholine": round(float(neuromod_raw.get("acetylcholine", 0.65)), 4) if isinstance(neuromod_raw, dict) else 0.65,
        "norepinephrine": round(float(neuromod_raw.get("norepinephrine", 0.78)), 4) if isinstance(neuromod_raw, dict) else 0.78,
    }

    tensor_micro = int(topo.get("total_tensor_synapses_10d", 25165824))
    dims_count = int(topo.get("dimensions_count", 16))

    return {
        "version": (
            f"ONIX v5.0 • Cérebro Humano {dims_count}D + Hiper-Tesseracto 4D "
            f"({total_layers} Camadas • 4×4×4×8 • {topo['total_synapses']:,} Sinapses • "
            f"{tensor_micro:,} Micro-Sinapses {dims_count}D • P-FIT 48)"
        ).replace(",", "."),
        "macro_blocks": topo["macro_blocks"],
        "flow_dimensions": topo.get("flow_dimensions", []),
        "layers": enriched_layers,
        "edges": enriched_edges,
        "stats": {
            "total_layers": total_layers,
            "dimensions_count": dims_count,
            "total_synapses": topo["total_synapses"],
            "total_tensor_synapses_16d": tensor_micro,
            "total_tensor_synapses_10d": tensor_micro,
            "total_tensor_synapses_6d": tensor_micro,
            "visual_edges_count": len(enriched_edges),
            "synapse_breakdown": topo.get("synapse_breakdown", {}),
            "pfit_bundles": topo.get("pfit_bundles", {"SLF": 12, "Arcuate": 12, "IFOF": 12, "Cingulum": 12}),
            "pfit_myelination_avg": pfit_myel_avg,
            "pfit_integration": round(float(st_100.get("last_pfit_integration", 0.95)), 4),
            "connectome_model": f"Cérebro Humano {dims_count}D + Hiper-Tesseracto 4D (4×4×4×8 • {total_layers}×{total_layers})",
            "macro_blocks_count": len(topo["macro_blocks"]),
            "skills_total": skills_total,
            "wiki_articles": wiki_total,
            "wiki_domains_count": len(wiki_domains),
            "wiki_domains": wiki_domains,
            "deep_reports": relatorios_deep,
            "online_sources": 10,
            "total_passes": int(st_100.get("total_passes", 0)),
            "last_active_blocks": list(st_100.get("last_active_blocks", [])),
            "hemispheric_coherence": round(float(st_100.get("last_coherence", 0.0)), 4),
            "metacognitive_convergence": round(float(st_100.get("last_metacognitive_convergence", 0.0)), 4),
            "dimension_energies": st_100.get("last_dimension_energies", {}),
            "cross_dimensional_synergy": round(float(st_100.get("last_cross_dim_synergy", 0.0)), 4),
            "dominant_dimension": str(st_100.get("last_dominant_dimension", "logica_causal")),
            "neuromodulators": neuromod,
            "plasticity_gain": round(float(st_100.get("plasticity_gain", 5.0)), 2),
            "immune_vigilance": round(float(st_100.get("immune_vigilance", 1.0)), 3),
            "consolidation_cycles": int(st_100.get("consolidation_cycles", 0)),
            "fluent_events": dict(st_100.get("fluent_events", {}) or {}),
            "block_couplings": dict(st_100.get("block_couplings", {}) or {}),
            "peak_consolidated_at": str(st_100.get("peak_consolidated_at", "")),
        },
    }


_HTML_TEMPLATE = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<title>ONIX — Mapa Neural Dinâmico 4D/16D Rotativo Tempo Real (512 Camadas • 262.144 Sinapses)</title>
<style>
  :root {
    --bg-deep: #03060f;
    --bg-mid: #0a1428;
    --panel: rgba(9, 15, 29, 0.88);
    --panel-solid: #0b1222;
    --card: rgba(15, 24, 44, 0.84);
    --card-hover: rgba(22, 35, 62, 0.92);
    --border: rgba(56, 189, 248, 0.16);
    --border-strong: rgba(56, 189, 248, 0.36);
    --text: #e2e8f0;
    --muted: #94a3b8;
    --dim: #64748b;
    --accent: #38bdf8;
    --accent-2: #a855f7;
    --accent-3: #22d3ee;
    --ok: #34d399;
    --warn: #f59e0b;
    --danger: #f43f5e;
    --radius: 12px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; width: 100%; overflow: hidden; }
  body {
    background: radial-gradient(circle at 38% 45%, #0d1c3a 0%, #060b18 52%, #02040a 100%);
    color: var(--text);
    font-family: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
    display: flex;
    flex-direction: column;
    user-select: none;
  }

  /* Header */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 14px;
    background: rgba(7, 12, 24, 0.92);
    backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
    gap: 10px;
    flex-wrap: wrap;
    z-index: 20;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand-orb {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: conic-gradient(from 0deg, #38bdf8, #a855f7, #22d3ee, #38bdf8);
    display: grid;
    place-items: center;
    box-shadow: 0 0 16px rgba(56, 189, 248, 0.45);
    animation: spinSlow 14s linear infinite;
    flex-shrink: 0;
  }
  .brand-orb span {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #070d1c;
    display: grid;
    place-items: center;
    font-size: 12px;
    animation: spinSlow 14s linear infinite reverse;
  }
  @keyframes spinSlow { to { transform: rotate(360deg); } }
  .title-wrap { display: flex; flex-direction: column; line-height: 1.15; }
  .title { font-weight: 700; font-size: 13.5px; letter-spacing: 0.25px; color: #f8fafc; }
  .subtitle { font-size: 10.5px; color: var(--muted); }

  .pills { display: flex; gap: 5px; flex-wrap: wrap; font-size: 11px; align-items: center; }
  .pill {
    background: rgba(20, 33, 58, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.18);
    padding: 3px 8px;
    border-radius: 999px;
    color: #cbd5e1;
    white-space: nowrap;
  }
  .pill b { color: var(--accent); font-weight: 600; }
  .pill.live { border-color: rgba(52, 211, 153, 0.4); }
  .pill.live b { color: var(--ok); }
  .live-dot {
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ok);
    margin-right: 4px;
    box-shadow: 0 0 8px var(--ok);
    animation: pulseDot 1.8s ease-in-out infinite;
  }
  @keyframes pulseDot { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(0.75); } }

  .controls { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .seg-group {
    display: inline-flex;
    background: rgba(15, 24, 44, 0.9);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 2px;
    gap: 2px;
  }
  .seg {
    background: transparent;
    border: none;
    color: var(--muted);
    padding: 4px 8px;
    font-size: 11px;
    border-radius: 7px;
    cursor: pointer;
    transition: all 0.18s ease;
    font-weight: 500;
  }
  .seg:hover { color: #f8fafc; background: rgba(56, 189, 248, 0.1); }
  .seg.active {
    background: linear-gradient(135deg, #0ea5e9, #3b82f6);
    color: #030712;
    font-weight: 700;
    box-shadow: 0 0 12px rgba(14, 165, 233, 0.35);
  }
  .btn {
    background: rgba(20, 32, 56, 0.9);
    color: #e2e8f0;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 5px 9px;
    font-size: 11px;
    cursor: pointer;
    transition: all 0.16s ease;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-weight: 500;
  }
  .btn:hover { border-color: var(--border-strong); background: rgba(30, 48, 82, 0.95); color: #fff; }
  .btn.active {
    background: rgba(14, 165, 233, 0.22);
    border-color: #38bdf8;
    color: #7dd3fc;
    font-weight: 600;
  }
  .btn.primary {
    background: linear-gradient(135deg, #0284c7, #6366f1);
    border-color: transparent;
    color: #fff;
    font-weight: 600;
  }
  .btn.primary:hover { filter: brightness(1.12); }

  /* Workspace */
  main { flex: 1; position: relative; display: flex; overflow: hidden; min-height: 0; }
  .stage { flex: 1; position: relative; overflow: hidden; min-width: 0; }
  canvas#net { display: block; width: 100%; height: 100%; cursor: grab; touch-action: none; }
  canvas#net:active { cursor: grabbing; }

  /* Top-left search & block bar */
  .overlay-top-left {
    position: absolute;
    top: 12px;
    left: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-width: min(560px, calc(100% - 24px));
    z-index: 10;
    pointer-events: none;
  }
  .search-bar {
    display: flex;
    gap: 6px;
    align-items: center;
    background: rgba(8, 14, 28, 0.84);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 5px 9px;
    width: 280px;
    max-width: 100%;
    pointer-events: auto;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  }
  .search-bar input {
    background: transparent;
    border: none;
    outline: none;
    color: #f8fafc;
    font-size: 11.5px;
    flex: 1;
    min-width: 0;
  }
  .search-bar input::placeholder { color: var(--dim); }
  .search-clear {
    background: transparent;
    border: none;
    color: var(--muted);
    cursor: pointer;
    font-size: 12px;
    padding: 0 3px;
    display: none;
  }
  .search-clear.show { display: inline; }
  .kbd {
    font-size: 9.5px;
    color: var(--dim);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 4px;
    padding: 1px 4px;
  }
  .block-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    pointer-events: auto;
  }
  .b-chip {
    font-size: 10px;
    font-weight: 600;
    padding: 2px 6px;
    border-radius: 6px;
    background: rgba(9, 15, 30, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.18);
    color: #cbd5e1;
    cursor: pointer;
    transition: all 0.15s ease;
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .b-chip .dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
  .b-chip:hover { transform: translateY(-1px); border-color: rgba(255, 255, 255, 0.35); color: #fff; }
  .b-chip.active {
    background: rgba(56, 189, 248, 0.22);
    border-color: var(--accent);
    color: #fff;
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.35);
  }
  .b-chip.pulse-hot {
    box-shadow: 0 0 8px rgba(34, 211, 238, 0.4);
  }

  /* Bottom floating dock */
  .dock {
    position: absolute;
    left: 12px;
    right: 12px;
    bottom: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    pointer-events: none;
    z-index: 10;
  }
  .dock-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    background: rgba(8, 14, 28, 0.86);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 6px 10px;
    pointer-events: auto;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
  }
  .dock label {
    font-size: 10.5px;
    color: var(--muted);
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  select, .dock input[type="range"] {
    background: rgba(16, 26, 48, 0.95);
    color: #e2e8f0;
    border: 1px solid rgba(56, 189, 248, 0.22);
    border-radius: 7px;
    padding: 3px 7px;
    font-size: 11px;
    outline: none;
  }
  select:hover { border-color: var(--border-strong); }
  .dock input[type="range"] {
    width: 72px;
    padding: 0;
    accent-color: #38bdf8;
    cursor: pointer;
  }
  .hud-hint {
    background: rgba(8, 14, 28, 0.78);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(56, 189, 248, 0.14);
    border-radius: 9px;
    padding: 5px 10px;
    font-size: 10.5px;
    color: var(--muted);
    pointer-events: none;
  }

  /* Hover tooltip */
  .tooltip {
    position: absolute;
    pointer-events: none;
    z-index: 30;
    background: rgba(6, 11, 24, 0.94);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border-strong);
    border-radius: 10px;
    padding: 8px 10px;
    min-width: 210px;
    max-width: 270px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.6);
    opacity: 0;
    transform: translateY(4px);
    transition: opacity 0.12s ease, transform 0.12s ease;
    font-size: 11px;
  }
  .tooltip.visible { opacity: 1; transform: translateY(0); }
  .tt-head { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 4px; }
  .tt-id { font-weight: 700; font-size: 12px; color: #f8fafc; }
  .tt-tag { font-size: 9.5px; padding: 1px 6px; border-radius: 999px; font-weight: 700; color: #030712; }
  .tt-sub { color: var(--muted); font-size: 10.5px; margin-bottom: 5px; line-height: 1.35; }
  .tt-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 8px; font-size: 10px; color: #cbd5e1; }
  .tt-grid b { color: var(--accent); }

  /* Right Sidebar */
  aside {
    width: 348px;
    background: rgba(8, 14, 27, 0.94);
    backdrop-filter: blur(16px);
    border-left: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transition: width 0.22s ease, opacity 0.2s ease;
    z-index: 15;
  }
  aside.collapsed { width: 0; border-left: none; opacity: 0; pointer-events: none; }
  .tabs {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 4px;
    padding: 8px 10px;
    border-bottom: 1px solid var(--border);
    background: rgba(11, 18, 34, 0.85);
  }
  .tab {
    background: transparent;
    border: 1px solid transparent;
    color: var(--muted);
    padding: 6px 4px;
    font-size: 11px;
    font-weight: 600;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.16s ease;
  }
  .tab:hover { color: #f8fafc; background: rgba(56, 189, 248, 0.08); }
  .tab.active {
    color: #38bdf8;
    background: rgba(56, 189, 248, 0.14);
    border-color: rgba(56, 189, 248, 0.32);
  }
  .aside-body {
    flex: 1;
    overflow-y: auto;
    padding: 10px 12px 16px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    scrollbar-width: thin;
    scrollbar-color: #1e293b transparent;
  }
  .tab-panel { display: none; flex-direction: column; gap: 10px; }
  .tab-panel.active { display: flex; }

  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 11px;
  }
  .card h3 {
    font-size: 11.5px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--accent);
    margin-bottom: 7px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .card p { font-size: 11.5px; color: #cbd5e1; line-height: 1.45; }

  /* Stimulus Simulator */
  .sim-row { display: flex; gap: 6px; }
  .sim-input {
    flex: 1;
    background: rgba(7, 12, 24, 0.9);
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 8px;
    padding: 6px 9px;
    color: #f8fafc;
    font-size: 11.5px;
    outline: none;
  }
  .sim-input:focus { border-color: #38bdf8; box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.15); }
  .preset-row { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 7px; }
  .preset {
    font-size: 10px;
    background: rgba(20, 34, 60, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.2);
    color: #bae6fd;
    padding: 3px 7px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.14s ease;
  }
  .preset:hover { background: rgba(56, 189, 248, 0.22); color: #fff; }
  .sim-result {
    margin-top: 8px;
    padding: 7px 9px;
    border-radius: 8px;
    background: rgba(14, 165, 233, 0.09);
    border: 1px solid rgba(56, 189, 248, 0.22);
    font-size: 11px;
    color: #e2e8f0;
    line-height: 1.4;
    display: none;
  }
  .sim-result.show { display: block; }

  /* Meters & Gauges */
  .meter-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin-top: 7px; }
  .meter {
    background: rgba(7, 13, 25, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.12);
    border-radius: 8px;
    padding: 6px 8px;
  }
  .meter-top { display: flex; justify-content: space-between; font-size: 10px; color: var(--muted); margin-bottom: 4px; }
  .meter-top b { color: #f8fafc; font-weight: 600; }
  .bar-track { height: 5px; background: #172338; border-radius: 4px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 4px; transition: width 0.35s ease; }

  /* Neighbors list */
  .neighbors {
    display: flex;
    flex-direction: column;
    gap: 4px;
    max-height: 185px;
    overflow-y: auto;
    margin-top: 6px;
    scrollbar-width: thin;
  }
  .nb-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    padding: 5px 7px;
    border-radius: 7px;
    background: rgba(9, 16, 30, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.12);
    font-size: 10.5px;
    cursor: pointer;
    transition: all 0.14s ease;
  }
  .nb-item:hover { border-color: var(--accent); background: rgba(20, 35, 62, 0.9); }
  .nb-kind {
    font-size: 9.5px;
    padding: 1px 6px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.14);
    color: #7dd3fc;
    white-space: nowrap;
  }

  /* Radar & Dimensions */
  .radar-wrap { display: flex; justify-content: center; padding: 4px 0; }
  canvas#radar16d { width: 290px; height: 220px; display: block; }
  .dim-item {
    padding: 4px 6px;
    border-radius: 7px;
    cursor: pointer;
    transition: background 0.15s ease;
  }
  .dim-item:hover { background: rgba(56, 189, 248, 0.1); }
  .dim-item.active { background: rgba(56, 189, 248, 0.18); outline: 1px solid rgba(56, 189, 248, 0.35); }

  /* Legend & Domains */
  .legend-list { display: flex; flex-direction: column; gap: 5px; }
  .leg-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 5px 8px;
    border-radius: 8px;
    background: rgba(8, 14, 28, 0.65);
    border: 1px solid rgba(148, 163, 184, 0.12);
    cursor: pointer;
    font-size: 11px;
    transition: all 0.14s ease;
  }
  .leg-item:hover { border-color: var(--border-strong); background: rgba(18, 30, 56, 0.85); }
  .leg-item.active { border-color: var(--accent); background: rgba(56, 189, 248, 0.16); }
  .leg-left { display: flex; align-items: center; gap: 7px; }
  .leg-swatch { width: 14px; height: 3px; border-radius: 3px; flex-shrink: 0; }
  .leg-count { font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums; }

  .dom-list { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 4px; }
  .dom {
    font-size: 10px;
    background: rgba(23, 35, 56, 0.9);
    border: 1px solid rgba(251, 191, 36, 0.25);
    padding: 2px 7px;
    border-radius: 6px;
    color: #fcd34d;
  }
  .dom.cyan { border-color: rgba(56, 189, 248, 0.25); color: #7dd3fc; }
  .dom.purple { border-color: rgba(192, 132, 252, 0.28); color: #d8b4fe; }

  @media (max-width: 960px) {
    aside { position: absolute; right: 0; top: 0; bottom: 0; width: min(330px, 88vw); box-shadow: -12px 0 36px rgba(0,0,0,0.65); }
    aside.collapsed { width: 0; }
    .hud-hint { display: none; }
    .block-strip { display: none; }
  }
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="brand-orb"><span>🧠</span></div>
    <div class="title-wrap">
      <div class="title">ONIX • Mapa Neural Hiperdimensional 4D / 16D</div>
      <div class="subtitle" id="subVersion">512 Camadas (4×4×4×8) • 262.144 Sinapses • 25.165.824 Micro-Sinapses 16D</div>
    </div>
  </div>
  <div class="pills" id="statsPills"></div>
  <div class="controls">
    <div class="seg-group" id="modeGroup" title="Alterar Geometria (Teclas 1-4)">
      <button class="seg active" data-mode="tesseract" onclick="setMode('tesseract')">4D Tesseracto</button>
      <button class="seg" data-mode="cortex" onclick="setMode('cortex')">Córtex 3D</button>
      <button class="seg" data-mode="sphere" onclick="setMode('sphere')">Esfera 16D</button>
      <button class="seg" data-mode="matrix" onclick="setMode('matrix')">Matriz 32×16</button>
    </div>
    <button id="btnRot" class="btn active" onclick="toggleRot()" title="Pausar/Retomar Rotação (Espaço)">⟳ Girar</button>
    <button id="btnTour" class="btn" onclick="toggleTour()" title="Tour Cinematográfico pelos Hubs Rich-Club">◎ Tour</button>
    <button class="btn" onclick="resetCamera()" title="Resetar Câmera (R)">⌖ Reset</button>
    <button class="btn" onclick="exportPNG()" title="Salvar Captura PNG">📷 PNG</button>
    <button id="btnAside" class="btn active" onclick="toggleAside()" title="Mostrar/Ocultar Painel (H)">◧ Painel</button>
    <button class="btn" onclick="toggleFullscreen()" title="Tela Cheia">⛶</button>
  </div>
</header>

<main>
  <div class="stage">
    <canvas id="net"></canvas>

    <div class="overlay-top-left">
      <div class="search-bar">
        <span style="color:#38bdf8;font-size:12px">⌕</span>
        <input id="searchInput" type="text" placeholder="Buscar camada (L001–L512), função ou córtex..." autocomplete="off" />
        <button id="searchClear" class="search-clear" onclick="clearSearch()" title="Limpar busca">✕</button>
        <span class="kbd">/</span>
      </div>
      <div class="block-strip" id="blockStrip"></div>
    </div>

    <div class="tooltip" id="tooltip"></div>

    <div class="dock">
      <div class="dock-bar">
        <label>Trato:
          <select id="selTract" onchange="setTractFilter(this.value)"></select>
        </label>
        <label>Cor:
          <select id="selColor" onchange="colorMode=this.value">
            <option value="block">Blocos (B01–B16)</option>
            <option value="hebbian">Plasticidade Hebbiana</option>
            <option value="ewc">Importância EWC</option>
            <option value="bcm">Limiar BCM θ</option>
            <option value="hemisphere">Hemisférios (E/D)</option>
            <option value="hyperplane">Hiperplanos (W0–W7)</option>
          </select>
        </label>
        <label>W:
          <select id="selW" onchange="filterW=this.value">
            <option value="all">Todos (W0–W7)</option>
            <option value="0">W0 (L001–L064)</option>
            <option value="1">W1 (L065–L128)</option>
            <option value="2">W2 (L129–L192)</option>
            <option value="3">W3 (L193–L256)</option>
            <option value="4">W4 (L257–L320)</option>
            <option value="5">W5 (L321–L384)</option>
            <option value="6">W6 (L385–L448)</option>
            <option value="7">W7 (L449–L512)</option>
          </select>
        </label>
        <label>Vel:
          <input id="rngSpeed" type="range" min="0" max="2.5" step="0.1" value="1.0" oninput="rotSpeed=parseFloat(this.value)" />
        </label>
        <button id="btnEdges" class="btn active" onclick="toggleBackbone()" title="Mostrar/ocultar espinha estrutural densa">∿ Malha</button>
        <button class="btn primary" onclick="atualizarVivo(true)" title="Sincronizar estado vivo da ONIX">↻ Vivo</button>
      </div>
      <div class="hud-hint" id="hudHint">Arraste p/ girar 3D/4D • Scroll p/ zoom • Clique em L001–L512 • Teclas 1–4 modos • Espaço pausa</div>
    </div>
  </div>

  <aside id="sidebar">
    <div class="tabs">
      <button class="tab active" data-tab="inspector" onclick="switchTab('inspector')">⚡ Inspetor</button>
      <button class="tab" data-tab="brain16d" onclick="switchTab('brain16d')">🧬 Cérebro 16D</button>
      <button class="tab" data-tab="connectome" onclick="switchTab('connectome')">🕸 Conectoma</button>
    </div>

    <div class="aside-body">
      <!-- TAB 1: INSPECTOR & STIMULUS -->
      <div class="tab-panel active" id="tab-inspector">
        <div class="card">
          <h3>⚡ Simulador de Estímulo 16D</h3>
          <div class="sim-row">
            <input id="simInput" class="sim-input" type="text" placeholder="Digite um estímulo ou pergunta..." onkeydown="if(event.key==='Enter')simularEstimulo()" />
            <button class="btn primary" onclick="simularEstimulo()">Pulsar</button>
          </div>
          <div class="preset-row">
            <button class="preset" onclick="presetSim('analise computação quântica e futuro 4D')">⚛ Quântica 4D</button>
            <button class="preset" onclick="presetSim('proteger firewall contra ataque OWASP CVE')">🛡 Cyber-Imune</button>
            <button class="preset" onclick="presetSim('calcule equação matemática lógica causal')">∑ Lógica/BNCC</button>
            <button class="preset" onclick="presetSim('sonho imaginação DMN e empatia humana')">✨ Sonho DMN</button>
            <button class="preset" onclick="presetSim('lembrar memória episódica e falar por voz')">🎙 Voz/Memória</button>
          </div>
          <div id="simResult" class="sim-result"></div>
        </div>

        <div class="card">
          <h3>
            <span id="selTitle">Inspecionar Camada (L001–L512)</span>
            <button id="btnClearSel" class="btn" style="padding:2px 6px;font-size:10px;display:none" onclick="clearSelection()">Limpar</button>
          </h3>
          <p id="selDetail">Clique em qualquer um dos 512 neurônios-camada no canvas para visualizar coordenadas 4D (X,Y,Z,W), métricas de neuroplasticidade (Hebbian, BCM, EWC) e navegar pelas sinapses conectadas.</p>
          <div id="selMeters" class="meter-grid" style="display:none"></div>
          <div id="selNeighborsWrap" style="display:none;margin-top:9px">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:10.5px;color:#94a3b8">
              <span>Sinapses Conectadas (<b id="nbCount" style="color:#38bdf8">0</b>)</span>
              <span>Clique p/ navegar</span>
            </div>
            <div id="selNeighbors" class="neighbors"></div>
          </div>
        </div>
      </div>

      <!-- TAB 2: BRAIN 16D & HEALTH -->
      <div class="tab-panel" id="tab-brain16d">
        <div class="card">
          <h3>🧬 Radar Cognitivo 16D <span id="domDimBadge" style="font-size:10px;color:#fbbf24;text-transform:none"></span></h3>
          <div class="radar-wrap">
            <canvas id="radar16d" width="580" height="440"></canvas>
          </div>
        </div>

        <div class="card">
          <h3>🧪 Neuromoduladores & Homeostase</h3>
          <div id="neuroGrid" class="meter-grid"></div>
        </div>

        <div class="card">
          <h3>Dimensões Cerebrais (D0–D15) <span style="font-size:9.5px;color:#64748b;text-transform:none">Clique p/ destacar</span></h3>
          <div id="dimsList" style="display:flex;flex-direction:column;gap:4px;font-size:11px"></div>
        </div>
      </div>

      <!-- TAB 3: CONNECTOME & WIKI -->
      <div class="tab-panel" id="tab-connectome">
        <div class="card">
          <h3>🕸 Tratos Sinápticos (Filtro Rápido)</h3>
          <div id="legendList" class="legend-list"></div>
        </div>

        <div class="card">
          <h3>⚡ Eventos & Acoplamentos Ativos</h3>
          <div id="eventsList" class="dom-list"></div>
          <div id="couplingsList" class="dom-list" style="margin-top:7px"></div>
        </div>

        <div class="card">
          <h3>📚 Domínios Wikipedia (<span id="wikiCountBadge">0</span>)</h3>
          <div id="domainsList" class="dom-list"></div>
        </div>
      </div>
    </div>
  </aside>
</main>

<script>
let DATA = __PAYLOAD_JSON__;

const canvas = document.getElementById('net');
const ctx = canvas.getContext('2d');
const radarCanvas = document.getElementById('radar16d');
const rctx = radarCanvas.getContext('2d');
const tooltipEl = document.getElementById('tooltip');

// Visual & interaction state
let viewMode = 'tesseract'; // 'tesseract' | 'cortex' | 'sphere' | 'matrix'
let autoRotate = true;
let autoTour = false;
let tourTimer = 0;
let rotSpeed = 1.0;
let showBackbone = true;
let filtroTrato = 'all';
let colorMode = 'block';
let filterW = 'all';
let filterBlock = null;
let searchQuery = '';
let selectedId = null;
let hoveredId = null;
let activeDimKey = null;

// Camera & 4D angles
let zoom = 1.0, targetZoom = 1.0;
let angXZ = 0.48, angYZ = 0.24, angXW = 0.15, angYW = 0.08;
let velXZ = 0, velYZ = 0;
let dragging = false, dragMoved = false, lastMX = 0, lastMY = 0, downMX = 0, downMY = 0;
let pinchDist0 = 0, zoom0 = 1.0;

// Caches & animation structures
let cw = 900, ch = 600, dpr = 1;
let projected = {};
let prevPos = {};
let morphT = 1.0;
let layerMap = {};
let adjMap = {};
let pulses = [];
let shockwaves = [];
let stars = [];
let fpsFrames = 0, fpsLast = performance.now(), currentFps = 60;
let liveEnergyOverrides = {};
let simDimEnergies = null;

const TRACT_META = {
  neuroplasticity_master_tract: { label: 'Neuroplasticidade Total (B10 ↔ Tudo)', color: '#10b981', rgba: 'rgba(16,185,129,', lw: 1.55, priority: true },
  tesseract_4d_edge:            { label: 'Tesseracto 4D (Hiperplanos W)',        color: '#06b6d4', rgba: 'rgba(6,182,212,',   lw: 1.15, priority: true },
  deep_multidim_bridge:         { label: 'Hiper-Pontes 16D Profundas',           color: '#e879f9', rgba: 'rgba(232,121,249,', lw: 1.30, priority: true },
  pfit_frontoparietal:          { label: 'Trato P-FIT (4 Fascículos)',           color: '#facc15', rgba: 'rgba(250,204,21,',  lw: 1.35, priority: true },
  wiki_associative_bridge:      { label: 'Pontes Associativas Wikipedia',        color: '#fb923c', rgba: 'rgba(251,146,60,',  lw: 1.25, priority: true },
  rich_club_workspace:          { label: 'Rich-Club Global Workspace',           color: '#38bdf8', rgba: 'rgba(56,189,248,',  lw: 1.10, priority: true },
  top_down_recurrent:           { label: 'Retorno Top-Down (Predictive)',        color: '#c084fc', rgba: 'rgba(192,132,252,', lw: 1.30, priority: true },
  corpus_callosum:              { label: 'Corpo Caloso (Inter-Hemisférico)',     color: '#f472b6', rgba: 'rgba(244,114,182,', lw: 0.90, priority: false },
  seq:                          { label: 'Fluxo Sequencial (Stride 1)',          color: '#64748b', rgba: 'rgba(148,163,184,', lw: 0.65, priority: false },
  interlace_short:              { label: 'Entrelaçamento Curto (Stride 2)',      color: '#475569', rgba: 'rgba(100,116,139,', lw: 0.55, priority: false },
  interlace_mid:                { label: 'Entrelaçamento Médio (Stride 5)',      color: '#475569', rgba: 'rgba(100,116,139,', lw: 0.50, priority: false },
  interlace_long:               { label: 'Entrelaçamento Longo (Stride 10)',     color: '#475569', rgba: 'rgba(100,116,139,', lw: 0.50, priority: false },
  interlace_deep:               { label: 'Entrelaçamento Profundo (Stride 16)',  color: '#334155', rgba: 'rgba(100,116,139,', lw: 0.45, priority: false },
  interlace_hyper:              { label: 'Entrelaçamento Hiper (Stride 32)',     color: '#334155', rgba: 'rgba(100,116,139,', lw: 0.45, priority: false },
};

const W_COLORS = ['#38bdf8', '#22d3ee', '#34d399', '#a3e635', '#facc15', '#fb923c', '#f472b6', '#c084fc'];

// Anatomical 3D centers for macro-blocks B01..B16 in Cortex 3D mode (normalized brain space)
const CORTEX_CENTERS = {
  B01: { x: 0.0, y: 0.12, z: -1.18, spread: 0.36 },  // Occipital / Primary Sensory
  B02: { x: 0.0, y: 0.42, z: -0.35, spread: 0.30 },  // Amygdala & Insula (deep limbic)
  B03: { x: 0.0, y: 0.32, z: -0.58, spread: 0.42 },  // Temporal Semantic (lateral)
  B04: { x: 0.0, y: -0.62, z: -0.52, spread: 0.38 }, // Parietal Associative (top-back)
  B05: { x: 0.0, y: 0.28, z: -0.15, spread: 0.28 },  // Hippocampus (medial temporal)
  B06: { x: 0.0, y: 0.05, z: -0.05, spread: 0.25 },  // Thalamus (central core)
  B07: { x: 0.0, y: -0.45, z: 0.25, spread: 0.36 },  // External Exploration (superior frontal)
  B08: { x: 0.0, y: -0.18, z: 1.05, spread: 0.38 },  // Prefrontal DLPFC (front)
  B09: { x: 0.0, y: -0.22, z: 0.35, spread: 0.26 },  // Anterior Cingulate ACC (medial)
  B10: { x: 0.0, y: -0.35, z: -0.02, spread: 0.32 }, // Global Workspace (central crown)
  B11: { x: 0.0, y: -0.72, z: 0.05, spread: 0.34 },  // 4D Space-Time (dorsal crown)
  B12: { x: 0.0, y: -0.52, z: 0.72, spread: 0.34 },  // 4D Hyperplane W (frontopolar)
  B13: { x: 0.0, y: -0.55, z: -0.82, spread: 0.34 }, // Math & BNCC (intraparietal)
  B14: { x: 0.0, y: 0.56, z: -0.78, spread: 0.32 },  // World Model / Cerebellum (back-low)
  B15: { x: 0.0, y: 0.35, z: 0.65, spread: 0.34 },   // Cyber-Immune (orbitofrontal)
  B16: { x: 0.0, y: -0.08, z: 1.28, spread: 0.32 },  // 16D Superintelligence (frontal pole apex)
};

// Dimension -> Macro-Block affinity for interactive highlighting & stimulus waves
const DIM_BLOCKS = {
  semantica: ['B01', 'B03', 'B05'],
  logica_causal: ['B04', 'B11', 'B13'],
  temporal_contexto: ['B05', 'B11', 'B12'],
  executiva_etica: ['B08', 'B09', 'B15'],
  modelo_mundo: ['B04', 'B14', 'B11'],
  metacognitiva: ['B09', 'B10', 'B12', 'B16'],
  emocional_social: ['B02', 'B06', 'B08'],
  sensorial_vocal: ['B01', 'B06', 'B07'],
  ciber_imunidade: ['B02', 'B09', 'B15'],
  evolucao_quantica: ['B10', 'B12', 'B16'],
  memoria_episodica: ['B05', 'B06', 'B10'],
  motora_procedural: ['B08', 'B11', 'B14'],
  atencao_saliencia: ['B01', 'B06', 'B09'],
  motivacao_recompensa: ['B07', 'B10', 'B14'],
  interocepcao_homeostase: ['B02', 'B09', 'B10'],
  imaginacao_dmn: ['B12', 'B14', 'B16'],
};

function initStars() {
  stars = [];
  for (let i = 0; i < 130; i++) {
    stars.push({
      x: Math.random(),
      y: Math.random(),
      r: 0.5 + Math.random() * 1.4,
      a: 0.15 + Math.random() * 0.55,
      tw: 0.0008 + Math.random() * 0.0022,
      ph: Math.random() * Math.PI * 2,
    });
  }
}

function buildIndices() {
  layerMap = {};
  adjMap = {};
  const layers = DATA.layers || [];
  const total = layers.length || 512;
  const golden = Math.PI * (3 - Math.sqrt(5));

  layers.forEach((l, i) => {
    layerMap[l.id] = l;
    adjMap[l.id] = [];

    // Precompute deterministic 3D Cortex position
    const bc = CORTEX_CENTERS[l.block_id] || { x: 0, y: 0, z: 0, spread: 0.35 };
    const hemiSign = (l.index % 2 === 1) ? -1 : 1; // Left analytic (-X), Right holistic (+X)
    const localIdx = (l.index - 1) % 32;
    const phi = Math.acos(1 - 2 * ((localIdx + 0.5) / 32));
    const theta = golden * localIdx + l.index * 0.17;
    const rad = bc.spread * (0.45 + 0.55 * Math.cbrt((localIdx + 1) / 32));
    const lateralOffset = (l.block_id === 'B06' || l.block_id === 'B09' || l.block_id === 'B10') ? 0.24 : 0.66;
    l._cortex = {
      x: hemiSign * (lateralOffset + Math.abs(Math.sin(phi) * Math.cos(theta)) * rad * 1.15),
      y: bc.y + Math.cos(phi) * rad * 0.85,
      z: bc.z + Math.sin(phi) * Math.sin(theta) * rad * 0.95,
    };

    // Precompute concentric Fibonacci Sphere 16D position (8 concentric W-shells)
    const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
    const wShell = c4.w || 0; // 0..7
    const idxInW = (l.index - 1) % 64;
    const sPhi = Math.acos(1 - 2 * ((idxInW + 0.5) / 64));
    const sTheta = golden * idxInW + wShell * 0.9;
    const shellR = 0.52 + (wShell / 7) * 0.96;
    l._sphere = {
      x: Math.sin(sPhi) * Math.cos(sTheta) * shellR,
      y: Math.cos(sPhi) * shellR,
      z: Math.sin(sPhi) * Math.sin(sTheta) * shellR,
    };
  });

  (DATA.edges || []).forEach(e => {
    if (adjMap[e.from]) adjMap[e.from].push({ peer: e.to, dir: 'out', kind: e.kind, bundle: e.bundle, reason: e.reason, myelination: e.myelination });
    if (adjMap[e.to]) adjMap[e.to].push({ peer: e.from, dir: 'in', kind: e.kind, bundle: e.bundle, reason: e.reason, myelination: e.myelination });
  });
}

function heatColor(val01) {
  const v = Math.max(0, Math.min(1, val01));
  // Deep indigo -> Cyan -> Emerald -> Gold -> Magenta-Hot
  const stops = [
    [30, 58, 138],
    [14, 165, 233],
    [16, 185, 129],
    [250, 204, 21],
    [244, 63, 94],
  ];
  const scaled = v * (stops.length - 1);
  const idx = Math.min(stops.length - 2, Math.floor(scaled));
  const f = scaled - idx;
  const a = stops[idx], b = stops[idx + 1];
  const r = Math.round(a[0] + (b[0] - a[0]) * f);
  const g = Math.round(a[1] + (b[1] - a[1]) * f);
  const bl = Math.round(a[2] + (b[2] - a[2]) * f);
  return `rgb(${r},${g},${bl})`;
}

function getLayerColor(l) {
  if (colorMode === 'block') return l.color || '#38bdf8';
  if (colorMode === 'hebbian') return heatColor((Number(l.hebbian_bias || 0) + 0.25) / 1.15);
  if (colorMode === 'ewc') return heatColor((Number(l.ewc_importance || 0.14) - 0.13) / 0.085);
  if (colorMode === 'bcm') return heatColor((Number(l.bcm_theta || 0.22) - 0.18) / 0.15);
  if (colorMode === 'hemisphere') return (l.index % 2 === 1) ? '#38bdf8' : '#f472b6';
  if (colorMode === 'hyperplane') return W_COLORS[(l.coords_4d ? l.coords_4d.w : 0) % W_COLORS.length];
  return l.color || '#38bdf8';
}

function matchesFilter(l) {
  if (filterW !== 'all' && String((l.coords_4d || {}).w) !== filterW) return false;
  if (filterBlock && l.block_id !== filterBlock) return false;
  if (activeDimKey) {
    const allowed = DIM_BLOCKS[activeDimKey] || [];
    if (allowed.length && !allowed.includes(l.block_id)) return false;
  }
  if (searchQuery) {
    const q = searchQuery;
    const hay = `${l.id} ${l.role} ${l.block_id} ${l.block_name} ${l.brain_area} ${l.hemisphere}`.toLowerCase();
    if (!hay.includes(q)) return false;
  }
  return true;
}

function isFilterActive() {
  return filterW !== 'all' || !!filterBlock || !!activeDimKey || !!searchQuery;
}

function renderMeta() {
  const s = DATA.stats || {};
  const totalLayers = s.total_layers || (DATA.layers || []).length || 512;
  const totalSyn = s.total_synapses || (totalLayers * totalLayers);
  const micro16d = s.total_tensor_synapses_16d || s.total_tensor_synapses_10d || 25165824;
  const sb = s.synapse_breakdown || {};

  document.getElementById('subVersion').textContent =
    `${totalLayers} Camadas (4×4×4×8) • ${totalSyn.toLocaleString('pt-BR')} Sinapses • ${(micro16d / 1e6).toFixed(2).replace('.', ',')}M Micro-Sinapses ${s.dimensions_count || 16}D`;

  document.getElementById('statsPills').innerHTML =
    `<span class="pill live"><span class="live-dot"></span><b id="liveClock">${new Date().toLocaleTimeString('pt-BR')}</b> • <span id="fpsReadout">${currentFps}fps</span></span>` +
    `<span class="pill">Passes: <b>${(s.total_passes || 0).toLocaleString('pt-BR')}</b></span>` +
    `<span class="pill">Plasticidade: <b>${(s.plasticity_gain || 5.0).toFixed(1)}×</b></span>` +
    `<span class="pill">P-FIT: <b>${Math.round((s.pfit_integration || 0.97) * 100)}%</b></span>` +
    `<span class="pill">Skills: <b>${s.skills_total || 0}</b></span>` +
    `<span class="pill">Wiki: <b>${(s.wiki_articles || 0).toLocaleString('pt-BR')}</b></span>`;

  // Populate tract filter select & interactive legend
  const tractOptions = [
    { key: 'all', label: `Todos os Tratos (${(DATA.edges || []).length.toLocaleString('pt-BR')} visíveis)` },
    { key: 'neuroplasticity_master_tract', label: `Neuroplasticidade B10 (${sb.neuroplasticity_master_tract || 48})` },
    { key: 'tesseract_4d_edge', label: `Tesseracto 4D W (${sb.tesseract_4d_edge || 192})` },
    { key: 'deep_multidim_bridge', label: `Hiper-Pontes 16D (${sb.deep_multidim_bridge || 160})` },
    { key: 'pfit_frontoparietal', label: `P-FIT 4 Fascículos (${sb.pfit_frontoparietal || 48})` },
    { key: 'rich_club_workspace', label: `Rich-Club Workspace (${sb.rich_club_workspace || 120})` },
    { key: 'wiki_associative_bridge', label: `Pontes Wikipedia (${sb.wiki_associative_bridge || 0})` },
    { key: 'top_down_recurrent', label: `Retorno Top-Down (${sb.top_down_recurrent || 18})` },
    { key: 'corpus_callosum', label: `Corpo Caloso (${sb.corpus_callosum || 256})` },
  ];
  const selTract = document.getElementById('selTract');
  selTract.innerHTML = tractOptions.map(o => `<option value="${o.key}">${o.label}</option>`).join('');
  selTract.value = filtroTrato;

  const legKeys = ['neuroplasticity_master_tract', 'tesseract_4d_edge', 'deep_multidim_bridge', 'pfit_frontoparietal', 'wiki_associative_bridge', 'rich_club_workspace', 'top_down_recurrent', 'corpus_callosum'];
  document.getElementById('legendList').innerHTML =
    `<div class="leg-item ${filtroTrato === 'all' ? 'active' : ''}" onclick="setTractFilter('all')">
      <div class="leg-left"><span class="leg-swatch" style="background:linear-gradient(90deg,#38bdf8,#e879f9,#facc15)"></span><span>Todos os Tratos Conectoma</span></div>
      <span class="leg-count">${(DATA.edges || []).length.toLocaleString('pt-BR')}</span>
    </div>` +
    legKeys.map(k => {
      const m = TRACT_META[k];
      const cnt = sb[k] || 0;
      return `<div class="leg-item ${filtroTrato === k ? 'active' : ''}" onclick="setTractFilter('${k}')">
        <div class="leg-left"><span class="leg-swatch" style="background:${m.color}"></span><span>${m.label}</span></div>
        <span class="leg-count">${cnt}</span>
      </div>`;
    }).join('');

  // Block quick-filter chips
  const activeSet = new Set(s.last_active_blocks || []);
  document.getElementById('blockStrip').innerHTML =
    `<button class="b-chip ${!filterBlock ? 'active' : ''}" onclick="toggleBlockFilter(null)">Todos</button>` +
    (DATA.macro_blocks || []).map(b => {
      const isAct = filterBlock === b.id;
      const isHot = activeSet.has(b.id);
      return `<button class="b-chip ${isAct ? 'active' : ''} ${isHot ? 'pulse-hot' : ''}" onclick="toggleBlockFilter('${b.id}')" title="${b.id} • ${b.name} (${b.area} • L${String(b.start).padStart(3,'0')}–L${String(b.end).padStart(3,'0')})"><span class="dot" style="background:${b.color}"></span>${b.id}</button>`;
    }).join('');

  // Neuromodulators & Health gauges
  const nm = s.neuromodulators || { dopamine: 0.85, acetylcholine: 0.6, norepinephrine: 0.78 };
  const gauges = [
    { name: 'Dopamina (DA)', val: nm.dopamine || 0.85, col: '#4ade80' },
    { name: 'Acetilcolina (ACh)', val: nm.acetylcholine || 0.55, col: '#38bdf8' },
    { name: 'Noradrenalina (NE)', val: nm.norepinephrine || 0.78, col: '#fb923c' },
    { name: 'Coerência Hemisf.', val: s.hemispheric_coherence || 0.95, col: '#22d3ee' },
    { name: 'Integração P-FIT', val: s.pfit_integration || 0.96, col: '#facc15' },
    { name: 'Converg. Metacog.', val: s.metacognitive_convergence || 0.94, col: '#c084fc' },
    { name: 'Sinergia 16D', val: s.cross_dimensional_synergy || 0.67, col: '#e879f9' },
    { name: 'Vigilância Imune', val: s.immune_vigilance || 1.0, col: '#f43f5e' },
  ];
  document.getElementById('neuroGrid').innerHTML = gauges.map(g => {
    const pct = Math.max(0, Math.min(100, Math.round(g.val * 100)));
    return `<div class="meter">
      <div class="meter-top"><span>${g.name}</span><b>${pct}%</b></div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${g.col}"></div></div>
    </div>`;
  }).join('');

  renderDimensionsAndRadar();

  // Events & Couplings
  const evs = s.fluent_events || {};
  document.getElementById('eventsList').innerHTML = Object.entries(evs)
    .sort((a, b) => b[1] - a[1])
    .map(([k, v]) => `<span class="dom cyan">${k.replace(/_/g, ' ')}: <b>${v}</b></span>`).join('') || '<span style="font-size:11px;color:#64748b">Sem eventos registrados.</span>';

  const coups = s.block_couplings || {};
  document.getElementById('couplingsList').innerHTML = Object.entries(coups)
    .map(([k, v]) => `<span class="dom purple">${k}: ${Number(v).toFixed(3)}</span>`).join('');

  // Wikipedia domains
  const doms = s.wiki_domains || {};
  const entries = Object.entries(doms).sort((a, b) => b[1] - a[1]);
  document.getElementById('wikiCountBadge').textContent = `${entries.length} domínios • ${s.wiki_articles || 0} artigos`;
  document.getElementById('domainsList').innerHTML = entries.map(([k, v]) =>
    `<span class="dom">${k}: ${v}</span>`
  ).join('') || '<span style="font-size:11px;color:#64748b">Nenhum domínio indexado localmente.</span>';
}

function renderDimensionsAndRadar() {
  const s = DATA.stats || {};
  const dims = DATA.flow_dimensions || [];
  const dEn = simDimEnergies || s.dimension_energies || {};
  const domKey = simDimEnergies
    ? Object.entries(simDimEnergies).sort((a, b) => b[1] - a[1])[0]?.[0]
    : (s.dominant_dimension || '');
  const domObj = dims.find(d => d.key === domKey);
  document.getElementById('domDimBadge').textContent = domObj ? `★ ${domObj.id} ${domObj.name.split(' ')[0]}` : '';

  document.getElementById('dimsList').innerHTML = dims.map(d => {
    const raw = dEn[d.key] !== undefined ? Number(dEn[d.key]) : 0.55;
    const pct = Math.min(100, Math.max(4, Math.round(raw * 100)));
    const syn = (d.synopsis || '').replace(/"/g, '&quot;');
    const isAct = activeDimKey === d.key;
    return `<div class="dim-item ${isAct ? 'active' : ''}" title="${syn}" onclick="toggleDimFilter('${d.key}')">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <span><b style="color:${d.color}">${d.id}</b> ${d.name}</span>
        <span style="font-variant-numeric:tabular-nums;color:#cbd5e1">${pct}%</span>
      </div>
      <div class="bar-track" style="margin-top:3px"><div class="bar-fill" style="width:${pct}%;background:${d.color}"></div></div>
    </div>`;
  }).join('');

  drawRadar16D(dims, dEn);
}

function drawRadar16D(dims, dEn) {
  const W = radarCanvas.width, H = radarCanvas.height;
  rctx.clearRect(0, 0, W, H);
  if (!dims.length) return;
  const cx = W / 2, cy = H / 2 + 4;
  const R = Math.min(W, H) * 0.36;
  const n = dims.length;

  // Concentric rings
  for (let ring = 1; ring <= 4; ring++) {
    const rr = (R * ring) / 4;
    rctx.beginPath();
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(a) * rr;
      const y = cy + Math.sin(a) * rr;
      if (i === 0) rctx.moveTo(x, y); else rctx.lineTo(x, y);
    }
    rctx.strokeStyle = ring === 4 ? 'rgba(56,189,248,0.28)' : 'rgba(148,163,184,0.12)';
    rctx.lineWidth = 1.2;
    rctx.stroke();
  }

  // Spokes & labels
  const pts = [];
  for (let i = 0; i < n; i++) {
    const d = dims[i];
    const a = (i / n) * Math.PI * 2 - Math.PI / 2;
    const val = Math.max(0.1, Math.min(1.0, Number(dEn[d.key] ?? 0.55)));
    const sx = cx + Math.cos(a) * R;
    const sy = cy + Math.sin(a) * R;
    rctx.beginPath();
    rctx.moveTo(cx, cy);
    rctx.lineTo(sx, sy);
    rctx.strokeStyle = 'rgba(148,163,184,0.14)';
    rctx.lineWidth = 1;
    rctx.stroke();

    const lx = cx + Math.cos(a) * (R + 24);
    const ly = cy + Math.sin(a) * (R + 18);
    rctx.fillStyle = activeDimKey === d.key ? '#ffffff' : d.color;
    rctx.font = 'bold 18px Segoe UI, sans-serif';
    rctx.textAlign = 'center';
    rctx.textBaseline = 'middle';
    rctx.fillText(d.id, lx, ly);

    pts.push({ x: cx + Math.cos(a) * R * val, y: cy + Math.sin(a) * R * val, col: d.color });
  }

  // Filled energy polygon
  const grad = rctx.createRadialGradient(cx, cy, 8, cx, cy, R);
  grad.addColorStop(0, 'rgba(56,189,248,0.45)');
  grad.addColorStop(0.65, 'rgba(168,85,247,0.32)');
  grad.addColorStop(1, 'rgba(34,211,238,0.18)');
  rctx.beginPath();
  pts.forEach((p, idx) => idx === 0 ? rctx.moveTo(p.x, p.y) : rctx.lineTo(p.x, p.y));
  rctx.closePath();
  rctx.fillStyle = grad;
  rctx.fill();
  rctx.strokeStyle = '#38bdf8';
  rctx.lineWidth = 2.5;
  rctx.stroke();

  // Vertex dots
  pts.forEach(p => {
    rctx.beginPath();
    rctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2);
    rctx.fillStyle = p.col;
    rctx.fill();
  });
}

function initPulses() {
  const allEdges = DATA.edges || [];
  pulses = [];
  const prio = allEdges.filter(e => TRACT_META[e.kind]?.priority);
  const pool = prio.length ? prio : allEdges;
  const dimColors = (DATA.flow_dimensions || []).map(d => d.color);
  const targetCount = Math.min(180, pool.length);
  const step = Math.max(1, Math.floor(pool.length / targetCount));
  for (let i = 0; i < pool.length && pulses.length < targetCount; i += step) {
    const e = pool[i];
    pulses.push({
      from: e.from,
      to: e.to,
      kind: e.kind,
      t: (i * 0.073) % 1,
      speed: 0.0055 + (i % 7) * 0.0014,
      color: dimColors.length ? dimColors[i % dimColors.length] : '#38bdf8',
      boost: 0,
    });
  }
}

function resize() {
  const r = canvas.getBoundingClientRect();
  dpr = Math.min(2, window.devicePixelRatio || 1);
  cw = Math.max(360, r.width);
  ch = Math.max(320, r.height);
  canvas.width = Math.round(cw * dpr);
  canvas.height = Math.round(ch * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function rotate3D(x3, y3, z3) {
  const cXZ = Math.cos(angXZ), sXZ = Math.sin(angXZ);
  let rx = x3 * cXZ - z3 * sXZ;
  let rz = x3 * sXZ + z3 * cXZ;
  const cYZ = Math.cos(angYZ), sYZ = Math.sin(angYZ);
  let ry = y3 * cYZ - rz * sYZ;
  rz = y3 * sYZ + rz * cYZ;
  return [rx, ry, rz];
}

function project4D(l) {
  const cx = cw / 2, cy = ch / 2;
  if (viewMode === 'matrix') {
    // Proper 16 blocks × 32 layers grid (512 layers fully visible, zero overflow!)
    const padL = 56, padR = 24, padT = 84, padB = 72;
    const idx = l.index - 1;
    const blkIdx = Math.floor(idx / 32); // 0..15 (rows)
    const colIdx = idx % 32;             // 0..31 (cols)
    const usableW = Math.max(240, cw - padL - padR);
    const usableH = Math.max(220, ch - padT - padB);
    const x = padL + (colIdx / 31) * usableW;
    const y = padT + (blkIdx / 15) * usableH;
    return { x, y, depth: 0.5, scale: 0.92, layer: l };
  }

  let x3, y3, z3, wNorm = 0;

  if (viewMode === 'cortex') {
    const p = l._cortex || { x: 0, y: 0, z: 0 };
    [x3, y3, z3] = rotate3D(p.x * 1.15, p.y * 1.15, p.z * 1.15);
  } else if (viewMode === 'sphere') {
    const p = l._sphere || { x: 0, y: 0, z: 0 };
    const c4 = l.coords_4d || { w: 0 };
    wNorm = (c4.w - 3.5) * 0.25;
    // Gentle counter-rotation by W-shell
    const shAng = angXW * (0.25 + (c4.w % 4) * 0.12) * (c4.w % 2 === 0 ? 1 : -1);
    const cs = Math.cos(shAng), sn = Math.sin(shAng);
    const sx = p.x * cs - p.z * sn;
    const sz = p.x * sn + p.z * cs;
    [x3, y3, z3] = rotate3D(sx, p.y, sz);
  } else {
    // True 4D Hyper-Tesseract (4×4×4×8) — properly centered & singularity-free!
    const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
    let x = (c4.x - 1.5) * 0.72;
    let y = (c4.y - 1.5) * 0.72;
    let z = (c4.z - 1.5) * 0.72;
    let w = (c4.w - 3.5) * 0.34; // [-1.19, +1.19], strictly bounded inside 4D camera!

    const cXW = Math.cos(angXW), sXW = Math.sin(angXW);
    let nx = x * cXW - w * sXW;
    let nw = x * sXW + w * cXW;
    x = nx; w = nw;

    const cYW = Math.cos(angYW), sYW = Math.sin(angYW);
    let ny = y * cYW - w * sYW;
    nw = y * sYW + w * cYW;
    y = ny; w = nw;

    wNorm = w;
    const p4 = 2.85 / (3.95 - w);
    [x3, y3, z3] = rotate3D(x * p4, y * p4, z * p4);
  }

  const baseScale = Math.min(cw, ch) * 0.32 * zoom;
  const p3 = 2.95 / (4.45 - z3);
  return {
    x: cx + x3 * p3 * baseScale,
    y: cy + y3 * p3 * baseScale,
    depth: z3 + wNorm * 0.25,
    scale: p3,
    layer: l,
  };
}

function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

function triggerMorph() {
  prevPos = {};
  Object.entries(projected).forEach(([id, p]) => { prevPos[id] = { x: p.x, y: p.y }; });
  morphT = 0;
}

function drawBackdrop(now) {
  // Subtle nebula glow at center
  const g = ctx.createRadialGradient(cw * 0.48, ch * 0.48, 10, cw * 0.48, ch * 0.48, Math.max(cw, ch) * 0.56);
  g.addColorStop(0, 'rgba(14, 165, 233, 0.09)');
  g.addColorStop(0.45, 'rgba(99, 102, 241, 0.04)');
  g.addColorStop(1, 'rgba(2, 6, 15, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, cw, ch);

  // Twinkling cosmic starfield
  for (let i = 0; i < stars.length; i++) {
    const s = stars[i];
    const alpha = s.a * (0.6 + 0.4 * Math.sin(now * s.tw + s.ph));
    ctx.fillStyle = `rgba(186, 230, 253, ${alpha.toFixed(3)})`;
    ctx.beginPath();
    ctx.arc(s.x * cw, s.y * ch, s.r, 0, Math.PI * 2);
    ctx.fill();
  }

  // Matrix row labels when in matrix mode
  if (viewMode === 'matrix') {
    const padT = 84, padB = 72;
    const usableH = Math.max(220, ch - padT - padB);
    ctx.font = 'bold 10px Segoe UI, sans-serif';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    (DATA.macro_blocks || []).forEach((b, idx) => {
      const y = padT + (idx / 15) * usableH;
      ctx.fillStyle = b.color;
      ctx.fillText(b.id, 42, y);
    });
  } else if (viewMode === 'cortex') {
    // Subtle hemisphere annotations
    ctx.font = '600 10.5px Segoe UI, sans-serif';
    ctx.fillStyle = 'rgba(148,163,184,0.42)';
    ctx.textAlign = 'center';
    ctx.fillText('HEMISFÉRIO ESQUERDO (ANALÍTICO)  ↔  CORPO CALOSO  ↔  HEMISFÉRIO DIREITO (HOLÍSTICO)', cw / 2, ch - 68);
  }
}

function draw(now) {
  ctx.clearRect(0, 0, cw, ch);

  // FPS tracker
  fpsFrames++;
  if (now - fpsLast >= 700) {
    currentFps = Math.round((fpsFrames * 1000) / (now - fpsLast));
    fpsFrames = 0;
    fpsLast = now;
    const fpsEl = document.getElementById('fpsReadout');
    if (fpsEl) fpsEl.textContent = `${currentFps}fps`;
  }

  // Smooth zoom & drag inertia
  zoom += (targetZoom - zoom) * 0.14;
  if (!dragging) {
    angXZ += velXZ;
    angYZ += velYZ;
    velXZ *= 0.91;
    velYZ *= 0.91;
  }

  if (autoRotate && viewMode !== 'matrix' && !dragging) {
    angXZ += 0.0042 * rotSpeed;
    if (viewMode === 'tesseract' || viewMode === 'sphere') {
      angXW += 0.0031 * rotSpeed;
      angYW += 0.0019 * rotSpeed;
    }
  }

  if (autoTour) {
    tourTimer += 0.016;
    if (tourTimer > 3.2) {
      tourTimer = 0;
      const hubs = (DATA.layers || []).filter(l => l.is_rich_club_hub);
      if (hubs.length) {
        const curIdx = hubs.findIndex(h => h.id === selectedId);
        const nextHub = hubs[(curIdx + 1) % hubs.length];
        selectLayer(nextHub.id, false);
        spawnShockwave(nextHub.id, nextHub.color);
      }
    }
  }

  if (morphT < 1.0) {
    morphT = Math.min(1.0, morphT + 0.045);
  }
  const mEase = easeOutCubic(morphT);

  drawBackdrop(now);

  // Project all 512 layers
  const filtering = isFilterActive();
  const focusId = selectedId || hoveredId;
  const focusNeighbors = new Set();
  if (focusId && adjMap[focusId]) {
    focusNeighbors.add(focusId);
    adjMap[focusId].forEach(n => focusNeighbors.add(n.peer));
  }

  projected = {};
  const listProj = (DATA.layers || []).map(l => {
    const p = project4D(l);
    if (morphT < 1.0 && prevPos[l.id]) {
      p.x = prevPos[l.id].x + (p.x - prevPos[l.id].x) * mEase;
      p.y = prevPos[l.id].y + (p.y - prevPos[l.id].y) * mEase;
    }
    p.matched = matchesFilter(l);
    projected[l.id] = p;
    return p;
  });

  // Draw Synaptic Edges
  const edges = DATA.edges || [];
  for (let i = 0; i < edges.length; i++) {
    const e = edges[i];
    if (filtroTrato !== 'all' && e.kind !== filtroTrato) continue;
    const meta = TRACT_META[e.kind];
    const isPriority = meta ? meta.priority : false;
    const touchesFocus = focusId && (e.from === focusId || e.to === focusId);

    // Performance & visual clarity: hide dense backbone when toggled off unless connected to focused node
    if (!showBackbone && !isPriority && filtroTrato === 'all' && !touchesFocus) continue;

    const a = projected[e.from], b = projected[e.to];
    if (!a || !b) continue;

    if (filtering && !a.matched && !b.matched && !touchesFocus) continue;

    let alpha = isPriority ? 0.30 : 0.075;
    let lw = meta ? meta.lw : 0.7;
    if (filtroTrato !== 'all') alpha = Math.min(0.68, alpha * 2.1);
    if (filtering && a.matched && b.matched) alpha = Math.min(0.62, alpha * 1.6);
    if (focusId) {
      if (touchesFocus) { alpha = 0.92; lw = Math.max(lw + 0.9, 2.0); }
      else { alpha *= 0.22; }
    }

    ctx.strokeStyle = touchesFocus ? `rgba(56,189,248,${alpha})` : `${meta ? meta.rgba : 'rgba(148,163,184,'}${alpha.toFixed(3)})`;
    ctx.lineWidth = lw;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }

  // Animated synaptic comet pulses
  for (let i = 0; i < pulses.length; i++) {
    const p = pulses[i];
    if (filtroTrato !== 'all' && p.kind !== filtroTrato) continue;
    const a = projected[p.from], b = projected[p.to];
    if (!a || !b) continue;
    if (filtering && !a.matched && !b.matched) continue;

    const spd = p.speed * (0.65 + rotSpeed * 0.6) * (p.boost > 0 ? 1.85 : 1.0);
    p.t = (p.t + spd) % 1;
    if (p.boost > 0) p.boost = Math.max(0, p.boost - 0.008);

    const tHead = p.t;
    const tTail = Math.max(0, p.t - (p.boost > 0 ? 0.14 : 0.08));
    const hx = a.x + (b.x - a.x) * tHead;
    const hy = a.y + (b.y - a.y) * tHead;
    const tx = a.x + (b.x - a.x) * tTail;
    const ty = a.y + (b.y - a.y) * tTail;

    const grad = ctx.createLinearGradient(tx, ty, hx, hy);
    grad.addColorStop(0, 'rgba(56,189,248,0)');
    grad.addColorStop(1, p.color);
    ctx.strokeStyle = grad;
    ctx.lineWidth = p.boost > 0 ? 2.6 : 1.6;
    ctx.beginPath();
    ctx.moveTo(tx, ty);
    ctx.lineTo(hx, hy);
    ctx.stroke();

    const pr = (p.boost > 0 ? 3.2 : 2.1) * ((a.scale + b.scale) * 0.5);
    ctx.fillStyle = p.color;
    ctx.beginPath();
    ctx.arc(hx, hy, pr, 0, Math.PI * 2);
    ctx.fill();
  }

  // Expanding cognitive shockwaves
  for (let i = shockwaves.length - 1; i >= 0; i--) {
    const sw = shockwaves[i];
    sw.r += 2.6;
    sw.alpha -= 0.022;
    if (sw.alpha <= 0) { shockwaves.splice(i, 1); continue; }
    const pos = projected[sw.layerId];
    if (!pos) continue;
    ctx.save();
    ctx.globalAlpha = sw.alpha;
    ctx.strokeStyle = sw.color;
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.arc(pos.x, pos.y, sw.r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // Decay stimulus energy boosts
  Object.keys(liveEnergyOverrides).forEach(id => {
    liveEnergyOverrides[id] *= 0.985;
    if (liveEnergyOverrides[id] < 0.02) delete liveEnergyOverrides[id];
  });

  // Painter's algorithm (Z-buffer: farthest first)
  listProj.sort((u, v) => u.depth - v.depth);

  for (let i = 0; i < listProj.length; i++) {
    const p = listProj[i];
    const l = p.layer;
    const isSel = l.id === selectedId;
    const isHov = l.id === hoveredId;
    const isNb = focusId && focusNeighbors.has(l.id);
    const boost = liveEnergyOverrides[l.id] || 0;
    const nodeColor = getLayerColor(l);

    let alpha = Math.max(0.28, Math.min(1.0, 0.56 + p.depth * 0.24));
    if (filtering && !p.matched && !isSel && !isHov) alpha *= 0.14;
    else if (focusId && !isNb && !isSel && !isHov) alpha *= 0.28;
    if (isSel || isHov || boost > 0.2) alpha = 1.0;

    const baseRad = isSel ? 12.2 : isHov ? 10.2 : l.is_rich_club_hub ? 8.8 : 5.6;
    const energyFactor = 0.88 + (l.energy || 0.7) * 0.22 + boost * 0.45;
    const rad = Math.max(3.4, baseRad * energyFactor * p.scale);

    ctx.save();
    ctx.globalAlpha = alpha;

    // Halo glow for hubs, selected, hovered, or stimulated nodes
    if (isSel || isHov || l.is_rich_club_hub || boost > 0.12) {
      ctx.shadowColor = nodeColor;
      ctx.shadowBlur = isSel ? 24 : (isHov || boost > 0.12) ? 18 : 11;
    }

    ctx.fillStyle = (isSel || boost > 0.45) ? nodeColor : '#071021';
    ctx.strokeStyle = nodeColor;
    ctx.lineWidth = isSel ? 2.6 : isHov ? 2.2 : l.is_rich_club_hub ? 2.0 : 1.3;
    ctx.beginPath();
    ctx.arc(p.x, p.y, rad, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Rich-club inner ring
    if (l.is_rich_club_hub && !isSel) {
      ctx.strokeStyle = 'rgba(255,255,255,0.5)';
      ctx.lineWidth = 0.9;
      ctx.beginPath();
      ctx.arc(p.x, p.y, rad * 0.66, 0, Math.PI * 2);
      ctx.stroke();
    }

    ctx.restore();

    if ((rad >= 6.4 && alpha > 0.42) || isSel || isHov) {
      ctx.save();
      ctx.globalAlpha = Math.min(1, alpha + 0.15);
      ctx.fillStyle = (isSel || boost > 0.45) ? '#030712' : '#e2e8f0';
      ctx.font = `bold ${Math.max(7, Math.round(rad * 0.78))}px Segoe UI, sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(String(l.index), p.x, p.y + 0.5);
      ctx.restore();
    }
  }

  requestAnimationFrame(draw);
}

function spawnShockwave(layerId, color = '#38bdf8') {
  shockwaves.push({ layerId, color, r: 8, alpha: 0.95 });
}

function hitTest(mx, my) {
  let hit = null, bestD = 999;
  const vals = Object.values(projected);
  // Prefer closer (higher depth) nodes when overlapping
  for (let i = 0; i < vals.length; i++) {
    const p = vals[i];
    const dist = Math.hypot(p.x - mx, p.y - my);
    const radius = p.layer.is_rich_club_hub ? 15 : 12;
    if (dist <= radius && (dist < bestD || (Math.abs(dist - bestD) < 3 && hit && p.depth > hit.depth))) {
      bestD = dist;
      hit = p;
    }
  }
  return hit ? hit.layer : null;
}

function updateTooltip(l, mx, my) {
  if (!l) {
    tooltipEl.classList.remove('visible');
    return;
  }
  const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
  const deg = (adjMap[l.id] || []).length;
  tooltipEl.innerHTML = `
    <div class="tt-head">
      <span class="tt-id">${l.id} • ${l.role}</span>
      <span class="tt-tag" style="background:${l.color}">${l.block_id}</span>
    </div>
    <div class="tt-sub">${l.brain_area || l.block_name} • ${l.hemisphere || ''}${l.is_rich_club_hub ? ' • ★ Rich-Club' : ''}</div>
    <div class="tt-grid">
      <span>4D: <b>(${c4.x},${c4.y},${c4.z},W${c4.w})</b></span>
      <span>Sinapses: <b>${deg}</b></span>
      <span>Hebbian: <b>${Number(l.hebbian_bias || 0).toFixed(3)}</b></span>
      <span>EWC: <b>${Number(l.ewc_importance || 0).toFixed(3)}</b></span>
    </div>
  `;
  const pad = 16;
  const tw = 240, th = 105;
  let left = mx + 16;
  let top = my - 12;
  if (left + tw > cw - pad) left = mx - tw - 16;
  if (top + th > ch - pad) top = ch - th - pad;
  if (top < pad) top = pad;
  tooltipEl.style.left = `${left}px`;
  tooltipEl.style.top = `${top}px`;
  tooltipEl.classList.add('visible');
}

function selectLayer(id, switchToInspector = true) {
  const l = layerMap[id];
  if (!l) return;
  selectedId = id;
  if (switchToInspector) switchTab('inspector');

  const c4 = l.coords_4d || { x: 0, y: 0, z: 0, w: 0 };
  document.getElementById('selTitle').textContent = `${l.id} • ${l.role}`;
  document.getElementById('btnClearSel').style.display = 'inline-flex';
  document.getElementById('selDetail').innerHTML =
    `<b style="color:${l.color}">${l.block_id} — ${l.block_name}</b><br>` +
    `Área: <b>${l.brain_area || l.block_name}</b><br>` +
    `Coordenada 4D: <b>(X=${c4.x}, Y=${c4.y}, Z=${c4.z}, W=${c4.w})</b> • ${l.hemisphere}` +
    (l.is_rich_club_hub ? '<br><span style="color:#facc15;font-weight:600">★ Hub Rich-Club Global Workspace</span>' : '');

  const ePct = Math.round((l.energy || 0.7) * 100);
  const hPct = Math.round(Math.max(0, Math.min(100, ((Number(l.hebbian_bias || 0) + 0.25) / 1.15) * 100)));
  const ewcPct = Math.round(Math.max(0, Math.min(100, Number(l.ewc_importance || 0.15) * 420)));
  const bcmPct = Math.round(Math.max(0, Math.min(100, Number(l.bcm_theta || 0.24) * 280)));

  const metersEl = document.getElementById('selMeters');
  metersEl.style.display = 'grid';
  metersEl.innerHTML = `
    <div class="meter"><div class="meter-top"><span>Energia</span><b>${ePct}%</b></div><div class="bar-track"><div class="bar-fill" style="width:${ePct}%;background:${l.color}"></div></div></div>
    <div class="meter"><div class="meter-top"><span>Hebbian</span><b>${Number(l.hebbian_bias || 0).toFixed(3)}</b></div><div class="bar-track"><div class="bar-fill" style="width:${hPct}%;background:#34d399"></div></div></div>
    <div class="meter"><div class="meter-top"><span>EWC Imp.</span><b>${Number(l.ewc_importance || 0).toFixed(3)}</b></div><div class="bar-track"><div class="bar-fill" style="width:${ewcPct}%;background:#a855f7"></div></div></div>
    <div class="meter"><div class="meter-top"><span>BCM θ</span><b>${Number(l.bcm_theta || 0).toFixed(3)}</b></div><div class="bar-track"><div class="bar-fill" style="width:${bcmPct}%;background:#f59e0b"></div></div></div>
  `;

  const nbs = (adjMap[id] || []).slice().sort((a, b) => {
    const pa = TRACT_META[a.kind]?.priority ? 1 : 0;
    const pb = TRACT_META[b.kind]?.priority ? 1 : 0;
    return pb - pa;
  });
  document.getElementById('nbCount').textContent = String(nbs.length);
  document.getElementById('selNeighborsWrap').style.display = 'block';
  document.getElementById('selNeighbors').innerHTML = nbs.slice(0, 40).map(nb => {
    const peer = layerMap[nb.peer];
    const m = TRACT_META[nb.kind];
    const arrow = nb.dir === 'out' ? '→' : '←';
    const extra = nb.bundle ? ` [${nb.bundle}]` : (nb.reason ? ` (${nb.reason.split(':').pop()})` : '');
    return `<div class="nb-item" onclick="selectLayer('${nb.peer}', false);spawnShockwave('${nb.peer}','${peer ? peer.color : '#38bdf8'}')">
      <span><b style="color:${peer ? peer.color : '#38bdf8'}">${arrow} ${nb.peer}</b> <span style="color:#94a3b8">${peer ? peer.role : ''}</span></span>
      <span class="nb-kind" style="color:${m ? m.color : '#7dd3fc'}">${nb.kind.replace(/_/g, ' ').slice(0, 18)}${extra}</span>
    </div>`;
  }).join('');

  spawnShockwave(id, l.color);
}

function clearSelection() {
  selectedId = null;
  document.getElementById('selTitle').textContent = 'Inspecionar Camada (L001–L512)';
  document.getElementById('btnClearSel').style.display = 'none';
  document.getElementById('selDetail').textContent = 'Clique em qualquer um dos 512 neurônios-camada no canvas para visualizar coordenadas 4D (X,Y,Z,W), métricas de neuroplasticidade e navegar pelas sinapses conectadas.';
  document.getElementById('selMeters').style.display = 'none';
  document.getElementById('selNeighborsWrap').style.display = 'none';
}

// Cognitive 16D Stimulus Simulator (uses real FLOW_DIMENSIONS triggers!)
function normText(t) {
  return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

function presetSim(text) {
  document.getElementById('simInput').value = text;
  simularEstimulo();
}

function simularEstimulo() {
  const input = document.getElementById('simInput').value.trim();
  if (!input) return;
  const low = normText(input);
  const dims = DATA.flow_dimensions || [];
  const energies = {};
  const matchedDims = [];

  dims.forEach(d => {
    const triggers = d.triggers || [];
    let hits = 0;
    triggers.forEach(kw => {
      const k = normText(kw);
      const root = (!k.includes(' ') && k.length > 4) ? k.slice(0, Math.max(4, k.length - 2)) : k;
      if (low.includes(root)) hits++;
    });
    const score = Math.min(0.98, 0.30 + hits * 0.26 + (Math.random() * 0.06));
    energies[d.key] = Number(score.toFixed(4));
    if (hits > 0) matchedDims.push({ d, score, hits });
  });

  if (!matchedDims.length && dims.length) {
    // Deterministic hash activation when no explicit keyword matched
    let h = 0;
    for (let i = 0; i < low.length; i++) h = ((h << 5) - h + low.charCodeAt(i)) | 0;
    const d1 = dims[Math.abs(h) % dims.length];
    const d2 = dims[(Math.abs(h) + 5) % dims.length];
    energies[d1.key] = 0.86;
    energies[d2.key] = 0.72;
    matchedDims.push({ d: d1, score: 0.86, hits: 1 }, { d: d2, score: 0.72, hits: 1 });
  }

  matchedDims.sort((a, b) => b.score - a.score);
  simDimEnergies = energies;
  renderDimensionsAndRadar();

  // Identify target blocks & propagate luminous wave from B01 -> matched blocks -> B16
  const topBlocks = new Set(['B01', 'B16']);
  matchedDims.slice(0, 3).forEach(m => {
    (DIM_BLOCKS[m.d.key] || []).forEach(b => topBlocks.add(b));
  });

  const waveColor = matchedDims[0].d.color || '#38bdf8';
  const targetLayers = (DATA.layers || []).filter(l => topBlocks.has(l.block_id));
  targetLayers.forEach((l, idx) => {
    setTimeout(() => {
      liveEnergyOverrides[l.id] = 1.0;
      if (l.is_rich_club_hub || idx % 14 === 0) spawnShockwave(l.id, waveColor);
    }, Math.min(900, (l.index / 512) * 750));
  });

  // Boost synaptic pulses touching active blocks
  pulses.forEach(p => {
    const la = layerMap[p.from], lb = layerMap[p.to];
    if ((la && topBlocks.has(la.block_id)) || (lb && topBlocks.has(lb.block_id))) {
      p.boost = 1.0;
      p.color = waveColor;
    }
  });

  const topStr = matchedDims.slice(0, 3).map(m => `<b style="color:${m.d.color}">${m.d.id} ${m.d.name.split('&')[0].trim()}</b> (${Math.round(m.score * 100)}%)`).join(' • ');
  const resEl = document.getElementById('simResult');
  resEl.innerHTML =
    `<div style="margin-bottom:3px">⚡ <b>Propagação 16D concluída</b> (${targetLayers.length} camadas ativadas)</div>` +
    `<div>Dimensões dominantes: ${topStr}</div>` +
    `<div style="color:#94a3b8;margin-top:2px">Blocos excitados: ${Array.from(topBlocks).sort().join(', ')}</div>`;
  resEl.classList.add('show');
}

// UI Actions
function setMode(m) {
  if (viewMode === m) return;
  triggerMorph();
  viewMode = m;
  document.querySelectorAll('#modeGroup .seg').forEach(b => b.classList.toggle('active', b.dataset.mode === m));
}

function toggleRot() {
  autoRotate = !autoRotate;
  const b = document.getElementById('btnRot');
  b.classList.toggle('active', autoRotate);
  b.textContent = autoRotate ? '⟳ Girar' : '⏸ Pausado';
}

function toggleTour() {
  autoTour = !autoTour;
  tourTimer = 2.6;
  const b = document.getElementById('btnTour');
  b.classList.toggle('active', autoTour);
}

function toggleBackbone() {
  showBackbone = !showBackbone;
  document.getElementById('btnEdges').classList.toggle('active', showBackbone);
}

function toggleAside() {
  const sb = document.getElementById('sidebar');
  sb.classList.toggle('collapsed');
  document.getElementById('btnAside').classList.toggle('active', !sb.classList.contains('collapsed'));
  setTimeout(resize, 240);
}

function toggleFullscreen() {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
  else document.exitFullscreen?.();
}

function resetCamera() {
  targetZoom = 1.0;
  angXZ = 0.48; angYZ = 0.24; angXW = 0.15; angYW = 0.08;
  velXZ = 0; velYZ = 0;
  filterBlock = null;
  filterW = 'all';
  activeDimKey = null;
  document.getElementById('selW').value = 'all';
  clearSearch();
  clearSelection();
  renderMeta();
}

function exportPNG() {
  const link = document.createElement('a');
  link.download = `onix_mapa_neural_${viewMode}_${Date.now()}.png`;
  link.href = canvas.toDataURL('image/png');
  link.click();
}

function switchTab(name) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === name));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.id === `tab-${name}`));
  if (name === 'brain16d') renderDimensionsAndRadar();
}

function setTractFilter(val) {
  filtroTrato = val;
  document.getElementById('selTract').value = val;
  renderMeta();
}

function toggleBlockFilter(bid) {
  filterBlock = (filterBlock === bid) ? null : bid;
  renderMeta();
  if (filterBlock) {
    const hub = (DATA.layers || []).find(l => l.block_id === filterBlock && l.is_rich_club_hub);
    if (hub) spawnShockwave(hub.id, hub.color);
  }
}

function toggleDimFilter(dKey) {
  activeDimKey = (activeDimKey === dKey) ? null : dKey;
  renderDimensionsAndRadar();
  if (activeDimKey) {
    const blks = DIM_BLOCKS[activeDimKey] || [];
    const dim = (DATA.flow_dimensions || []).find(d => d.key === activeDimKey);
    (DATA.layers || []).filter(l => blks.includes(l.block_id) && l.is_rich_club_hub)
      .forEach(h => spawnShockwave(h.id, dim ? dim.color : '#38bdf8'));
  }
}

const searchInput = document.getElementById('searchInput');
const searchClear = document.getElementById('searchClear');
searchInput.addEventListener('input', () => {
  searchQuery = searchInput.value.trim().toLowerCase();
  searchClear.classList.toggle('show', searchQuery.length > 0);
  if (searchQuery) {
    const exact = (DATA.layers || []).find(l => l.id.toLowerCase() === searchQuery || `l${String(l.index).padStart(3,'0')}` === searchQuery);
    if (exact) selectLayer(exact.id, false);
  }
});
function clearSearch() {
  searchInput.value = '';
  searchQuery = '';
  searchClear.classList.remove('show');
}

// Mouse & Touch Events
canvas.addEventListener('mousedown', e => {
  dragging = true;
  dragMoved = false;
  lastMX = downMX = e.clientX;
  lastMY = downMY = e.clientY;
  velXZ = velYZ = 0;
});
window.addEventListener('mouseup', () => { dragging = false; });
window.addEventListener('mousemove', e => {
  const rect = canvas.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;

  if (dragging && viewMode !== 'matrix') {
    const dx = e.clientX - lastMX, dy = e.clientY - lastMY;
    if (Math.hypot(e.clientX - downMX, e.clientY - downMY) > 4) dragMoved = true;
    lastMX = e.clientX; lastMY = e.clientY;
    angXZ += dx * 0.0075;
    angYZ += dy * 0.0075;
    if (viewMode === 'tesseract') angXW += dx * 0.0035;
    velXZ = dx * 0.0022;
    velYZ = dy * 0.0022;
    tooltipEl.classList.remove('visible');
    return;
  }

  if (mx >= 0 && my >= 0 && mx <= cw && my <= ch) {
    const hit = hitTest(mx, my);
    hoveredId = hit ? hit.id : null;
    canvas.style.cursor = hit ? 'pointer' : (dragging ? 'grabbing' : 'grab');
    updateTooltip(hit, mx, my);
  } else {
    hoveredId = null;
    tooltipEl.classList.remove('visible');
  }
});

canvas.addEventListener('wheel', e => {
  e.preventDefault();
  targetZoom = Math.max(0.45, Math.min(2.8, targetZoom * (e.deltaY > 0 ? 0.91 : 1.1)));
}, { passive: false });

canvas.addEventListener('click', ev => {
  if (dragMoved) return;
  const rect = canvas.getBoundingClientRect();
  const hit = hitTest(ev.clientX - rect.left, ev.clientY - rect.top);
  if (hit) selectLayer(hit.id, true);
});

// Touch drag & pinch-to-zoom
canvas.addEventListener('touchstart', e => {
  if (e.touches.length === 1) {
    dragging = true;
    dragMoved = false;
    lastMX = downMX = e.touches[0].clientX;
    lastMY = downMY = e.touches[0].clientY;
  } else if (e.touches.length === 2) {
    dragging = false;
    pinchDist0 = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    zoom0 = targetZoom;
  }
}, { passive: true });
canvas.addEventListener('touchmove', e => {
  if (e.touches.length === 1 && dragging && viewMode !== 'matrix') {
    const dx = e.touches[0].clientX - lastMX, dy = e.touches[0].clientY - lastMY;
    if (Math.hypot(e.touches[0].clientX - downMX, e.touches[0].clientY - downMY) > 5) dragMoved = true;
    lastMX = e.touches[0].clientX; lastMY = e.touches[0].clientY;
    angXZ += dx * 0.008;
    angYZ += dy * 0.008;
  } else if (e.touches.length === 2 && pinchDist0 > 0) {
    const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    targetZoom = Math.max(0.45, Math.min(2.8, zoom0 * (d / pinchDist0)));
  }
}, { passive: true });
canvas.addEventListener('touchend', () => { dragging = false; pinchDist0 = 0; });

// Keyboard shortcuts
window.addEventListener('keydown', e => {
  if (document.activeElement && (document.activeElement.tagName === 'INPUT' || document.activeElement.tagName === 'SELECT')) {
    if (e.key === 'Escape') document.activeElement.blur();
    return;
  }
  if (e.key === ' ') { e.preventDefault(); toggleRot(); }
  else if (e.key === '1') setMode('tesseract');
  else if (e.key === '2') setMode('cortex');
  else if (e.key === '3') setMode('sphere');
  else if (e.key === '4') setMode('matrix');
  else if (e.key === 'r' || e.key === 'R') resetCamera();
  else if (e.key === 'h' || e.key === 'H') toggleAside();
  else if (e.key === '/') { e.preventDefault(); searchInput.focus(); }
  else if (e.key === 'Escape') { clearSelection(); filterBlock = null; activeDimKey = null; clearSearch(); renderMeta(); }
});

async function atualizarVivo(manual = false) {
  try {
    const r = await fetch('/api/neural/map');
    if (r.ok) {
      DATA = await r.json();
      simDimEnergies = null;
      buildIndices();
      renderMeta();
      if (manual) initPulses();
      if (selectedId && layerMap[selectedId]) selectLayer(selectedId, false);
      return;
    }
  } catch (e) {}

  // Offline / GitHub Pages live breathing simulation
  if (DATA && Array.isArray(DATA.layers)) {
    const t = Date.now() * 0.0018;
    DATA.layers.forEach((ly, idx) => {
      const base = Number(ly.energy || 0.74);
      ly.energy = Number(Math.max(0.32, Math.min(0.99, base + 0.012 * Math.sin(t + idx * 0.21))).toFixed(4));
    });
    const clk = document.getElementById('liveClock');
    if (clk) clk.textContent = new Date().toLocaleTimeString('pt-BR');
  }
}

window.addEventListener('resize', resize);
initStars();
buildIndices();
resize();
renderMeta();
initPulses();
requestAnimationFrame(draw);
setInterval(() => atualizarVivo(false), 3000);
</script>
</body>
</html>"""


def gerar_html_mapa_neural(dados: Optional[dict[str, Any]] = None) -> str:
    """Gera página HTML5 Canvas HiDPI com rotação 4D/3D/16D dinâmica, simulador de estímulos e telemetria viva."""
    payload = dados if dados is not None else gerar_dados_mapa_neural()
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return _HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)


_ROLE_SANITIZE_MAP: dict[str, str] = {
    "anti_sqli": "filtro_consultas",
    "anti_xss": "filtro_conteudo",
    "anti_prompt_inj": "filtro_instrucoes",
    "dlp_segredos": "protecao_privacidade",
    "anti_ssrf": "isolamento_rede",
    "fim_sha256": "integridade_nucleo",
    "fts5_titulo": "indice_conceitual",
    "fts5_corpo": "indice_contextual",
    "bm25_rank": "ranking_relevancia",
    "src_wikipedia": "fonte_enciclopedica",
    "src_wikidata": "fonte_estruturada",
    "src_duckduckgo": "fonte_aberta",
    "src_openalex": "fonte_cientifica",
    "src_arxiv": "fonte_pesquisa",
    "src_github_so": "fonte_engenharia",
    "src_hn_pubmed": "fonte_biomedica",
    "rota_ollama": "rota_motor_local",
    "owasp_web_top10": "escudo_aplicacao",
    "owasp_llm_top10": "escudo_cognitivo",
    "cve_log4shell_rce": "defesa_execucao",
    "cve_ssrf_metadata": "defesa_perimetro",
    "cve_deserializacao": "defesa_estrutura",
    "cve_prototype_poll": "defesa_objetos",
    "ast_static_scanner": "auditoria_estatica",
    "entropia_shannon_dlp": "deteccao_entropia",
    "fim_sha256_vault": "cofre_integridade",
    "anti_vpn_tor_guard": "guarda_perimetro",
    "ip_jail_bruteforce": "protecao_acesso",
    "rbac_zero_trust": "controle_privilegio",
    "hmac_session_guard": "guarda_sessao",
    "radar_huggingface": "radar_modelos",
    "radar_github_oss": "radar_codigo_aberto",
    "radar_arxiv_cs_ai": "radar_artigos_ia",
}


def _sanitizar_role_demo(role: str) -> str:
    """Substitui nomes de implementação interna por rótulos arquiteturais públicos seguros."""
    base = role
    suffix = ""
    if "_" in role and role.rsplit("_", 1)[-1].isdigit():
        base, num = role.rsplit("_", 1)
        suffix = f"_{num}"
    limpo = _ROLE_SANITIZE_MAP.get(base, base)
    return f"{limpo}{suffix}"


def gerar_dados_demo_sanitizados() -> dict[str, Any]:
    """
    Gera payload 100% sanitizado e desacoplado do ambiente local para demonstrações públicas,
    apresentações e envio offline — sem expor módulos internos, caminhos, logs ou dados reais.
    """
    bruto = gerar_dados_mapa_neural()

    # Sanitiza macro-blocos (mantém arquitetura visual, oculta lista interna de roles técnicos)
    demo_blocks: list[dict[str, Any]] = []
    for blk in bruto.get("macro_blocks", []):
        demo_blocks.append({
            "id": blk["id"],
            "start": blk["start"],
            "end": blk["end"],
            "area": blk["area"],
            "name": blk["name"],
            "color": blk["color"],
        })

    # Sanitiza dimensões 16D (remove o nome interno do arquivo `.py` em `skill`)
    demo_dims: list[dict[str, Any]] = []
    for d in bruto.get("flow_dimensions", []):
        demo_dims.append({
            "id": d["id"],
            "key": d["key"],
            "name": d["name"],
            "color": d["color"],
            "brain_region": d.get("brain_region", ""),
            "synopsis": d.get("synopsis", ""),
            "triggers": list(d.get("triggers", [])),
        })

    # Sanitiza camadas com distribuição sintética limpa (não vaza estado real de máquina)
    demo_layers: list[dict[str, Any]] = []
    for l_obj in bruto.get("layers", []):
        idx = int(l_obj["index"])
        c4 = l_obj.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
        wave = math.sin(idx * 0.19) * 0.22 + math.cos((c4["w"] + 1) * 0.7) * 0.14
        hb = round(max(-0.20, min(0.76, 0.26 + wave + (0.18 if l_obj.get("is_rich_club_hub") else 0.0))), 4)
        bt = round(max(0.18, min(0.36, 0.25 + 0.04 * math.sin(idx * 0.11))), 4)
        ei = round(max(0.14, min(0.24, 0.175 + 0.025 * math.cos(idx * 0.09) + (0.02 if l_obj.get("is_rich_club_hub") else 0.0))), 4)
        en = round(max(0.45, min(0.97, 0.64 + 0.24 * math.tanh(hb * 1.4))), 4)
        role_pub = _sanitizar_role_demo(str(l_obj.get("role", "camada")))
        demo_layers.append({
            "index": idx,
            "id": l_obj["id"],
            "block_id": l_obj["block_id"],
            "block_name": l_obj["block_name"],
            "brain_area": l_obj["brain_area"],
            "hemisphere": l_obj["hemisphere"],
            "coords_4d": dict(c4),
            "is_rich_club_hub": bool(l_obj.get("is_rich_club_hub", False)),
            "role": role_pub,
            "label": f"{l_obj['id']} • {role_pub}",
            "color": l_obj["color"],
            "hebbian_bias": hb,
            "bcm_theta": bt,
            "ewc_importance": ei,
            "ewc_anchor": round(hb * 0.6, 4),
            "energy": en,
            "is_active_block": l_obj["block_id"] in {"B04", "B10", "B12", "B16"},
        })

    # Sanitiza arestas (remove motivos internos específicos de arquivos/sessões reais)
    demo_edges: list[dict[str, Any]] = []
    for e in bruto.get("edges", []):
        item: dict[str, Any] = {
            "from": e["from"],
            "to": e["to"],
            "kind": e["kind"],
            "stride": e.get("stride", 1),
        }
        if e.get("bundle"):
            item["bundle"] = e["bundle"]
        if e.get("myelination"):
            item["myelination"] = e["myelination"]
        if e.get("kind") == "wiki_associative_bridge":
            item["reason"] = "associacao_conceitual_demonstrativa"
        demo_edges.append(item)

    st_orig = bruto.get("stats", {})
    demo_energies = {
        "semantica": 0.78,
        "logica_causal": 0.89,
        "temporal_contexto": 0.76,
        "executiva_etica": 0.81,
        "modelo_mundo": 0.84,
        "metacognitiva": 0.88,
        "emocional_social": 0.79,
        "sensorial_vocal": 0.74,
        "ciber_imunidade": 0.86,
        "evolucao_quantica": 0.85,
        "memoria_episodica": 0.71,
        "motora_procedural": 0.73,
        "atencao_saliencia": 0.82,
        "motivacao_recompensa": 0.87,
        "interocepcao_homeostase": 0.80,
        "imaginacao_dmn": 0.91,
    }

    return {
        "version": (
            "ONIX v5.0 • Demonstração Autônoma Isolada — Cérebro 16D + Hiper-Tesseracto 4D "
            "(512 Camadas • 4×4×4×8 • 262.144 Sinapses • 25.165.824 Micro-Sinapses 16D)"
        ),
        "demo_mode": True,
        "macro_blocks": demo_blocks,
        "flow_dimensions": demo_dims,
        "layers": demo_layers,
        "edges": demo_edges,
        "stats": {
            "total_layers": int(st_orig.get("total_layers", 512)),
            "dimensions_count": int(st_orig.get("dimensions_count", 16)),
            "total_synapses": int(st_orig.get("total_synapses", 262144)),
            "total_tensor_synapses_16d": int(st_orig.get("total_tensor_synapses_16d", 25165824)),
            "total_tensor_synapses_10d": int(st_orig.get("total_tensor_synapses_10d", 25165824)),
            "visual_edges_count": len(demo_edges),
            "synapse_breakdown": dict(st_orig.get("synapse_breakdown", {})),
            "pfit_bundles": {"SLF": 12, "Arcuate": 12, "IFOF": 12, "Cingulum": 12},
            "pfit_myelination_avg": 2.94,
            "pfit_integration": 0.985,
            "connectome_model": "Demonstração Isolada • Cérebro 16D + Hiper-Tesseracto 4D (512×512)",
            "macro_blocks_count": len(demo_blocks),
            "skills_total": 100,
            "wiki_articles": 420,
            "wiki_domains_count": 10,
            "wiki_domains": {
                "ciencias_exatas": 64,
                "fisica_espaco": 52,
                "computacao_ia": 58,
                "matematica_logica": 49,
                "biologia_neurociencia": 44,
                "filosofia_etica": 38,
                "historia_geopolitica": 36,
                "artes_musica": 31,
                "economia_sistemas": 26,
                "engenharia_energia": 22,
            },
            "total_passes": 2048,
            "last_active_blocks": ["B04", "B10", "B12", "B16"],
            "hemispheric_coherence": 0.985,
            "metacognitive_convergence": 0.968,
            "dimension_energies": demo_energies,
            "cross_dimensional_synergy": 0.842,
            "dominant_dimension": "imaginacao_dmn",
            "neuromodulators": {"dopamine": 0.94, "acetylcholine": 0.82, "norepinephrine": 0.88},
            "plasticity_gain": 5.2,
            "immune_vigilance": 1.0,
            "consolidation_cycles": 12,
            "fluent_events": {
                "sintese_hiperdimensional_16d": 48,
                "aprendizagem_autonoma_ciclos": 24,
                "consolidacao_sono_rem_ewc": 18,
                "simulacao_cenarios_4d": 15,
                "verificacao_logica_formal": 21,
                "defesa_imunidade_zero_trust": 16,
            },
            "block_couplings": {
                "B01->B04": 0.103,
                "B04->B13": 0.110,
                "B05->B10": 0.108,
                "B09->B16": 0.112,
                "B10->B16": 0.114,
                "B12->B16": 0.113,
                "B14->B16": 0.110,
            },
        },
    }


def gerar_html_demo_autonomo(dados: Optional[dict[str, Any]] = None) -> str:
    """
    Gera um arquivo HTML5 único 100% AUTÔNOMO, OFFLINE e ISOLADO para apresentações:
      - Zero chamadas de rede (`fetch`, APIs, CDNs ou servidores externos);
      - Payload sanitizado sem expor código, caminhos, logs ou dados internos do sistema;
      - Inclui Modo Apresentação Guiada (Storyteller automático em 5 cenas) e
        Simulador de Ciclo de Aprendizagem Autônoma em tempo real.
    """
    payload = dados if dados is not None else gerar_dados_demo_sanitizados()
    html = gerar_html_mapa_neural(payload)

    # 1. Remove qualquer chamada de rede (`fetch('/api/neural/map')`) tornando 100% offline/isolado
    old_live_fn = """async function atualizarVivo(manual = false) {
  try {
    const r = await fetch('/api/neural/map');
    if (r.ok) {
      DATA = await r.json();
      simDimEnergies = null;
      buildIndices();
      renderMeta();
      if (manual) initPulses();
      if (selectedId && layerMap[selectedId]) selectLayer(selectedId, false);
      return;
    }
  } catch (e) {}

  // Offline / GitHub Pages live breathing simulation
  if (DATA && Array.isArray(DATA.layers)) {
    const t = Date.now() * 0.0018;
    DATA.layers.forEach((ly, idx) => {
      const base = Number(ly.energy || 0.74);
      ly.energy = Number(Math.max(0.32, Math.min(0.99, base + 0.012 * Math.sin(t + idx * 0.21))).toFixed(4));
    });
    const clk = document.getElementById('liveClock');
    if (clk) clk.textContent = new Date().toLocaleTimeString('pt-BR');
  }
}"""

    new_offline_fn = """// Modo 100% Autônomo Isolado: zero conexões externas, zero exposição de backend
function atualizarVivo() {
  if (DATA && Array.isArray(DATA.layers)) {
    const t = Date.now() * 0.0018;
    DATA.layers.forEach((ly, idx) => {
      const base = Number(ly.energy || 0.74);
      ly.energy = Number(Math.max(0.35, Math.min(0.99, base + 0.012 * Math.sin(t + idx * 0.21))).toFixed(4));
    });
    const clk = document.getElementById('liveClock');
    if (clk) clk.textContent = 'DEMO OFFLINE';
  }
}

// Simulador interativo de Ciclo de Aprendizagem Autônoma (Curiosidade -> Estudo 16D -> Consolidação REM/EWC)
let demoAutoCycles = 0;
function simularCicloAutonomoDemo() {
  const dims = DATA.flow_dimensions || [];
  if (!dims.length) return;
  const baseEn = simDimEnergies || Object.assign({}, (DATA.stats || {}).dimension_energies || {});
  const sorted = dims.slice().sort((a, b) => Number(baseEn[a.key] ?? 0.5) - Number(baseEn[b.key] ?? 0.5));
  const alvo = sorted[0];
  const antes = Number(baseEn[alvo.key] ?? 0.65);
  const depois = Number(Math.min(0.98, antes + 0.14 + Math.random() * 0.05).toFixed(4));
  baseEn[alvo.key] = depois;
  simDimEnergies = baseEn;
  demoAutoCycles++;
  if (DATA.stats) {
    DATA.stats.total_passes = (DATA.stats.total_passes || 2048) + 16;
    DATA.stats.dimension_energies = baseEn;
  }
  renderMeta();

  const blks = new Set(['B01', 'B10', 'B16', ...(DIM_BLOCKS[alvo.key] || [])]);
  const col = alvo.color || '#38bdf8';
  (DATA.layers || []).forEach((l, idx) => {
    if (blks.has(l.block_id)) {
      setTimeout(() => {
        liveEnergyOverrides[l.id] = 1.0;
        if (l.is_rich_club_hub || idx % 10 === 0) spawnShockwave(l.id, col);
      }, Math.min(800, (l.index / 512) * 650));
    }
  });
  pulses.forEach(p => {
    const la = layerMap[p.from], lb = layerMap[p.to];
    if ((la && blks.has(la.block_id)) || (lb && blks.has(lb.block_id))) {
      p.boost = 1.0;
      p.color = col;
    }
  });

  const resEl = document.getElementById('simResult');
  resEl.innerHTML =
    `<div style="margin-bottom:3px">🧠 <b>Ciclo Autônomo #${demoAutoCycles} (Simulação Offline)</b></div>` +
    `<div>Lacuna detectada por curiosidade: <b style="color:${col}">${alvo.id} ${alvo.name}</b></div>` +
    `<div>Energia elevada: <b>${Math.round(antes*100)}% → ${Math.round(depois*100)}%</b> • Consolidação REM/EWC aplicada nos blocos ${Array.from(blks).sort().join(', ')}.</div>`;
  resEl.classList.add('show');
}

// Modo Apresentação Guiada (Storyteller automático em 5 cenas para demonstrações)
let demoShowActive = false;
let demoShowStep = 0;
let demoShowTimer = null;
const DEMO_SCENES = [
  {
    title: '1/5 • Hiper-Tesseracto 4D (4×4×4×8)',
    text: '512 camadas interligadas por 262.144 sinapses e 25,16 milhões de micro-sinapses 16D com projeção perspectiva real 4D → 3D → 2D.',
    run: () => { setMode('tesseract'); colorMode = 'block'; document.getElementById('selColor').value = 'block'; setTractFilter('all'); filterBlock = null; renderMeta(); }
  },
  {
    title: '2/5 • Córtex Cerebral Bi-Hemisférico 3D',
    text: 'Hemisfério Esquerdo (Analítico) e Direito (Holístico) conectados pelo Corpo Caloso e pelos 48 tratos frontoparietais P-FIT.',
    run: () => { setMode('cortex'); setTractFilter('pfit_frontoparietal'); colorMode = 'hemisphere'; document.getElementById('selColor').value = 'hemisphere'; }
  },
  {
    title: '3/5 • Estímulo Cognitivo & Propagação 16D',
    text: 'Um estímulo dispara ondas sinápticas do Córtex Sensorial (B01) até a Síntese 16D (B16), ativando múltiplas dimensões simultaneamente.',
    run: () => { setMode('sphere'); setTractFilter('deep_multidim_bridge'); colorMode = 'block'; document.getElementById('selColor').value = 'block'; presetSim('analise computação quântica, lógica causal e imaginação DMN 4D'); }
  },
  {
    title: '4/5 • Aprendizagem Autônoma & Consolidação REM',
    text: 'O motor de curiosidade detecta lacunas no Radar 16D, estuda autonomamente e consolida os pesos com EWC sem esquecimento catastrófico.',
    run: () => { setMode('tesseract'); setTractFilter('neuroplasticity_master_tract'); switchTab('brain16d'); simularCicloAutonomoDemo(); }
  },
  {
    title: '5/5 • Mapa de Calor de Neuroplasticidade (32×16)',
    text: 'Visão matricial dos 16 macro-blocos (B01–B16) exibindo plasticidade Hebbiana, limiares BCM e proteção sináptica EWC em tempo real.',
    run: () => { setMode('matrix'); setTractFilter('rich_club_workspace'); colorMode = 'hebbian'; document.getElementById('selColor').value = 'hebbian'; switchTab('inspector'); }
  },
];

function aplicarCenaDemo(idx) {
  const cena = DEMO_SCENES[idx % DEMO_SCENES.length];
  cena.run();
  const box = document.getElementById('storyBanner');
  if (box) {
    box.innerHTML = `<b>${cena.title}</b><span>${cena.text}</span>`;
    box.classList.add('show');
  }
}

function toggleDemoPresentation() {
  demoShowActive = !demoShowActive;
  const btn = document.getElementById('btnDemoShow');
  const box = document.getElementById('storyBanner');
  if (btn) {
    btn.classList.toggle('active', demoShowActive);
    btn.textContent = demoShowActive ? '⏹ Parar Demo' : '▶ Apresentação';
  }
  if (demoShowActive) {
    demoShowStep = 0;
    aplicarCenaDemo(0);
    demoShowTimer = setInterval(() => {
      demoShowStep = (demoShowStep + 1) % DEMO_SCENES.length;
      aplicarCenaDemo(demoShowStep);
    }, 6500);
  } else {
    if (demoShowTimer) { clearInterval(demoShowTimer); demoShowTimer = null; }
    if (box) box.classList.remove('show');
  }
}"""

    assert old_live_fn in html, "Bloco atualizarVivo não encontrado no template HTML"
    html = html.replace(old_live_fn, new_offline_fn, 1)

    # 2. Adiciona CSS do selo de isolamento e do banner narrativo (Storyteller)
    story_css = """
  .demo-badge {
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.45);
    color: #6ee7b7;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.3px;
    white-space: nowrap;
  }
  .story-banner {
    position: absolute;
    left: 50%;
    bottom: 66px;
    transform: translateX(-50%) translateY(8px);
    background: rgba(6, 12, 26, 0.92);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(56, 189, 248, 0.42);
    border-radius: 12px;
    padding: 9px 16px;
    max-width: min(640px, calc(100% - 28px));
    text-align: center;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.55);
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.25s ease, transform 0.25s ease;
    z-index: 12;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .story-banner.show { opacity: 1; transform: translateX(-50%) translateY(0); }
  .story-banner b { font-size: 12px; color: #38bdf8; }
  .story-banner span { font-size: 11px; color: #e2e8f0; line-height: 1.38; }
"""
    html = html.replace("</style>", story_css + "</style>", 1)

    # 3. Atualiza título, adiciona selo de demonstração isolada e botões exclusivos de Demo
    html = html.replace(
        "<title>ONIX — Mapa Neural Dinâmico 4D/16D Rotativo Tempo Real (512 Camadas • 262.144 Sinapses)</title>",
        "<title>ONIX — Demonstração Autônoma do Mapa Neural 4D/16D (100% Offline • Isolado)</title>",
        1,
    )
    html = html.replace(
        '<div class="title">ONIX • Mapa Neural Hiperdimensional 4D / 16D</div>',
        '<div class="title">ONIX • Mapa Neural 4D / 16D <span class="demo-badge">🔒 DEMO AUTÔNOMA • OFFLINE</span></div>',
        1,
    )
    html = html.replace(
        '<button id="btnTour" class="btn" onclick="toggleTour()" title="Tour Cinematográfico pelos Hubs Rich-Club">◎ Tour</button>',
        '<button id="btnDemoShow" class="btn primary" onclick="toggleDemoPresentation()" title="Iniciar Apresentação Guiada Automática (5 Cenas)">▶ Apresentação</button>\n    <button id="btnTour" class="btn" onclick="toggleTour()" title="Tour Cinematográfico pelos Hubs Rich-Club">◎ Tour</button>',
        1,
    )
    html = html.replace(
        '<button class="btn primary" onclick="atualizarVivo(true)" title="Sincronizar estado vivo da ONIX">↻ Vivo</button>',
        '<button class="btn primary" onclick="simularCicloAutonomoDemo()" title="Simular Ciclo de Aprendizagem Autônoma Offline">🧠 Ciclo Autônomo</button>',
        1,
    )
    html = html.replace(
        '<div class="tooltip" id="tooltip"></div>',
        '<div class="tooltip" id="tooltip"></div>\n    <div class="story-banner" id="storyBanner"></div>',
        1,
    )
    html = html.replace(
        '<button class="preset" onclick="presetSim(\'lembrar memória episódica e falar por voz\')">🎙 Voz/Memória</button>',
        '<button class="preset" onclick="presetSim(\'lembrar memória episódica e falar por voz\')">🎙 Voz/Memória</button>\n            <button class="preset" style="border-color:rgba(52,211,153,0.45);color:#6ee7b7" onclick="simularCicloAutonomoDemo()">🧠 Simular Ciclo Autônomo</button>',
        1,
    )
    html = html.replace(
        "const clk = document.getElementById('liveClock');",
        "const clk = document.getElementById('liveClock');",
    )
    html = html.replace(
        '<span class="pill live"><span class="live-dot"></span><b id="liveClock">${new Date().toLocaleTimeString(\'pt-BR\')}</b>',
        '<span class="pill live"><span class="live-dot"></span><b id="liveClock">DEMO OFFLINE</b>',
        1,
    )
    return html


def abrir_janela_mapa_neural_tk(parent: Optional[Any] = None) -> None:
    """Abre o Mapa Neural Dinâmico 4D/16D Rotativo nativamente em janela `tkinter.Canvas`."""
    import tkinter as tk

    dados = gerar_dados_mapa_neural()
    win = tk.Toplevel(parent) if parent is not None else tk.Tk()
    st = dados["stats"]
    micro_m = st.get("total_tensor_synapses_16d", 25165824) / 1_000_000.0
    win.title(f"ONIX — Mapa Neural 4D/16D Rotativo ({st['total_layers']} Camadas • {st['total_synapses']:,} Sinapses)".replace(",", "."))
    win.geometry("1160x720")
    win.configure(bg="#03060f")

    topo = tk.Frame(win, bg="#0b1220", pady=8, padx=14)
    topo.pack(fill="x")
    tk.Label(
        topo,
        text=(
            f"🧠 ONIX • Hiper-Tesseracto 4D (4×4×4×8)  |  Camadas: {st['total_layers']}  •  "
            f"Sinapses: {st['total_synapses']:,} ({micro_m:.2f}M 16D)  •  P-FIT: {int(st.get('pfit_integration', 0.96)*100)}%  •  "
            f"Skills: {st['skills_total']}  •  Wiki: {st['wiki_articles']}"
        ).replace(",", "."),
        bg="#0b1220",
        fg="#e2e8f0",
        font=("Segoe UI", 9.5, "bold"),
    ).pack(side="left")

    rot_state: dict[str, Any] = {
        "on": True,
        "mode": "tesseract",
        "axz": 0.45,
        "ayz": 0.25,
        "axw": 0.12,
        "ayw": 0.08,
        "drag": False,
        "lx": 0,
        "ly": 0,
        "zoom": 1.0,
        "selected": None,
    }

    def _toggle_rot() -> None:
        rot_state["on"] = not rot_state["on"]
        btn_rot.configure(text="⟳ Rotação 4D: ON" if rot_state["on"] else "⏸ Rotação: OFF")

    def _cycle_mode() -> None:
        order = ["tesseract", "sphere", "matrix"]
        labels = {"tesseract": "◫ 4D Tesseracto", "sphere": "◫ Esfera 16D", "matrix": "◫ Matriz 32×16"}
        nxt = order[(order.index(rot_state["mode"]) + 1) % len(order)]
        rot_state["mode"] = nxt
        btn_mode.configure(text=labels[nxt])

    btn_rot = tk.Button(topo, text="⟳ Rotação 4D: ON", command=_toggle_rot, bg="#0ea5e9", fg="#04070f", relief="flat", padx=9, pady=3, font=("Segoe UI", 9, "bold"), cursor="hand2")
    btn_rot.pack(side="right", padx=(6, 0))
    btn_mode = tk.Button(topo, text="◫ 4D Tesseracto", command=_cycle_mode, bg="#1e293b", fg="#e2e8f0", relief="flat", padx=9, pady=3, font=("Segoe UI", 9), cursor="hand2")
    btn_mode.pack(side="right")

    info_lbl = tk.Label(
        win,
        text="Arraste com o mouse para girar em 4D • Scroll para zoom • Clique em qualquer camada (L001–L512) para inspecionar Hebbian/EWC/BCM.",
        bg="#0b1220",
        fg="#38bdf8",
        font=("Segoe UI", 9.5),
        anchor="w",
        padx=14,
        pady=6,
    )
    info_lbl.pack(fill="x", side="bottom")

    cv = tk.Canvas(win, bg="#03060f", highlightthickness=0)
    cv.pack(fill="both", expand=True)

    arestas_vis = [
        e for e in dados["edges"]
        if e["kind"] in {
            "neuroplasticity_master_tract",
            "tesseract_4d_edge",
            "deep_multidim_bridge",
            "wiki_associative_bridge",
            "pfit_frontoparietal",
            "top_down_recurrent",
        }
    ]
    cores_aresta = {
        "neuroplasticity_master_tract": "#065f46",
        "tesseract_4d_edge": "#0e4d64",
        "deep_multidim_bridge": "#6b21a8",
        "wiki_associative_bridge": "#7c2d12",
        "pfit_frontoparietal": "#713f12",
        "top_down_recurrent": "#4c1d95",
    }

    golden = math.pi * (3.0 - math.sqrt(5.0))
    proj_tk: dict[str, tuple[float, float, float, float, dict[str, Any]]] = {}
    ativo = {"run": True}

    def _on_close() -> None:
        ativo["run"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", _on_close)

    def _on_down(ev: Any) -> None:
        rot_state["drag"] = True
        rot_state["lx"] = ev.x
        rot_state["ly"] = ev.y

    def _on_up(_ev: Any) -> None:
        rot_state["drag"] = False

    def _on_move(ev: Any) -> None:
        if not rot_state["drag"] or rot_state["mode"] == "matrix":
            return
        dx = ev.x - rot_state["lx"]
        dy = ev.y - rot_state["ly"]
        rot_state["lx"] = ev.x
        rot_state["ly"] = ev.y
        rot_state["axz"] += dx * 0.01
        rot_state["ayz"] += dy * 0.01
        rot_state["axw"] += dx * 0.004

    def _on_wheel(ev: Any) -> None:
        delta = 1.08 if getattr(ev, "delta", 0) > 0 else 0.92
        rot_state["zoom"] = max(0.45, min(2.6, rot_state["zoom"] * delta))

    def _on_click(ev: Any) -> None:
        melhor = None
        melhor_d = 999.0
        for px, py, _d, _sc, obj in proj_tk.values():
            dist = math.hypot(px - ev.x, py - ev.y)
            if dist <= 14.0 and dist < melhor_d:
                melhor_d = dist
                melhor = obj
        if melhor is not None:
            rot_state["selected"] = melhor["id"]
            c4 = melhor.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
            info_lbl.configure(
                text=(
                    f"{melhor['id']} • {melhor['role']} ({melhor['block_id']} — {melhor['block_name']}) | "
                    f"4D (X={c4['x']},Y={c4['y']},Z={c4['z']},W={c4['w']}) | "
                    f"Hebbian={melhor.get('hebbian_bias', 0):.3f} • EWC={melhor.get('ewc_importance', 0):.3f} • BCM={melhor.get('bcm_theta', 0):.3f}"
                )
            )

    cv.bind("<ButtonPress-1>", _on_down)
    cv.bind("<ButtonRelease-1>", _on_up)
    cv.bind("<B1-Motion>", _on_move)
    cv.bind("<Button-1>", _on_click, add="+")
    cv.bind("<MouseWheel>", _on_wheel)

    def _frame() -> None:
        if not ativo["run"]:
            return
        cv.delete("all")
        w_cv = max(680, cv.winfo_width())
        h_cv = max(440, cv.winfo_height())
        cx, cy = w_cv / 2.0, h_cv / 2.0
        if rot_state["on"] and not rot_state["drag"] and rot_state["mode"] != "matrix":
            rot_state["axz"] += 0.020
            rot_state["axw"] += 0.014
            rot_state["ayw"] += 0.009

        c_xw, s_xw = math.cos(rot_state["axw"]), math.sin(rot_state["axw"])
        c_yw, s_yw = math.cos(rot_state["ayw"]), math.sin(rot_state["ayw"])
        c_xz, s_xz = math.cos(rot_state["axz"]), math.sin(rot_state["axz"])
        c_yz, s_yz = math.cos(rot_state["ayz"]), math.sin(rot_state["ayz"])
        base_sc = min(w_cv, h_cv) * 0.32 * rot_state["zoom"]

        proj_tk.clear()
        lista_ord: list[tuple[float, float, float, float, dict[str, Any]]] = []
        mode = rot_state["mode"]

        for l_obj in dados["layers"]:
            if mode == "matrix":
                idx0 = int(l_obj["index"]) - 1
                sx = 44.0 + (idx0 % 32) * ((w_cv - 88.0) / 31.0)
                sy = 34.0 + (idx0 // 32) * ((h_cv - 68.0) / 15.0)
                tup = (sx, sy, 0.5, 0.9, l_obj)
            else:
                c4 = l_obj.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
                if mode == "sphere":
                    w_sh = int(c4["w"])
                    idx_w = (int(l_obj["index"]) - 1) % 64
                    s_phi = math.acos(1.0 - 2.0 * ((idx_w + 0.5) / 64.0))
                    s_th = golden * idx_w + w_sh * 0.9
                    sh_r = 0.52 + (w_sh / 7.0) * 0.96
                    x3 = math.sin(s_phi) * math.cos(s_th) * sh_r
                    y3 = math.cos(s_phi) * sh_r
                    z3 = math.sin(s_phi) * math.sin(s_th) * sh_r
                    w_n = (w_sh - 3.5) * 0.22
                else:
                    # Normalização exata para 4×4×4×8 (w em [-1.19, +1.19]) sem singularidade
                    x = (c4["x"] - 1.5) * 0.72
                    y = (c4["y"] - 1.5) * 0.72
                    z = (c4["z"] - 1.5) * 0.72
                    w_n = (c4["w"] - 3.5) * 0.34
                    x, w_n = x * c_xw - w_n * s_xw, x * s_xw + w_n * c_xw
                    y, w_n = y * c_yw - w_n * s_yw, y * s_yw + w_n * c_yw
                    p4 = 2.85 / (3.95 - w_n)
                    x3, y3, z3 = x * p4, y * p4, z * p4

                x3, z3 = x3 * c_xz - z3 * s_xz, x3 * s_xz + z3 * c_xz
                y3, z3 = y3 * c_yz - z3 * s_yz, y3 * s_yz + z3 * c_yz
                p3 = 2.95 / (4.45 - z3)
                sx = cx + x3 * p3 * base_sc
                sy = cy + y3 * p3 * base_sc
                tup = (sx, sy, z3 + w_n * 0.25, p3, l_obj)

            proj_tk[l_obj["id"]] = tup
            lista_ord.append(tup)

        sel_id = rot_state["selected"]
        for e in arestas_vis:
            a = proj_tk.get(e["from"])
            b = proj_tk.get(e["to"])
            if a and b:
                is_sel_edge = sel_id and (e["from"] == sel_id or e["to"] == sel_id)
                cv.create_line(
                    a[0], a[1], b[0], b[1],
                    fill="#38bdf8" if is_sel_edge else cores_aresta.get(e["kind"], "#1e293b"),
                    width=2.0 if is_sel_edge else 1.0,
                )

        lista_ord.sort(key=lambda t: t[2])
        for sx, sy, _depth, sc, l_obj in lista_ord:
            is_sel = l_obj["id"] == sel_id
            r = max(3.6, (10.5 if is_sel else (8.0 if l_obj.get("is_rich_club_hub") else 5.2)) * sc)
            cv.create_oval(
                sx - r, sy - r, sx + r, sy + r,
                fill=l_obj["color"] if is_sel else "#071021",
                outline=l_obj["color"],
                width=2.2 if is_sel else 1.4,
            )
            if r >= 6.4 or is_sel:
                cv.create_text(
                    sx, sy,
                    text=str(l_obj["index"]),
                    fill="#030712" if is_sel else "#e2e8f0",
                    font=("Segoe UI", 6, "bold"),
                )

        win.after(45, _frame)

    win.after(60, _frame)
    if parent is None:
        win.mainloop()


def self_test() -> bool:
    """Valida geração do mapa neural dinâmico 4D/16D rotativo e da versão demo autônoma isolada."""
    d = gerar_dados_mapa_neural()
    assert d["stats"]["total_layers"] == 512
    assert d["stats"]["total_synapses"] == 262144
    assert d["stats"]["total_tensor_synapses_16d"] == 25165824
    assert len(d["layers"]) == 512
    assert "hebbian_bias" in d["layers"][0]
    assert "neuromodulators" in d["stats"]
    html_out = gerar_html_mapa_neural(d)
    assert '<canvas id="net">' in html_out
    assert "project4D" in html_out
    assert "Rotativo" in html_out
    assert "simularEstimulo" in html_out
    assert "drawRadar16D" in html_out
    assert "__PAYLOAD_JSON__" not in html_out

    # Valida isolamento estrito da versão Demo Autônoma Offline
    demo_html = gerar_html_demo_autonomo()
    assert "DEMO AUTÔNOMA" in demo_html
    assert "toggleDemoPresentation" in demo_html
    assert "simularCicloAutonomoDemo" in demo_html
    assert "fetch(" not in demo_html
    assert "/api/neural/map" not in demo_html
    assert "d0_semantic_engine" not in demo_html
    assert "d8_cyber_immunity_zerotrust_engine" not in demo_html
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Visualizador do Mapa Neural Dinâmico 4D/16D Rotativo da ONIX.")
    parser.add_argument("--export", type=Path, default=None, help="Exporta HTML5 interativo 4D/16D rotativo.")
    parser.add_argument("--export-demo", type=Path, default=None, help="Exporta HTML5 autônomo 100%% offline/isolado para demonstração pública.")
    parser.add_argument("--json", action="store_true", help="Imprime topologia em JSON.")
    parser.add_argument("--open", action="store_true", help="Abre janela gráfica nativa Tkinter 4D rotativa.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("neural_map_visualizer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.open:
        abrir_janela_mapa_neural_tk()
        return 0
    if args.export_demo:
        args.export_demo.parent.mkdir(parents=True, exist_ok=True)
        args.export_demo.write_text(gerar_html_demo_autonomo(), encoding="utf-8")
        print(f"Mapa neural DEMO AUTÔNOMO (offline/isolado) exportado em: {args.export_demo}")
        return 0
    dados = gerar_dados_mapa_neural()
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(gerar_html_mapa_neural(dados), encoding="utf-8")
        print(f"Mapa neural 4D/16D rotativo exportado em: {args.export}")
        return 0
    print(json.dumps(dados, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
