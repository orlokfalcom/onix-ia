#!/usr/bin/env python3
"""
ONIX Skill — Pipeline Neural Paralelo de Alta Velocidade (neural_pipeline.py)

Acelera drasticamente respostas e geração de código da ONIX subdividindo o
processamento em camadas paralelas inspiradas em uma estrutura neural:

  Camada 0 (Reflexo Sináptico < 5ms):
    - Cache LRU de respostas recentes + reflexo imediato para matemática AST,
      saudações e comandos diretos sem acordar o LLM.

  Camada 1 (Neurônios Sensoriais em Paralelo — ThreadPoolExecutor):
    - Dispara simultaneamente: Escudo Cibernético + Busca no Disco (RAG) +
      Memória Semântica + Grafo de Conhecimento (GraphRAG) + Classificação de Intenção.

  Camada 2 (Córtex Executivo — Subprocessos / Especialistas):
    - Para geração de código: sintetiza, audita AST e testa em subprocesso isolado;
    - Para conversação: invoca o modelo local mais rápido (`qwen2.5:0.5b` em
      janela enxuta `num_ctx=1536`, `num_predict=256`, `keep_alive=30m`) com
      fallback instantâneo para o `offline_brain`.

  Camada 3 (Consolidação Assíncrona):
    - Persistência de métricas/memória executada em background após devolver
      a resposta ao usuário (latência percebida mínima).

Uso CLI:
  python3 skills/neural_pipeline.py "Calcule sqrt(144) * 5"
  python3 skills/neural_pipeline.py --test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

# Pools separados (sensorial 6 neurônios vs. lote) para máxima eficiência sem starvation em Modo Eco
_SENSORY_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=6, thread_name_prefix="onix-sensor")
_BATCH_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=2, thread_name_prefix="onix-batch")
_SYNAPTIC_CACHE: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
CACHE_MAX_ITEMS = 64
CACHE_TTL_S = 300.0

GREETING_RE = re.compile(r"^(oi|ol[áa]|bom dia|boa tarde|boa noite|e a[íi]|hello|hi)[\s!?.]*$", re.IGNORECASE)


def _normalizar_chave(texto: str) -> str:
    return " ".join(texto.lower().strip().split())


def _cache_get(chave: str) -> Optional[dict[str, Any]]:
    item = _SYNAPTIC_CACHE.get(chave)
    if not item:
        return None
    ts, val = item
    if (time.monotonic() - ts) > CACHE_TTL_S:
        _SYNAPTIC_CACHE.pop(chave, None)
        return None
    _SYNAPTIC_CACHE.move_to_end(chave)
    return dict(val)


def _cache_set(chave: str, val: dict[str, Any]) -> None:
    agora = time.monotonic()
    expiradas = [k for k, (ts, _) in _SYNAPTIC_CACHE.items() if (agora - ts) > CACHE_TTL_S]
    for k in expiradas:
        _SYNAPTIC_CACHE.pop(k, None)
    _SYNAPTIC_CACHE[chave] = (agora, dict(val))
    _SYNAPTIC_CACHE.move_to_end(chave)
    while len(_SYNAPTIC_CACHE) > CACHE_MAX_ITEMS:
        _SYNAPTIC_CACHE.popitem(last=False)


# ==============================================================================
# Camada 0 — Reflexo Sináptico (respostas em < 5ms)
# ==============================================================================

def _camada_reflexo(texto: str) -> Optional[dict[str, Any]]:
    """Responde instantaneamente números aleatórios (sem cache), saudações, cálculos AST e cache."""
    limpo = texto.strip()
    chave = _normalizar_chave(limpo)

    # Números aleatórios / sorteios NUNCA usam cache para gerar um novo valor a cada pedido
    try:
        from jarvis_core import _gerar_aleatorio_seguro  # type: ignore[import-not-found]
        aleat = _gerar_aleatorio_seguro(limpo)
        if aleat is not None:
            return {
                "reply": str(aleat["reply"]),
                "backend": "neural_reflex_random",
                "model": "onix-csprng",
                "layer": "L0_random_csprng",
            }
    except Exception:
        pass

    cached = _cache_get(chave)
    if cached is not None:
        cached["layer"] = "L0_cache"
        return cached

    if GREETING_RE.match(limpo):
        return {
            "reply": (
                "Olá! Sou a ONIX em modo neural paralelo. Posso responder dúvidas, "
                "criar e testar códigos Python, analisar dados ou auditar segurança. "
                "O que você gostaria de fazer agora?"
            ),
            "backend": "neural_reflex",
            "model": "onix-reflex",
            "layer": "L0_reflex",
        }

    try:
        from offline_brain import avaliar_expressao_matematica, classificar_intencao  # type: ignore[import-not-found]
        if classificar_intencao(limpo) == "math":
            val = avaliar_expressao_matematica(limpo)
            return {
                "reply": f"Resultado: **{val:g}**",
                "backend": "neural_reflex_math",
                "model": "onix-ast-math",
                "layer": "L0_math",
            }
    except Exception:
        pass

    return None


# ==============================================================================
# Camada 1 — Neurônios Sensoriais em Paralelo
# ==============================================================================

def _executar_camada_sensorial(texto: str) -> dict[str, Any]:
    """Dispara 6 neurônios sensoriais em paralelo (segurança, enciclopédia Wikipedia, domínio cognitivo, disco, semântica, grafo)."""

    def _n_seguranca() -> list[dict[str, str]]:
        try:
            from cyber_shield import inspecionar_texto_ameacas  # type: ignore[import-not-found]
            return inspecionar_texto_ameacas(texto, origem="neural_input")
        except Exception:
            return []

    def _n_enciclopedia() -> list[dict[str, Any]]:
        try:
            from wikipedia_learner import consultar_enciclopedia  # type: ignore[import-not-found]
            return consultar_enciclopedia(texto, top_k=2)
        except Exception:
            return []

    def _n_dominio() -> dict[str, Any]:
        try:
            from cognitive_router import classificar_dominio_cognitivo  # type: ignore[import-not-found]
            return classificar_dominio_cognitivo(texto)
        except Exception:
            return {"domain": "geral", "label": "Conhecimento Geral", "is_knowledge_query": False}

    def _n_disco() -> list[dict[str, Any]]:
        try:
            from disk_trainer import buscar_conhecimento  # type: ignore[import-not-found]
            return buscar_conhecimento(texto, top_k=2)
        except Exception:
            return []

    def _n_semantica() -> list[dict[str, Any]]:
        try:
            from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
            return SemanticMemory(use_ollama=False).buscar(texto, top_k=2)
        except Exception:
            return []

    def _n_grafo() -> list[str]:
        try:
            from knowledge_graph import consultar_grafo  # type: ignore[import-not-found]
            termos = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{4,}", texto)][:2]
            nos: list[str] = []
            for t in termos:
                g = consultar_grafo(t, profundidade=1, limite=3)
                for n in g.get("matched_nodes", [])[:2]:
                    nos.append(f"{n['id']}: {n['summary']}")
            return nos
        except Exception:
            return []

    f_seg = _SENSORY_POOL.submit(_n_seguranca)
    f_wiki = _SENSORY_POOL.submit(_n_enciclopedia)
    f_dom = _SENSORY_POOL.submit(_n_dominio)
    f_disc = _SENSORY_POOL.submit(_n_disco)
    f_sem = _SENSORY_POOL.submit(_n_semantica)
    f_gph = _SENSORY_POOL.submit(_n_grafo)

    def _safe(fut: concurrent.futures.Future[Any], default: Any) -> Any:
        try:
            return fut.result(timeout=4.0)
        except Exception:
            return default

    return {
        "threats": _safe(f_seg, []),
        "wiki_hits": _safe(f_wiki, []),
        "domain_info": _safe(f_dom, {"domain": "geral", "label": "Conhecimento Geral", "is_knowledge_query": False}),
        "disk_hits": _safe(f_disc, []),
        "semantic_hits": _safe(f_sem, []),
        "graph_hits": _safe(f_gph, []),
    }


# ==============================================================================
# Camada 2 & 3 — Córtex Executivo + Consolidação Assíncrona
# ==============================================================================

def processar_neural(
    texto: str,
    historico: Optional[list[dict[str, str]]] = None,
    preferencia_backend: str = "auto",
    on_consolidar: Optional[Callable[[dict[str, Any]], None]] = None,
) -> dict[str, Any]:
    """
    Processa uma entrada através das 3 camadas neurais paralelas para máxima
    velocidade de resposta ou criação de código.
    """
    t0 = time.perf_counter()

    # Camada 0: Reflexo instantâneo (< 5ms)
    reflexo = _camada_reflexo(texto)
    if reflexo is not None:
        reflexo["latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        return reflexo

    # Camada 0.25: Adaptação por Feedback Humano (RLHF local — prioriza correções verificadas)
    try:
        from ai_mastery_engine import consultar_feedback_humano  # type: ignore[import-not-found]
        fb_hit = consultar_feedback_humano(texto)
        if fb_hit is not None:
            res_fb = {
                "reply": str(fb_hit["correction"]),
                "backend": "human_feedback_memory",
                "model": "onix-rlhf-local",
                "layer": "L0.25_human_feedback",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_fb)
            return res_fb
    except Exception:
        pass

    # Camada 0.5: Raciocínio Lógico-Matemático Determinístico (SAT formal + sequências QI / padrões)
    try:
        from formal_logic_engine import tentar_resolver_logica_formal  # type: ignore[import-not-found]
        sat_res = tentar_resolver_logica_formal(texto)
        if sat_res is not None:
            res_sat = {
                "reply": sat_res["reply"],
                "backend": "formal_logic_engine",
                "model": "onix-sat-solver",
                "layer": "L0.5_formal_logic_sat",
                "rule": sat_res["rule"],
                "confidence": "EXATA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _cache_set(_normalizar_chave(texto), res_sat)
            _disparar_consolidacao(on_consolidar, res_sat)
            return res_sat
    except Exception:
        pass

    try:
        from bncc_math_analyzer import tentar_resolver_matematica_avancada  # type: ignore[import-not-found]
        math_adv = tentar_resolver_matematica_avancada(texto)
        if math_adv is not None:
            res_ma = {
                "reply": math_adv["reply"],
                "backend": "bncc_math_analyzer",
                "model": "onix-math-exact",
                "layer": "L0.5_bncc_math_exact",
                "rule": math_adv["rule"],
                "confidence": "EXATA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _cache_set(_normalizar_chave(texto), res_ma)
            _disparar_consolidacao(on_consolidar, res_ma)
            return res_ma
    except Exception:
        pass

    # Camada 0.6: Capacidades do Connectoma 256 camadas — Síntese 6D explícita e Simulação 4D de Cenários
    try:
        from hyper_6d_synthesizer import responder_sintese_6d_se_aplicavel  # type: ignore[import-not-found]
        _txt_6d = responder_sintese_6d_se_aplicavel(texto)
        if _txt_6d:
            res_6d = {
                "reply": _txt_6d,
                "backend": "hyper_6d_synthesizer",
                "model": "onix-connectome-256",
                "layer": "L0.6_hyper_6d_synthesis",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            try:
                from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
                notificar_evento_neuroplasticidade("hyper_6d_synthesis", sucesso=True, detalhe=texto[:120])
            except Exception:
                pass
            _disparar_consolidacao(on_consolidar, res_6d)
            return res_6d
    except Exception:
        pass

    try:
        from tesseract_4d_simulator import responder_simulacao_4d_se_aplicavel  # type: ignore[import-not-found]
        _txt_4d = responder_simulacao_4d_se_aplicavel(texto)
        if _txt_4d:
            res_4d = {
                "reply": _txt_4d,
                "backend": "tesseract_4d_simulator",
                "model": "onix-connectome-256",
                "layer": "L0.6_tesseract_4d_scenarios",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            try:
                from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
                notificar_evento_neuroplasticidade("scenario_4d_simulated", sucesso=True, detalhe=texto[:120])
            except Exception:
                pass
            _disparar_consolidacao(on_consolidar, res_4d)
            return res_4d
    except Exception:
        pass

    try:
        from global_news_knowledge_absorber import responder_noticias_mundo_se_aplicavel  # type: ignore[import-not-found]
        _txt_gl = responder_noticias_mundo_se_aplicavel(texto)
        if _txt_gl:
            res_gl = {
                "reply": _txt_gl,
                "backend": "global_news_knowledge_absorber",
                "model": "onix-global-knowledge",
                "layer": "L0.6_global_news_knowledge",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_gl)
            return res_gl
    except Exception:
        pass

    try:
        from deep_training_orchestrator import responder_treinamento_se_aplicavel  # type: ignore[import-not-found]
        _txt_tr = responder_treinamento_se_aplicavel(texto)
        if _txt_tr:
            res_tr = {
                "reply": _txt_tr,
                "backend": "deep_training_orchestrator",
                "model": "onix-deep-trainer-10x",
                "layer": "L0.6_deep_training",
                "confidence": "EXATA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_tr)
            return res_tr
    except Exception:
        pass

    try:
        from poe_multi_bot_orchestrator import responder_poe_se_aplicavel  # type: ignore[import-not-found]
        _txt_poe = responder_poe_se_aplicavel(texto)
        if _txt_poe:
            res_poe = {
                "reply": _txt_poe,
                "backend": "poe_multi_bot_orchestrator",
                "model": "onix-poe-16d",
                "layer": "L0.6_poe_multi_bot",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_poe)
            return res_poe
    except Exception:
        pass

    try:
        from hackerai_security_copilot import responder_hackerai_se_aplicavel  # type: ignore[import-not-found]
        _txt_hai = responder_hackerai_se_aplicavel(texto)
        if _txt_hai:
            res_hai = {
                "reply": _txt_hai,
                "backend": "hackerai_security_copilot",
                "model": "onix-hackerai-d8",
                "layer": "L0.6_hackerai_security_copilot",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            try:
                from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
                notificar_evento_neuroplasticidade("security_threat_blocked", sucesso=True, detalhe=texto[:120])
            except Exception:
                pass
            _disparar_consolidacao(on_consolidar, res_hai)
            return res_hai
    except Exception:
        pass

    try:
        from auto_heal_evolve_engine import responder_auto_aprimoramento_se_aplicavel  # type: ignore[import-not-found]
        _txt_ah = responder_auto_aprimoramento_se_aplicavel(texto)
        if _txt_ah:
            res_ah = {
                "reply": _txt_ah,
                "backend": "auto_heal_evolve_engine",
                "model": "onix-auto-heal-16d",
                "layer": "L0.6_auto_heal_evolve",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_ah)
            return res_ah
    except Exception:
        pass

    try:
        from auto_data_connector import responder_fontes_dados_se_aplicavel  # type: ignore[import-not-found]
        _txt_dc = responder_fontes_dados_se_aplicavel(texto)
        if _txt_dc:
            res_dc = {
                "reply": _txt_dc,
                "backend": "auto_data_connector",
                "model": "onix-data-mesh",
                "layer": "L0.6_auto_data_connector",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_dc)
            return res_dc
    except Exception:
        pass

    try:
        from fast_learning_accelerator import responder_aprendizado_rapido_se_aplicavel  # type: ignore[import-not-found]
        _txt_fl = responder_aprendizado_rapido_se_aplicavel(texto)
        if _txt_fl:
            res_fl = {
                "reply": _txt_fl,
                "backend": "fast_learning_accelerator",
                "model": "onix-sm2-active-learn",
                "layer": "L0.6_fast_learning_accelerator",
                "confidence": "ALTA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_fl)
            return res_fl
    except Exception:
        pass

    try:
        from reasoning_engine import resolver_sequencia_logica  # type: ignore[import-not-found]
        seq_res = resolver_sequencia_logica(texto)
        if seq_res is not None:
            res_seq = {
                "reply": seq_res["reply"],
                "backend": "reasoning_engine",
                "model": "onix-logic-exact",
                "layer": "L0.5_deterministic_logic",
                "rule": seq_res["rule"],
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _cache_set(_normalizar_chave(texto), res_seq)
            _disparar_consolidacao(on_consolidar, res_seq)
            return res_seq
    except Exception:
        pass

    # Camada 1: Sensorial paralela (6 neurônios simultâneos) + Connectoma 256 Camadas + Roteamento MoE 16×256
    sensorial = _executar_camada_sensorial(texto)
    neural_100_info: dict[str, Any] = {}
    moe_info: dict[str, Any] = {}
    try:
        from interlaced_neural_core import executar_rede_100_camadas  # type: ignore[import-not-found]
        neural_100_info = executar_rede_100_camadas(texto, sinais_sensoriais=sensorial)
        from moe_neural_router import rotear_especialistas_moe  # type: ignore[import-not-found]
        moe_info = rotear_especialistas_moe(texto, sinais_sensoriais=sensorial, top_k=4, telemetry=neural_100_info)
    except Exception:
        if not neural_100_info:
            neural_100_info = {"layers_traversed": 256, "interlaced_synapses": 65536}
    if moe_info:
        neural_100_info["moe_recommended_skills"] = moe_info.get("recommended_skills", [])
    criticos = [a for a in sensorial["threats"] if a.get("severity") == "CRITICAL"]
    if criticos:
        res_blk = {
            "reply": "Bloqueado pelo Escudo Cibernético da ONIX (padrão malicioso crítico detectado).",
            "backend": "cyber_shield",
            "model": "onix-shield",
            "layer": "L1_shield",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
        _disparar_consolidacao(on_consolidar, res_blk)
        return res_blk

    # Monta contexto RAG triplo deduplicado SOMENTE quando realmente relevante à pergunta
    trechos_ctx: list[str] = []
    vistos: set[str] = set()
    try:
        from offline_brain import _evidencia_relevante  # type: ignore[import-not-found]
    except Exception:
        def _evidencia_relevante(_q: str, _t: str) -> bool:
            return False

    def _add_ctx(rotulo: str, trecho: str, limite: int = 220) -> None:
        if not _evidencia_relevante(texto, trecho):
            return
        limpo = " ".join((trecho or "").split())[:limite]
        chave = limpo[:60].lower()
        if limpo and chave not in vistos:
            vistos.add(chave)
            trechos_ctx.append(f"[{rotulo}] {limpo}")

    for s in sensorial.get("semantic_hits", [])[:2]:
        _add_ctx("Memória", s.get("content", "") if isinstance(s, dict) else str(s), 200)
    for h in sensorial.get("disk_hits", [])[:2]:
        _add_ctx(Path(h["file_path"]).name, h.get("excerpt", ""), 220)
    for g in sensorial.get("graph_hits", [])[:2]:
        _add_ctx("Grafo", g, 160)
    bloco_ctx = "\n".join(trechos_ctx)

    # Camada 1.25: Córtex Enciclopédico Instantâneo (Wikipedia local aprendida em < 15 ms, 100% offline)
    dom_info = sensorial.get("domain_info") or {}
    wiki_hits = sensorial.get("wiki_hits") or []
    low_chk = texto.lower()
    pede_acao_especial = any(
        k in low_chk
        for k in (
            "criar imagem", "gerar imagem", "salvar em pdf", "salvar em docx",
            "criar software", "criar skill", "gerar código", "gerar codigo", "escrever script",
            "pesquisa profunda", "busca profunda", "pesquise profundamente", "deep research",
            "dossiê", "dossie", "aprofunde", "na internet", "na web", "no google", "online",
        )
    )
    if wiki_hits and not pede_acao_especial and float(wiki_hits[0].get("score", 0.0)) >= 55.0:
        melhor_w = wiki_hits[0]
        res_wiki = {
            "reply": f"{melhor_w['title']}:\n{melhor_w['summary']}\nFonte: {melhor_w['url']}",
            "backend": "onix_encyclopedia",
            "model": "onix-wiki-cortex",
            "layer": "L1.25_encyclopedia_cortex",
            "domain": dom_info.get("domain", melhor_w.get("domain", "geral")),
            "confidence": "ALTA",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
        _cache_set(_normalizar_chave(texto), res_wiki)
        _disparar_consolidacao(on_consolidar, res_wiki)
        return res_wiki

    # Camada 1.5: Pesquisa Profunda Online (Deep Research em 10 fontes) ou Pesquisa Multi-Fontes
    _txt_sem_wake = re.sub(r"^(?:(?:oi|ol[áa]|ei)\s+)?(?:[oô]nix|jarvis)[\s,:!-]+", "", texto.strip(), flags=re.IGNORECASE)
    _m_deep = re.match(
        r"^(?:pesquisa\s+profunda|busca\s+profunda|pesquise\s+profundamente|busque\s+profundamente|"
        r"deep\s+research|dossi[êe]|aprofunde|investigue\s+a\s+fundo)"
        r"(?:\s+(?:na\s+internet|na\s+web|online))?"
        r"(?:\s+(?:sobre|de|do|da|em|por))?\s+(.+)$",
        _txt_sem_wake,
        flags=re.IGNORECASE,
    )
    if _m_deep:
        _termo_dp = _m_deep.group(1).strip(" ?!.:")
        try:
            from web_deep_researcher import pesquisar_profundo_online  # type: ignore[import-not-found]
            _res_dp = pesquisar_profundo_online(_termo_dp, salvar_relatorio=True)
            res_dp_out = {
                "reply": str(_res_dp.get("summary", "")),
                "backend": "deep_web_research",
                "model": "onix-deep-researcher",
                "layer": "L1.5_deep_research_online",
                "domain": dom_info.get("domain", "geral"),
                "sources_consulted": _res_dp.get("sources_consulted", []),
                "confidence": "ALTA" if _res_dp.get("ok") else "BAIXA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_dp_out)
            return res_dp_out
        except Exception:
            pass

    _m_web = re.match(
        r"^(?:pesquisa|pesquisar|pesquise|busca|buscar|busque|procura|procurar|procure)"
        r"\s+(?:na\s+internet|na\s+web|no\s+google|online)"
        r"(?:\s+(?:sobre|por|o\s+que\s+[eé]))?\s+(.+)$",
        _txt_sem_wake,
        flags=re.IGNORECASE,
    )
    if _m_web:
        _termo_web = _m_web.group(1).strip(" ?!.:")
        try:
            from online_ai_bridge import pesquisar_na_internet  # type: ignore[import-not-found]
            _res_web = pesquisar_na_internet(_termo_web)
            # Neuroplasticidade: grava o artigo Wikipedia aprendido em segundo plano para recall offline futuro
            _wiki_obj = _res_web.get("wikipedia")
            if isinstance(_wiki_obj, dict) and _wiki_obj.get("title") and _wiki_obj.get("extract"):
                def _persistir_wiki(obj: dict[str, Any], dom: str) -> None:
                    try:
                        from wikipedia_learner import salvar_artigo_wiki  # type: ignore[import-not-found]
                        salvar_artigo_wiki(
                            {
                                "title": obj["title"],
                                "summary": obj["extract"],
                                "url": obj.get("url", ""),
                                "lang": obj.get("lang", "pt"),
                                "related": [],
                            },
                            domain=dom,
                        )
                    except Exception:
                        pass
                _BATCH_POOL.submit(_persistir_wiki, dict(_wiki_obj), str(dom_info.get("domain", "geral")))
            res_web_out = {
                "reply": str(_res_web.get("summary", "")),
                "backend": "internet_search",
                "model": "onix-web-research",
                "layer": "L1.5_internet_search",
                "domain": dom_info.get("domain", "geral"),
                "confidence": "ALTA" if _res_web.get("ok") else "BAIXA",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_web_out)
            return res_web_out
        except Exception:
            pass

    # Verifica pedidos diretos ao Estúdio Criador (imagem, documento pdf/docx ou software completo)
    low = texto.lower()
    if any(k in low for k in ("criar imagem", "gerar imagem", "crie uma imagem", "salvar em pdf", "salvar em docx", "criar software", "crie um software")):
        try:
            from creator_studio import (  # type: ignore[import-not-found]
                DEFAULT_OUTPUT_DIR,
                criar_imagem_png,
                criar_imagem_svg,
                criar_software_completo,
                salvar_documento,
            )
            ts = time.strftime("%Y%m%d_%H%M%S")
            if "imagem" in low:
                out = criar_imagem_svg(DEFAULT_OUTPUT_DIR / f"onix_{ts}.svg", texto[:40]) if "svg" in low else criar_imagem_png(DEFAULT_OUTPUT_DIR / f"onix_{ts}.png")
                msg = f"Imagem criada com sucesso em: `{out}`"
            elif "pdf" in low or "docx" in low:
                ext = "pdf" if "pdf" in low else "docx"
                out = salvar_documento(DEFAULT_OUTPUT_DIR / f"documento_{ts}.{ext}", "Documento ONIX", texto)
                msg = f"Documento `.{ext}` salvo com sucesso em: `{out}`"
            else:
                tipo = "api_rest" if "api" in low else ("cli_tool" if "cli" in low else "web_app")
                sw = criar_software_completo(f"software_{ts}", tipo=tipo)
                msg = f"Software completo (`{tipo}`) criado em `{sw['path']}` com os arquivos: {', '.join(sw['files'])}."
            res_cs = {
                "reply": msg,
                "backend": "creator_studio",
                "model": "onix-creator",
                "layer": "L2_creator",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res_cs)
            return res_cs
        except Exception:
            pass

    # Verifica se o pedido é criação de código/skill
    pede_codigo = any(
        k in texto.lower()
        for k in ("criar skill", "criar a skill", "./skills/", "gerar código", "gerar codigo", "escrever script")
    )

    if pede_codigo:
        try:
            from autonomous_engine import executar_modo_standalone  # type: ignore[import-not-found]
            _status, _rc, saida = executar_modo_standalone(texto)
            res = {
                "reply": saida.strip(),
                "backend": "neural_codegen",
                "model": "onix-coder-fast",
                "layer": "L2_codegen_subprocess",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
            _disparar_consolidacao(on_consolidar, res)
            return res
        except Exception:
            pass

    # Camada 2: Córtex Executivo (Ollama rápido em Modo Eco ou fallback offline instantâneo)
    resposta = ""
    backend_usado = "offline_brain"
    modelo_usado = "onix-offline"

    if preferencia_backend in {"auto", "ollama"}:
        try:
            from autonomous_engine import _chamar_ollama_chat, detectar_backend  # type: ignore[import-not-found]
            info = detectar_backend(preferencia=preferencia_backend)
            if info["backend"] == "ollama":
                modo_onix = "FOCO"
                plano_rac: dict[str, Any] = {"complexity": "simples", "reasoning_guide": "", "prefer_specialist_model": False}
                try:
                    from jarvis_core import obter_modo_onix  # type: ignore[import-not-found]
                    modo_onix = obter_modo_onix()
                except Exception:
                    pass
                try:
                    from reasoning_engine import construir_plano_raciocinio  # type: ignore[import-not-found]
                    plano_rac = construir_plano_raciocinio(texto, modo=modo_onix)
                except Exception:
                    pass

                # Seleciona modelo treinado especialista quando disponível no Ollama local
                modelos_disp = set(info.get("ollama_models") or [])
                if modo_onix == "DEV" and "onix-dev:latest" in modelos_disp:
                    modelo_usado = "onix-dev:latest"
                elif plano_rac.get("prefer_specialist_model") and "onix-omni:latest" in modelos_disp:
                    modelo_usado = "onix-omni:latest"
                elif "onix-core:latest" in modelos_disp:
                    modelo_usado = "onix-core:latest"
                else:
                    modelo_usado = "qwen2.5:0.5b"

                sys_hum = (
                    "Você é a ONIX, assistente inteligente em português do Brasil. "
                    "Responda de forma direta, precisa e estritamente relacionada ao que o usuário perguntou. "
                    "Nunca invente fatos; se não souber, diga com clareza."
                )
                try:
                    from human_precision_calibrator import construir_diretiva_humana_e_precisao  # type: ignore[import-not-found]
                    dir_h = construir_diretiva_humana_e_precisao(texto)
                    if dir_h.get("system_prompt"):
                        sys_hum = dir_h["system_prompt"]
                except Exception:
                    pass

                eco_threads = int(os.environ.get("ONIX_ECO_THREADS", "2"))
                msgs = list(historico[-4:]) if historico else [
                    {
                        "role": "system",
                        "content": sys_hum,
                    }
                ]
                # Prompt enxuto para máxima velocidade e precisão em CPU (sem poluir o contexto)
                partes_prompt = []
                if bloco_ctx:
                    partes_prompt.append(f"Contexto relevante:\n{bloco_ctx}")
                partes_prompt.append(texto)
                prompt_final = "\n\n".join(partes_prompt) if len(partes_prompt) > 1 else texto
                msgs.append({"role": "user", "content": prompt_final})
                resposta = _chamar_ollama_chat(
                    info["ollama_url"],
                    modelo_usado,
                    msgs,
                    timeout_s=20,
                    ollama_options={
                        "num_gpu": 0,
                        "num_ctx": 1024,
                        "num_predict": 220,
                        "num_thread": eco_threads,
                    },
                )
                if resposta:
                    backend_usado = "ollama_neural"
        except Exception:
            resposta = ""

    if not resposta:
        try:
            from offline_brain import responder_offline  # type: ignore[import-not-found]
            r_off = responder_offline(texto)
            resposta = str(r_off.get("answer", ""))
        except Exception:
            resposta = "Pronta para ajudar! Pode detalhar um pouco mais o que deseja?"

    # Camada 2.5: Barreira anti-erros clássicos de IAs (loops, DLP de segredos e calibração)
    confianca = "ESTIMADA"
    try:
        from ai_reliability_guard import filtrar_e_calibrar_resposta  # type: ignore[import-not-found]
        evids = [h["excerpt"] for h in sensorial["disk_hits"][:2]]
        cal = filtrar_e_calibrar_resposta(resposta, evidencias=evids)
        resposta = cal["reply"]
        confianca = cal["confidence"]
    except Exception:
        pass

    try:
        from web_ui import limpar_resposta_sem_html  # type: ignore[import-not-found]
        resposta = limpar_resposta_sem_html(resposta)
    except Exception:
        pass

    precision_score = 0.75
    human_calibrated = False
    try:
        from human_precision_calibrator import calibrar_resposta_humana_e_precisa  # type: ignore[import-not-found]
        evids_cal = [h["excerpt"] for h in sensorial["disk_hits"][:3]] + list(trechos_ctx[:3])
        cal_h = calibrar_resposta_humana_e_precisa(texto, resposta, evidencias=evids_cal, confianca_atual=confianca)
        resposta = cal_h["reply"]
        confianca = cal_h["confidence"]
        precision_score = float(cal_h.get("precision_score", 0.75))
        human_calibrated = bool(cal_h.get("human_calibrated", True))
    except Exception:
        pass

    resultado = {
        "reply": resposta,
        "backend": backend_usado,
        "model": modelo_usado,
        "confidence": confianca,
        "precision_score": precision_score,
        "human_calibrated": human_calibrated,
        "layer": "L2_cortex",
        "rag_sources": len(trechos_ctx),
        "sensory_hits": len(sensorial["disk_hits"]) + len(sensorial["semantic_hits"]) + len(sensorial["graph_hits"]),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }

    _cache_set(_normalizar_chave(texto), resultado)
    _disparar_consolidacao(on_consolidar, resultado, pergunta_orig=texto)
    return resultado


def _disparar_consolidacao(
    cb: Optional[Callable[[dict[str, Any]], None]],
    res: dict[str, Any],
    pergunta_orig: str = "",
) -> None:
    """Camada 3: executa consolidação na memória semântica e callbacks pós-resposta em background."""
    def _consolidar() -> None:
        if cb is not None:
            try:
                cb(res)
            except Exception:
                pass
        # Barramento fluente de Neuroplasticidade & Evolução (B10) acoplado a todas as camadas e segurança
        try:
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            camada = str(res.get("layer", ""))
            mapa_ev = {
                "L1_shield": "security_threat_blocked",
                "L0.25_human_feedback": "human_feedback_applied",
                "L0.5_formal_logic_sat": "formal_logic_solved",
                "L0.5_bncc_math_exact": "bncc_math_solved",
                "L1.25_encyclopedia_cortex": "encyclopedia_recalled",
                "L1.5_deep_research_online": "deep_research_completed",
                "L1.5_internet_search": "deep_research_completed",
            }
            ev_nome = mapa_ev.get(camada, "general_inference")
            notificar_evento_neuroplasticidade(ev_nome, sucesso=True, detalhe=camada)
        except Exception:
            pass
        resp_txt = str(res.get("reply", "")).strip()
        if pergunta_orig and len(resp_txt) >= 90 and res.get("backend") in {"ollama_neural", "neural_codegen"}:
            try:
                from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
                SemanticMemory(use_ollama=False).adicionar(
                    f"Q: {pergunta_orig[:180]} | A: {resp_txt[:320]}",
                    "neural_consolidation",
                )
            except Exception:
                pass

    _BATCH_POOL.submit(_consolidar)


def processar_lote_neural(
    prompts: list[str],
    preferencia_backend: str = "standalone",
) -> list[dict[str, Any]]:
    """Processa múltiplos prompts em paralelo respeitando o teto de threads do Modo Eco."""
    futuros = [
        _BATCH_POOL.submit(processar_neural, p, None, preferencia_backend)
        for p in prompts
    ]
    return [f.result(timeout=60.0) for f in futuros]


def self_test() -> bool:
    """Valida Camada 0 (reflexo + cache), lote paralelo e Camada 1."""
    r_math = processar_neural("sqrt(144) * 5", preferencia_backend="standalone")
    assert "60" in r_math["reply"] and r_math["layer"] == "L0_math"

    r_hi = processar_neural("Olá!", preferencia_backend="standalone")
    assert r_hi["layer"] == "L0_reflex"

    r_qa1 = processar_neural("Como funciona a ONIX?", preferencia_backend="standalone")
    assert r_qa1["reply"]
    r_qa2 = processar_neural("Como funciona a ONIX?", preferencia_backend="standalone")
    assert r_qa2["layer"] == "L0_cache" and r_qa2["latency_ms"] < 50.0

    lote = processar_lote_neural(["Olá!", "2 + 2 * 5"], preferencia_backend="standalone")
    assert len(lote) == 2 and "12" in lote[1]["reply"]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline Neural Paralelo da ONIX.")
    parser.add_argument("prompt", nargs="?", default="")
    parser.add_argument("--backend", default="auto")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("neural_pipeline self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if not args.prompt.strip():
        print("Informe um prompt ou use --test.")
        return 1

    res = processar_neural(args.prompt.strip(), preferencia_backend=args.backend)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
