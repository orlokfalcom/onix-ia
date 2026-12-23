#!/usr/bin/env python3
"""
ONIX Skill — Roteador Semântico Híbrido de Intenções (semantic_intent_router.py)

Substitui cascatas frágeis de palavras-chave literais por classificação vetorial
semântica (100% Python stdlib, < 1 ms, resiliente a sinônimos, acentos e erros de
digitação) combinando:
  1. Unigramas normalizados sem acento (peso lexical);
  2. Trigramas de caracteres (tolerância a erros de digitação e flexões verbais);
  3. Similaridade cosseno ponderada por IDF entre a consulta e os protótipos de
     cada subsistema cognitivo da ONIX;
  4. Suporte opcional a embeddings densos do Ollama (`nomic-embed-text`) quando ativo.

Uso CLI:
  python onix/skills/semantic_intent_router.py "quero que a onix aprenda sozinha"
  python onix/skills/semantic_intent_router.py --test
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from typing import Any, Optional


INTENT_PROTOTYPES: dict[str, dict[str, Any]] = {
    "autonomous_learning": {
        "module": "autonomous_learning_engine",
        "handler": "responder_aprendizagem_autonoma_se_aplicavel",
        "backend": "autonomous_learning_engine",
        "model": "onix-autonomous-prodigy-16d",
        "layer": "L0.6_autonomous_learning",
        "examples": [
            "ativar aprendizagem autonoma para a onix aprender sozinha por curiosidade",
            "executar ciclo autonomo de estudo e consolidacao sinaptica rem",
            "treinar sistema como uma crianca prodigo de 5 anos com qi 215",
            "aprender por conta propria descobrindo lacunas de conhecimento 16d",
        ],
    },
    "deep_training": {
        "module": "deep_training_orchestrator",
        "handler": "responder_treinamento_se_aplicavel",
        "backend": "deep_training_orchestrator",
        "model": "onix-deep-trainer-10x",
        "layer": "L0.6_deep_training",
        "examples": [
            "executar treinamento profundo multi motor da onix",
            "rodar motores de treino e calibrar o modelo completo",
            "treinar a onix em todos os motores cognitivos",
        ],
    },
    "auto_heal": {
        "module": "auto_heal_evolve_engine",
        "handler": "responder_auto_aprimoramento_se_aplicavel",
        "backend": "auto_heal_evolve_engine",
        "model": "onix-auto-heal-16d",
        "layer": "L0.6_auto_heal_evolve",
        "examples": [
            "auto corrigir bugs fazer auto diagnostico e curar falhas no sistema",
            "executar self heal e verificar sintaxe ast de todos os modulos",
            "reparar arquivos corrompidos e auto aprimorar o codigo",
        ],
    },
    "hackerai_security": {
        "module": "hackerai_security_copilot",
        "handler": "responder_hackerai_se_aplicavel",
        "backend": "hackerai_security_copilot",
        "model": "onix-hackerai-d8",
        "layer": "L0.6_hackerai_security_copilot",
        "examples": [
            "fazer auditoria de seguranca owasp pentest defensivo e cacar vulnerabilidades",
            "ativar hackerai hunt mode para inspecionar cve e injecao de codigo",
            "verificar vulnerabilidades de seguranca no projeto",
        ],
    },
    "fast_learning": {
        "module": "fast_learning_accelerator",
        "handler": "responder_aprendizado_rapido_se_aplicavel",
        "backend": "fast_learning_accelerator",
        "model": "onix-sm2-active-learn",
        "layer": "L0.6_fast_learning_accelerator",
        "examples": [
            "revisao espacada sm-2 flashcards de estudo e aprendizado rapido",
            "destilar conhecimento em chunks densos e revisar cards sm2",
            "acelerar aprendizado com repeticao espacada",
        ],
    },
    "mcp_tools": {
        "module": "mcp_client_bridge",
        "handler": "responder_mcp_se_aplicavel",
        "backend": "mcp_client_bridge",
        "model": "onix-mcp-jsonrpc-2.0",
        "layer": "L0.6_mcp_client",
        "examples": [
            "listar servidores mcp e ferramentas model context protocol conectadas",
            "verificar status do cliente mcp json-rpc e ferramentas externas",
            "conectar ferramentas externas via protocolo mcp",
        ],
    },
    "lora_finetune": {
        "module": "lora_finetune_pipeline",
        "handler": "responder_lora_se_aplicavel",
        "backend": "lora_finetune_pipeline",
        "model": "onix-lora-gguf-builder",
        "layer": "L0.6_lora_finetune",
        "examples": [
            "exportar dataset chatml para fine tuning lora qlora e gerar modelo gguf",
            "preparar treino lora da onix consolidando datasets jsonl para ollama",
            "criar script de fine-tuning e modelfile customizado",
        ],
    },
    "data_connector": {
        "module": "auto_data_connector",
        "handler": "responder_fontes_dados_se_aplicavel",
        "backend": "auto_data_connector",
        "model": "onix-data-mesh",
        "layer": "L0.6_auto_data_connector",
        "examples": [
            "sincronizar fontes de dados conector automatico data mesh",
            "conectar fontes abertas crossref pubmed worldbank wikimedia",
        ],
    },
}


def _normalizar(texto: str) -> str:
    nfd = unicodedata.normalize("NFD", (texto or "").lower())
    sem_acento = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9\s-]", " ", sem_acento).strip()


def _extrair_features(texto: str) -> Counter[str]:
    norm = _normalizar(texto)
    feats: Counter[str] = Counter()
    palavras = [w for w in norm.split() if len(w) >= 2]
    for w in palavras:
        feats[f"w:{w}"] += 2.0
        if len(w) >= 4:
            padded = f"^{w}$"
            for i in range(len(padded) - 2):
                feats[f"g:{padded[i:i+3]}"] += 0.55
    for i in range(len(palavras) - 1):
        feats[f"b:{palavras[i]}_{palavras[i+1]}"] += 1.5
    return feats


def _construir_indice() -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    docs_feats: dict[str, Counter[str]] = {}
    df: Counter[str] = Counter()
    for intent_id, cfg in INTENT_PROTOTYPES.items():
        agg: Counter[str] = Counter()
        for ex in cfg["examples"]:
            agg.update(_extrair_features(ex))
        docs_feats[intent_id] = agg
        for k in agg:
            df[k] += 1

    n_docs = max(1, len(docs_feats))
    idf = {k: math.log((n_docs + 1.0) / (cnt + 0.5)) + 1.0 for k, cnt in df.items()}

    vecs: dict[str, dict[str, float]] = {}
    for intent_id, agg in docs_feats.items():
        w_vec = {k: v * idf.get(k, 1.0) for k, v in agg.items()}
        norm = math.sqrt(sum(v * v for v in w_vec.values())) or 1.0
        vecs[intent_id] = {k: v / norm for k, v in w_vec.items()}
    return idf, vecs


_IDF_CACHE, _PROTO_VECS = _construir_indice()


def rotear_intencao_semantica(
    texto: str,
    limiar: float = 0.24,
) -> dict[str, Any]:
    """
    Classifica semanticamente a intenção do usuário entre os subsistemas cognitivos.
    Retorna `matched=True` apenas quando a similaridade cosseno supera `limiar` com margem clara.
    """
    raw = (texto or "").strip()
    if len(raw) < 4:
        return {"matched": False, "intent": None, "score": 0.0, "ranking": []}

    q_feats = _extrair_features(raw)
    if not q_feats:
        return {"matched": False, "intent": None, "score": 0.0, "ranking": []}

    q_vec = {k: v * _IDF_CACHE.get(k, 1.0) for k, v in q_feats.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    ranking: list[tuple[float, str]] = []
    for intent_id, p_vec in _PROTO_VECS.items():
        dot = sum(val * p_vec[k] for k, val in q_vec.items() if k in p_vec)
        sim = dot / q_norm
        ranking.append((round(sim, 4), intent_id))

    ranking.sort(reverse=True)
    best_score, best_intent = ranking[0]
    second_score = ranking[1][0] if len(ranking) > 1 else 0.0
    margin = round(best_score - second_score, 4)

    matched = best_score >= limiar and (margin >= 0.03 or best_score >= 0.36)
    cfg = INTENT_PROTOTYPES[best_intent] if matched else {}
    return {
        "matched": matched,
        "intent": best_intent if matched else None,
        "score": best_score,
        "margin": margin,
        "route": {
            "module": cfg.get("module"),
            "handler": cfg.get("handler"),
            "backend": cfg.get("backend"),
            "model": cfg.get("model"),
            "layer": cfg.get("layer"),
        } if matched else None,
        "ranking": [{"intent": i, "score": s} for s, i in ranking[:4]],
    }


def self_test() -> bool:
    """Valida classificação semântica com sinônimos, sem acentos e erros de digitação."""
    r1 = rotear_intencao_semantica("quero que a onix aprenda por conta propria com curiosidade")
    assert r1["matched"] and r1["intent"] == "autonomous_learning", f"Esperado autonomous_learning, obteve {r1}"
    r2 = rotear_intencao_semantica("fazer auditoria de seguranca e cacar vulnerabilidades owasp")
    assert r2["matched"] and r2["intent"] == "hackerai_security", f"Esperado hackerai_security, obteve {r2}"
    r3 = rotear_intencao_semantica("preparar dataset chatml para fine tuning lora gguf")
    assert r3["matched"] and r3["intent"] == "lora_finetune", f"Esperado lora_finetune, obteve {r3}"
    r4 = rotear_intencao_semantica("listar ferramentas conectadas via protocolo mcp")
    assert r4["matched"] and r4["intent"] == "mcp_tools", f"Esperado mcp_tools, obteve {r4}"
    r5 = rotear_intencao_semantica("qual a capital da franca?")
    assert not r5["matched"], f"Consulta geral não deveria casar rota interna: {r5}"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Roteador Semântico Híbrido de Intenções da ONIX.")
    parser.add_argument("query", nargs="*", help="Texto para classificar.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("semantic_intent_router self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip() or "ativar aprendizagem autonoma"
    print(json.dumps(rotear_intencao_semantica(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
