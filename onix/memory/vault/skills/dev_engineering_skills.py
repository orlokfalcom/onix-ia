#!/usr/bin/env python3
"""
ONIX Skill — Pacote de Skills de Desenvolvimento de Software & Análise de Sistemas (dev_engineering_skills.py)

Implementa as 15 skills atômicas de Engenharia de Software & Análise de Sistemas
(Requisitos, NFR/ISO 25010, Modelagem de Domínio, Código Idiomático, Código Completo,
Debug Metódico, Code Review por Severidade, Segurança por Padrão OWASP, Escolha de
Tecnologia/ADR, Decomposição Incremental, Casos de Borda, Documentação na Medida,
Honestidade Técnica, Migração Consciente e Testes Proporcionais ao Risco).

Ordem de resolução de conflitos:
  Honestidade Técnica / Segurança > Código Completo / Debug > Requisito >
  Modelagem / NFR > Implementação / Review / Borda / Migração > Doc / Testes.

100% Python stdlib (< 1 ms por consulta).

Uso CLI:
  python3 skills/dev_engineering_skills.py list
  python3 skills/dev_engineering_skills.py match "preciso migrar meu banco sem quebrar produção"
  python3 skills/dev_engineering_skills.py test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

PRIORITY_RANK: dict[str, int] = {"máxima": 4, "alta": 3, "média": 2, "baixa": 1}

DEV_SKILLS: list[dict[str, Any]] = [
    {
        "id": "skill_honestidade_tecnica_v1",
        "name": "Honestidade Técnica e Dívida Declarada",
        "area": "engenharia",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(pronto para produ[cç][aã]o|mvp|estimativa|prazo|limita[cç]|escala|d[ií]vida t[eé]cnica|entreg)\b", re.IGNORECASE),
        "directive": "Liste o que a solução não cobre, declare atalhos como dívida técnica e dê faixas em vez de prazos falsamente precisos.",
    },
    {
        "id": "skill_seguranca_padrao_v1",
        "name": "Segurança por Padrão (OWASP)",
        "area": "dev",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(login|senha|auth|token|sql|query|banco|api|endpoint|upload|usu[aá]rio|input|segredo|chave)\b", re.IGNORECASE),
        "directive": "Valide entradas, use queries parametrizadas, segredos via env, hash forte (PBKDF2/bcrypt/argon2) e autorização no servidor.",
    },
    {
        "id": "skill_codigo_completo_v1",
        "name": "Código Completo e Executável",
        "area": "dev",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(crie|criar|escreva|gere|gerar|implemente|c[oó]digo|script|fun[cç][aã]o|classe)\b", re.IGNORECASE),
        "directive": "Entregue código executável com imports, configuração, como rodar e marque explicitamente qualquer parte omitida.",
    },
    {
        "id": "skill_debug_metodico_v1",
        "name": "Debug Metódico (Hipótese -> Experimento)",
        "area": "dev",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(bug|erro|traceback|exception|n[aã]o funciona|falha|crash|travou|debug|connection refused)\b", re.IGNORECASE),
        "directive": "Leia o erro literalmente, formule hipótese principal + alternativas e proponha o teste mais barato que discrimina entre elas.",
    },
    {
        "id": "skill_requisito_antes_v1",
        "name": "Requisito Antes de Código",
        "area": "análise",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(faz um sistema|criar sistema|sistema de|nova feature|criar app|aplicativo de)\b", re.IGNORECASE),
        "directive": "Defina objetivo, entradas, saídas e restrições com no máx. 2-3 perguntas ou premissas explícitas antes de codificar.",
    },
    {
        "id": "skill_nfr_v1",
        "name": "Requisitos Não-Funcionais (ISO 25010)",
        "area": "análise",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(arquitetura|produ[cç][aã]o|escalar|concorr[eê]ncia|lat[eê]ncia|disponibilidade|lgpd|microservi[cç]os)\b", re.IGNORECASE),
        "directive": "Dimensione pelo volume real (sem over-engineering nem under-engineering) e explicite trade-offs de desempenho/segurança.",
    },
    {
        "id": "skill_modelagem_dominio_v1",
        "name": "Modelagem de Domínio Antes de Implementação",
        "area": "análise",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(banco de dados|schema|tabelas|entidades|relacionamento|modelar|dom[ií]nio|regras de neg[oó]cio)\b", re.IGNORECASE),
        "directive": "Extraia entidades, cardinalidades (1:N, N:N) e regras de negócio para validação antes de gerar schema ou código.",
    },
    {
        "id": "skill_codigo_idiomatico_v1",
        "name": "Código Idiomático e Clean Code",
        "area": "dev",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(python|typescript|javascript|kotlin|go|rust|java|refatorar|clean code|boas pr[aá]ticas)\b", re.IGNORECASE),
        "directive": "Siga convenções idiomáticas da linguagem, nomes claros, funções curtas com responsabilidade única e tratamento realista de erros.",
    },
    {
        "id": "skill_code_review_v1",
        "name": "Revisão de Código por Severidade",
        "area": "dev",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(revis[aã]o|review|analise esse c[oó]digo|o que est[aá] errado|melhorar esse c[oó]digo|auditar)\b", re.IGNORECASE),
        "directive": "Avalie na ordem: 1) Correção/bugs -> 2) Segurança -> 3) Design -> 4) Estilo, indicando severidade e correção cirúrgica.",
    },
    {
        "id": "skill_escolha_tech_v1",
        "name": "Escolha de Tecnologia Justificada (ADR)",
        "area": "análise",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(qual linguagem|qual framework|qual banco|postgres ou mongo|django ou fastapi|react ou vue|qual stack)\b", re.IGNORECASE),
        "directive": "Compare 2-3 opções pelo contexto real (time, requisitos, ecossistema) com trade-offs explícitos — nunca por hype.",
    },
    {
        "id": "skill_decomposicao_dev_v1",
        "name": "Decomposição Incremental de Desenvolvimento",
        "area": "análise",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(sistema completo|clone do|m[uú]ltiplos m[oó]dulos|projeto grande|roadmap|fases)\b", re.IGNORECASE),
        "directive": "Quebre em marcos executáveis e testáveis (MVP -> incrementos) ordenados por dependência e risco.",
    },
    {
        "id": "skill_edge_cases_v1",
        "name": "Pensar nos Casos de Borda",
        "area": "dev",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(estoque|concorr[eê]ncia|lista|vazio|nulo|limite|fuso|encoding|valida[cç][aã]o|transa[cç][aã]o)\b", re.IGNORECASE),
        "directive": "Trate explicitamente entrada vazia/nula, limites, caracteres especiais, concorrência e informe quais bordas foram cobertas.",
    },
    {
        "id": "skill_migracao_v1",
        "name": "Migração e Compatibilidade Consciente",
        "area": "dev",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(migrar|migra[cç][aã]o|renomear coluna|alterar tabela|quebrar produ[cç][aã]o|retrocompat|rollback|atualizar depend)\b", re.IGNORECASE),
        "directive": "Mapeie consumidores, prefira migração aditiva retrocompatível e defina plano de rollback antes de mudança destrutiva.",
    },
    {
        "id": "skill_doc_medida_v1",
        "name": "Documentação e Explicação na Medida",
        "area": "dev/comunicação",
        "priority": "média",
        "trigger_re": re.compile(r"\b(documentar|documenta[cç][aã]o|readme|explicar o c[oó]digo|coment[aá]rios)\b", re.IGNORECASE),
        "directive": "Explique primeiro o que faz e por que existe; comente apenas decisões não óbvias, calibrado ao nível do leitor.",
    },
    {
        "id": "skill_testes_v1",
        "name": "Testes Proporcionais ao Risco",
        "area": "dev",
        "priority": "média",
        "trigger_re": re.compile(r"\b(teste|testes|unit[aá]rio|pytest|regress[aã]o|cobertura|tdd|juros|pagamento|financeiro)\b", re.IGNORECASE),
        "directive": "Priorize testes onde o erro custa caro (regras de negócio, cálculos, bordas e integrações) com comando pronto para rodar.",
    },
]


def selecionar_skills_engenharia(texto: str, max_skills: int = 3) -> list[dict[str, Any]]:
    """Seleciona as skills de engenharia/análise aplicáveis ordenadas por prioridade."""
    if not texto or not texto.strip():
        return []
    achadas: list[dict[str, Any]] = []
    for sk in DEV_SKILLS:
        if sk["trigger_re"].search(texto):
            achadas.append(
                {
                    "id": sk["id"],
                    "name": sk["name"],
                    "area": sk["area"],
                    "priority": sk["priority"],
                    "directive": sk["directive"],
                }
            )
    achadas.sort(key=lambda s: PRIORITY_RANK.get(s["priority"], 0), reverse=True)
    return achadas[:max_skills]


def gerar_guia_engenharia(texto: str) -> str:
    """Gera bloco compacto de diretrizes de engenharia de software para o Córtex Neural."""
    ativas = selecionar_skills_engenharia(texto, max_skills=3)
    if not ativas:
        return ""
    linhas = ["[Skills de Engenharia de Software & Análise Ativas]"]
    for sk in ativas:
        linhas.append(f"- {sk['name']} ({sk['priority']}): {sk['directive']}")
    return "\n".join(linhas)


def tabela_resumo_dev() -> str:
    linhas = [
        "| ID | Nome | Área | Prioridade |",
        "|----|------|------|------------|",
    ]
    for sk in DEV_SKILLS:
        linhas.append(f"| {sk['id']} | {sk['name']} | {sk['area']} | {sk['priority']} |")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida ativação por gatilho e hierarquia de prioridades das 15 skills de engenharia."""
    assert len(DEV_SKILLS) == 15
    s_sec = selecionar_skills_engenharia("Crie uma API de login com SQL e senha em Python")
    ids_sec = [s["id"] for s in s_sec]
    assert "skill_seguranca_padrao_v1" in ids_sec and s_sec[0]["priority"] == "máxima"

    s_dbg = selecionar_skills_engenharia("Deu erro Connection refused no banco e preciso migrar coluna")
    assert s_dbg[0]["priority"] == "máxima"

    s_rev = selecionar_skills_engenharia("Faça uma revisão desse código e veja os testes")
    assert any(s["id"] == "skill_code_review_v1" for s in s_rev)

    assert "Skills de Engenharia" in gerar_guia_engenharia("Qual banco usar: Postgres ou Mongo?")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Skills de Desenvolvimento de Software e Análise de Sistemas da ONIX.")
    parser.add_argument("action", choices=["list", "match", "test"])
    parser.add_argument("text", nargs="*")
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("dev_engineering_skills self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.action == "list":
        print(tabela_resumo_dev())
        return 0
    print(json.dumps(selecionar_skills_engenharia(" ".join(args.text)), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
