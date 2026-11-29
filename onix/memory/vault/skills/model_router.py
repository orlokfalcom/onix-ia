#!/usr/bin/env python3
"""
ONIX Skill — Roteador Multi-Modelo Local (model_router.py)

Inspirado em arquiteturas Mixture-of-Agents / Multi-Model Routing:
Classifica o objetivo recebido por perfil cognitivo (`coding`, `reasoning`,
`vision`, `fast`, `general`), consulta os modelos realmente instalados no
Ollama local e seleciona o melhor especialista disponível com fallback seguro
para `qwen2.5-coder:7b`.

Uso CLI:
  python3 skills/model_router.py route "Otimize o algoritmo de busca binária"
  python3 skills/model_router.py test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any, Optional

OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
DEFAULT_MODEL = "qwen2.5-coder:7b"

# Preferência de especialistas locais por categoria de tarefa
MODEL_PREFERENCES: dict[str, list[str]] = {
    "coding": [
        "qwen3-coder", "devstral", "qwen2.5-coder:14b", "qwen2.5-coder:7b",
        "qwen2.5-coder:3b", "qwen2.5-coder:1.5b", "deepseek-coder-v2", "codellama",
    ],
    "reasoning": [
        "deepseek-r1:14b", "deepseek-r1:8b", "deepseek-r1:1.5b",
        "qwen3", "phi4", "qwen2.5:14b", "qwen2.5-coder:7b", "qwen2.5-coder:1.5b",
    ],
    "vision": ["llama4", "gemma3", "llama3.2-vision", "llava", "qwen2.5-coder:7b", "qwen2.5-coder:1.5b"],
    "fast": ["qwen2.5:0.5b", "gemma3:1b", "phi4-mini", "qwen2.5-coder:1.5b", "qwen2.5-coder:3b", "llama3.2:3b", "qwen2.5-coder:7b"],
    "general": ["qwen3", "llama4", "gemma3", "qwen2.5:7b", "llama3.1:8b", "qwen2.5:0.5b", "qwen2.5-coder:1.5b", "qwen2.5-coder:7b"],
}

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "vision": ["imagem", "image", "ocr", "screenshot", "foto", "diagrama", "pdf visual", "visão"],
    "reasoning": [
        "arquitetura", "planejar", "estrategia", "estratégia", "prova", "matemática",
        "analisar causa raiz", "raciocínio", "comparar", "trade-off", "design",
    ],
    "coding": [
        "python", "script", "skill", "código", "codigo", "bug", "refatorar",
        "teste", "api", "cli", "regex", "sql", "algoritmo", "função",
    ],
    "fast": ["resumir", "classificar", "extrair", "formatar", "traduzir"],
}


def classificar_tarefa(texto: str) -> str:
    """Classifica o texto da tarefa em uma categoria cognitiva."""
    lower = texto.lower()
    pontuacao: dict[str, int] = {cat: 0 for cat in CATEGORY_KEYWORDS}
    for cat, palavras in CATEGORY_KEYWORDS.items():
        for kw in palavras:
            if re.search(rf"\b{re.escape(kw)}\b", lower):
                pontuacao[cat] += 1

    melhor_cat, melhor_pts = max(pontuacao.items(), key=lambda kv: kv[1])
    return melhor_cat if melhor_pts > 0 else "coding"


def listar_modelos_ollama(url: str = OLLAMA_TAGS_URL, timeout_s: float = 2.0) -> list[str]:
    """Consulta a API local do Ollama e retorna a lista de modelos instalados."""
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
            return [m["name"] for m in dados.get("models", []) if "name" in m]
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return []


def rotear_modelo(
    tarefa: str,
    modelos_disponiveis: Optional[list[str]] = None,
    modelo_padrao: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Escolhe o melhor modelo local disponível para a tarefa fornecida."""
    categoria = classificar_tarefa(tarefa)
    instalados = (
        modelos_disponiveis
        if modelos_disponiveis is not None
        else listar_modelos_ollama()
    )

    preferidos = MODEL_PREFERENCES.get(categoria, [modelo_padrao])
    escolhido = modelo_padrao
    motivo = "fallback padrão (nenhum especialista adicional detectado)"

    for candidato in preferidos:
        for inst in instalados:
            if inst == candidato or inst.startswith(f"{candidato}:"):
                escolhido = inst
                motivo = f"especialista '{categoria}' disponível no Ollama local"
                break
        else:
            continue
        break

    return {
        "category": categoria,
        "selected_model": escolhido,
        "reason": motivo,
        "installed_count": len(instalados),
    }


def self_test() -> bool:
    """Valida classificação e roteamento com lista simulada de modelos."""
    r1 = rotear_modelo(
        "Analisar causa raiz e projetar arquitetura distribuída",
        modelos_disponiveis=["qwen2.5-coder:7b", "deepseek-r1:8b"],
    )
    assert r1["category"] == "reasoning" and r1["selected_model"] == "deepseek-r1:8b"

    r2 = rotear_modelo(
        "Criar script Python com testes unitários",
        modelos_disponiveis=["qwen2.5-coder:7b"],
    )
    assert r2["category"] == "coding" and r2["selected_model"] == "qwen2.5-coder:7b"

    r3 = rotear_modelo("Extrair texto de imagem OCR", modelos_disponiveis=[])
    assert r3["category"] == "vision" and r3["selected_model"] == DEFAULT_MODEL
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Roteador multi-modelo local da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_route = sub.add_parser("route", help="Seleciona modelo para uma tarefa.")
    p_route.add_argument("task", help="Descrição da tarefa.")
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("model_router self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    res = rotear_modelo(args.task)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
