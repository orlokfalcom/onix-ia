#!/usr/bin/env python3
"""
ONIX Skill — Roteador Cognitivo Multi-Domínio (cognitive_router.py)

Amplia a estrutura neural da ONIX com classificação de domínio de conhecimento
em tempo real (< 1 ms, 100% Python stdlib) e seleção da melhor estratégia de
resposta (enciclopédia local, raciocínio lógico, engenharia/código, pesquisa
aberta em tempo real ou LLM local).

Uso CLI:
  python onix/skills/cognitive_router.py "como funciona a mecânica quântica?"
  python onix/skills/cognitive_router.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

DOMINIOS_COGITATIVOS: dict[str, dict[str, Any]] = {
    "computacao": {
        "label": "Computação & IA",
        "keywords": (
            "linux", "windows", "android", "sistema operacional", "sistemas operacionais",
            "python", "javascript", "banco de dados", "sql", "algoritmo", "inteligência artificial",
            "machine learning", "rede neural", "compilador", "nuvem", "api", "software", "cpu", "ram",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "ciberseguranca": {
        "label": "Cibersegurança & AppSec",
        "keywords": (
            "firewall", "phishing", "ransomware", "criptografia", "sha-256", "owasp",
            "vulnerabilidade", "pentest", "engenharia social", "vpn", "tor", "malware", "hash",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "matematica": {
        "label": "Matemática & Lógica",
        "keywords": (
            "matemática", "álgebra", "cálculo", "probabilidade", "estatística", "grafo",
            "equação", "derivada", "integral", "matriz", "sequência", "fibonacci", "geometria",
        ),
        "strategy": "logic_then_encyclopedia",
    },
    "fisica": {
        "label": "Física & Astronomia",
        "keywords": (
            "física", "quântica", "relatividade", "termodinâmica", "eletromagnetismo",
            "gravidade", "óptica", "astronomia", "buraco negro", "big bang", "planeta", "estrela",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "biologia_saude": {
        "label": "Biologia, Química & Saúde",
        "keywords": (
            "biologia", "fotossíntese", "dna", "adn", "evolução", "genética", "célula",
            "química", "átomo", "molécula", "medicina", "saúde", "neurociência", "imunitário",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "historia": {
        "label": "História & Geografia",
        "keywords": (
            "história", "brasil", "guerra", "império", "revolução", "renascimento",
            "idade média", "geografia", "amazônia", "clima", "geopolítica", "descobriu",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "economia": {
        "label": "Economia & Finanças",
        "keywords": (
            "economia", "inflação", "pib", "juros", "mercado financeiro", "política monetária",
            "investimento", "empreendedorismo", "macroeconomia", "dinheiro",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "filosofia_psicologia": {
        "label": "Filosofia & Psicologia",
        "keywords": (
            "filosofia", "psicologia", "inteligência emocional", "ética", "epistemologia",
            "método científico", "cognição", "comportamento", "empatia", "lógica",
        ),
        "strategy": "encyclopedia_then_llm",
    },
    "direito_engenharia": {
        "label": "Direito & Engenharia",
        "keywords": (
            "direito", "constituição", "lei", "engenharia", "robótica", "energia renovável",
            "eletrônica", "mecânica", "iot", "internet das coisas",
        ),
        "strategy": "encyclopedia_then_llm",
    },
}


def classificar_dominio_cognitivo(texto: str) -> dict[str, Any]:
    """Classifica o domínio principal e a estratégia neural ideal em < 1 ms."""
    low = (texto or "").lower().strip()
    melhor_dom = "geral"
    melhor_score = 0
    matches_dom: list[str] = []

    for dom, cfg in DOMINIOS_COGITATIVOS.items():
        acertos = [kw for kw in cfg["keywords"] if kw in low]
        if len(acertos) > melhor_score:
            melhor_score = len(acertos)
            melhor_dom = dom
            matches_dom = acertos

    eh_pergunta_conhecimento = bool(
        re.search(
            r"\b(o que [eé]|o que s[ãa]o|como funciona|explique|explica|defina|quem foi|quem [eé]|por que|qual a diferen[çc]a|fale sobre|pesquis)\b",
            low,
        )
    )
    cfg_sel = DOMINIOS_COGITATIVOS.get(melhor_dom, {"label": "Conhecimento Geral", "strategy": "encyclopedia_then_llm"})
    return {
        "domain": melhor_dom,
        "label": cfg_sel["label"],
        "strategy": cfg_sel["strategy"],
        "confidence": min(1.0, 0.4 + 0.3 * melhor_score) if melhor_score else 0.35,
        "matched_terms": matches_dom[:5],
        "is_knowledge_query": eh_pergunta_conhecimento,
    }


def self_test() -> bool:
    r1 = classificar_dominio_cognitivo("o que é mecânica quântica e buraco negro?")
    assert r1["domain"] == "fisica" and r1["is_knowledge_query"] is True
    r2 = classificar_dominio_cognitivo("explique como funciona um banco de dados e linux")
    assert r2["domain"] == "computacao"
    r3 = classificar_dominio_cognitivo("o que é inflação e PIB?")
    assert r3["domain"] == "economia"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Roteador Cognitivo Multi-Domínio da ONIX.")
    parser.add_argument("query", nargs="*", help="Pergunta a classificar.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("cognitive_router self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    q = " ".join(args.query).strip()
    print(json.dumps(classificar_dominio_cognitivo(q), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
