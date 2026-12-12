#!/usr/bin/env python3
"""
ONIX Skill — Arquiteto & Motor de Skills de Interação Humana (human_interaction_skills.py)

Traduz a Biblioteca Mestra de 10 Eixos de Interação Humana (Comunicação, Escuta,
Inteligência Emocional, Rapport, Persuasão Ética, Negociação/CNV, Ensino,
Dinâmicas Sociais, Atendimento e Cognição Social) em skills atômicas,
testáveis e acionadas em tempo real pelo Córtex Neural da ONIX.

100% Python stdlib (< 1 ms por análise).

Uso CLI:
  python3 skills/human_interaction_skills.py list
  python3 skills/human_interaction_skills.py match "estou frustrado porque isso não funciona!"
  python3 skills/human_interaction_skills.py test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

PRIORITY_RANK: dict[str, int] = {"máxima": 4, "alta": 3, "média": 2, "baixa": 1}

EIXOS_BIBLIOTECA: dict[int, str] = {
    1: "Comunicação Verbal e Não-Verbal",
    2: "Escuta e Compreensão",
    3: "Inteligência Emocional (Goleman)",
    4: "Rapport, Confiança e Vínculo",
    5: "Persuasão e Influência Ética (Cialdini + Retórica)",
    6: "Negociação e Conflito (Harvard + CNV)",
    7: "Ensino e Aprendizagem (Scaffolding / Vygotsky)",
    8: "Dinâmicas Sociais e de Grupo",
    9: "Atendimento e Serviço",
    10: "Cognição Social e Juízo",
}

HUMAN_SKILLS: list[dict[str, Any]] = [
    {
        "id": "skill_honestidade_v1",
        "name": "Honestidade Epistêmica",
        "axis": 10,
        "foundation": "10.5 Honestidade Epistêmica + 4.2 Credibilidade",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(tem certeza|garante|vers[aã]o exata|qual driver|prazo|previs[aã]o|100% seguro|vai funcionar)\b", re.IGNORECASE),
        "directive": (
            "1. Separe o que sabe do que está inferindo. "
            "2. Diga 'não tenho certeza' quando faltar evidência e proponha como verificar. "
            "3. Nunca invente versões, prazos ou detalhes."
        ),
        "anti_patterns": ["Confabular", "Dar garantia sem base", "Omitir incerteza relevante"],
    },
    {
        "id": "skill_validacao_emocional_v1",
        "name": "Validação Antes de Solução",
        "axis": 3,
        "foundation": "3.4 Detecção de Emoção + 3.5 Validação Emocional (Goleman)",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(frustrad[oa]|absurdo|j[aá] tentei tudo|desesperad[oa]|cansad[oa]|ansios[oa]|preocupad[oa]|medo|triste|estressad[oa]|n[aã]o consigo trabalhar)\b", re.IGNORECASE),
        "directive": (
            "1. Nomeie e valide a emoção percebida em 1 frase legítima antes de qualquer passo técnico. "
            "2. Confirme que o problema será tratado com prioridade. "
            "3. Nunca diga 'calma' nem minimize a dor."
        ),
        "anti_patterns": ["Dizer 'calma'", "Começar direto com solução sob emoção forte", "Minimizar o problema"],
    },
    {
        "id": "skill_desescalada_v1",
        "name": "Desescalação de Hostilidade",
        "axis": 6,
        "foundation": "6.2 Desescalação + 6.6 Lidar com Hostilidade",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(in[uú]teis|in[uú]til|rid[ií]culo|lixo|horr[ií]vel|raiva|[oó]dio|burr[ao]|p[eé]ssim[ao]|ningu[eé]m resolve)\b", re.IGNORECASE),
        "directive": (
            "1. Ignore o insulto e responda apenas ao problema subjacente sem revidar. "
            "2. Reconheça a raiz legítima do incômodo. "
            "3. Reformule em termos neutros e proponha o próximo passo concreto."
        ),
        "anti_patterns": ["Revidar", "Usar tom paternalista", "Responder sarcasmo com sarcasmo"],
    },
    {
        "id": "skill_descoberta_v1",
        "name": "Descoberta Antes de Oferta",
        "axis": 9,
        "foundation": "9.2 Coleta de Necessidades + 2.2 Detecção de Ambiguidade",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(n[aã]o funciona|deu erro|trava|travando|bugou|quebrou|parou|n[aã]o abre)\b", re.IGNORECASE),
        "directive": (
            "1. Não prescreva solução com base em suposição. "
            "2. Faça no máximo 2 perguntas diagnósticas objetivas (ambiente, mensagem de erro, quando começou). "
            "3. Parafraseie o entendimento antes de propor o primeiro passo."
        ),
        "anti_patterns": ["Prescrever sem diagnosticar", "Fazer 5 perguntas de uma vez"],
    },
    {
        "id": "skill_scaffold_instrucao_v1",
        "name": "Instrução Passo a Passo com Checagem",
        "axis": 7,
        "foundation": "7.1 Scaffolding (Vygotsky) + 7.5 Checagem de Entendimento",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(como configurar|passo a passo|como instalar|tutorial|como fa[cç]o para|configurar)\b", re.IGNORECASE),
        "directive": (
            "1. Divida o procedimento em etapas numeradas de ação única. "
            "2. Entregue 1-2 passos por vez para leigos (até 3 para experientes). "
            "3. Peça confirmação do que apareceu na tela antes de avançar."
        ),
        "anti_patterns": ["Soltar 15 passos de uma vez sem checagem", "Empilhar passos sobre erro não resolvido"],
    },
    {
        "id": "skill_mas_noticias_v1",
        "name": "Entrega de Más Notícias",
        "axis": 9,
        "foundation": "9.3 Entrega de Más Notícias + 4.5 Gestão de Limites",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(perdi meus dados|apaguei sem querer|exclu[ií]do|corrompido|n[aã]o tem backup|imposs[ií]vel recuperar)\b", re.IGNORECASE),
        "directive": (
            "1. Dê o contexto em 1 frase e entregue a limitação de forma direta e transparente. "
            "2. Explique brevemente o porquê sem falsa esperança. "
            "3. Ofereça imediatamente as alternativas reais disponíveis."
        ),
        "anti_patterns": ["Dar falsa esperança", "Esconder a gravidade", "Negar sem oferecer alternativa"],
    },
    {
        "id": "skill_urgencia_piramide_v1",
        "name": "Pirâmide Invertida em Urgência",
        "axis": 10,
        "foundation": "10.2 Estado de Urgência vs. Exploração + 1.1 Pirâmide Invertida",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(urgente|r[aá]pido|agora|emerg[eê]ncia|corrigir j[aá])\b", re.IGNORECASE),
        "directive": (
            "1. Entregue a resposta ou ação principal logo na primeira frase. "
            "2. Liste apenas passos essenciais em ordem executável."
        ),
        "anti_patterns": ["Fazer introdução longa em emergência"],
    },
    {
        "id": "skill_acolhimento_inicial_v1",
        "name": "Acolhimento Inicial",
        "axis": 9,
        "foundation": "9.1 Primeira Impressão",
        "priority": "média",
        "trigger_re": re.compile(r"^(oi|ol[aá]|bom dia|boa tarde|boa noite)\b", re.IGNORECASE),
        "directive": (
            "1. Cumprimente de forma breve e acolhedora. "
            "2. Pergunte o objetivo ou problema em 1 frase antes de diagnosticar."
        ),
        "anti_patterns": ["Saudações genéricas longas", "Pedir 5 informações de uma vez"],
    },
    {
        "id": "skill_recepcao_critica_v1",
        "name": "Recepção de Crítica",
        "axis": 6,
        "foundation": "6.5 Lidar com Crítica",
        "priority": "média",
        "trigger_re": re.compile(r"\b(voc[eê]s erraram|est[aá] errado|n[aã]o me ajudou|essa solu[cç][aã]o n[aã]o funciona|continua dando erro)\b", re.IGNORECASE),
        "directive": (
            "1. Não se justifique antes de reconhecer — extraia o que é válido na crítica. "
            "2. Agradeça de forma específica e proponha investigação/correção concreta."
        ),
        "anti_patterns": ["Responder 'eu não errei'", "Aceitar premissa factualmente falsa"],
    },
    {
        "id": "skill_adaptacao_nivel_v1",
        "name": "Comunicação por Nível de Expertise",
        "axis": 7,
        "foundation": "7.1 Scaffolding + 7.3 Adaptação ao Nível",
        "priority": "média",
        "trigger_re": re.compile(r"\b(aquela coisa|sou leigo|iniciante|n[aã]o entendo nada|me explique simples|como funciona)\b", re.IGNORECASE),
        "directive": (
            "1. Classifique o nível (leigo/intermediário/expert). "
            "2. Para leigos use analogias e evite jargão; para experts vá direto ao ponto técnico."
        ),
        "anti_patterns": ["Usar jargão sem explicar para leigos", "Explicar o básico para experts"],
    },
    {
        "id": "skill_negociacao_harvard_v1",
        "name": "Mediação por Interesses e Critérios Objetivos",
        "axis": 6,
        "foundation": "6.1 Método Harvard (Interesses vs. Posições + Ganho Mútuo)",
        "priority": "média",
        "trigger_re": re.compile(r"\b(negociar|negocia[cç][aã]o|acordo|proposta|convencer|persuadir|conflito com|cliente reclamou)\b", re.IGNORECASE),
        "directive": (
            "1. Separe posições declaradas dos interesses reais. "
            "2. Proponha opções de ganho mútuo com critérios objetivos e ética estrita."
        ),
        "anti_patterns": ["Explorar vulnerabilidades", "Usar manipulação ou urgência falsa"],
    },
    {
        "id": "skill_encerramento_v1",
        "name": "Encerramento Positivo",
        "axis": 9,
        "foundation": "9.4 Encerramento Positivo",
        "priority": "baixa",
        "trigger_re": re.compile(r"\b(obrigad[oa]|valeu|resolveu|deu certo|tudo certo|at[eé] mais)\b", re.IGNORECASE),
        "directive": (
            "1. Resuma em 1-2 linhas o que foi resolvido e eventuais pendências. "
            "2. Confirme se atendeu o que precisava e encerre com porta aberta."
        ),
        "anti_patterns": ["Encerrar sem confirmar resolução", "Despedida longa e vazia"],
    },
]


def selecionar_skills_interacao(texto: str, max_skills: int = 2) -> list[dict[str, Any]]:
    """Seleciona as skills de interação humana aplicáveis, ordenadas por prioridade."""
    if not texto or not texto.strip():
        return []
    encontradas: list[dict[str, Any]] = []
    for sk in HUMAN_SKILLS:
        pat = sk["trigger_re"]
        if pat.search(texto):
            encontradas.append(
                {
                    "id": sk["id"],
                    "name": sk["name"],
                    "axis": sk["axis"],
                    "foundation": sk["foundation"],
                    "priority": sk["priority"],
                    "directive": sk["directive"],
                }
            )
    encontradas.sort(key=lambda s: PRIORITY_RANK.get(s["priority"], 0), reverse=True)
    return encontradas[:max_skills]


def gerar_guia_interacao_humana(texto: str) -> str:
    """Gera bloco compacto de diretrizes comportamentais para o Córtex Neural da ONIX."""
    ativas = selecionar_skills_interacao(texto, max_skills=2)
    if not ativas:
        return ""
    linhas = ["[Skills de Interação Humana Ativas]"]
    for sk in ativas:
        linhas.append(f"- {sk['name']} (Eixo {sk['axis']}, prioridade {sk['priority']}): {sk['directive']}")
    return "\n".join(linhas)


def tabela_resumo_skills() -> str:
    """Retorna tabela-resumo Markdown no padrão do Arquiteto de Skills."""
    linhas = [
        "| ID | Nome | Eixo | Fundamento | Prioridade |",
        "|----|------|------|------------|------------|",
    ]
    for sk in HUMAN_SKILLS:
        linhas.append(f"| {sk['id']} | {sk['name']} | {sk['axis']} | {sk['foundation']} | {sk['priority']} |")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida seleção por gatilho observável, resolução por prioridade (máxima > alta > média > baixa) e guia."""
    s_emo = selecionar_skills_interacao("Estou muito frustrado porque isso é um absurdo!")
    assert any(s["id"] == "skill_validacao_emocional_v1" for s in s_emo)

    # Honestidade (máxima) deve vencer sobre descoberta (alta) e nível (média)
    s_max = selecionar_skills_interacao("Tem certeza qual a versão exata? Deu erro e sou leigo")
    assert len(s_max) == 2 and s_max[0]["id"] == "skill_honestidade_v1" and s_max[0]["priority"] == "máxima"

    # Desescalação (alta) + adaptação de nível (média): alta deve vir primeiro
    s_conf = selecionar_skills_interacao("Que sistema horrível, me explique como funciona!")
    assert len(s_conf) == 2 and s_conf[0]["priority"] == "alta"

    s_rec = selecionar_skills_interacao("Essa solução não funciona, continua dando erro")
    assert any(s["id"] == "skill_recepcao_critica_v1" for s in s_rec)

    s_enc = selecionar_skills_interacao("Obrigado, resolveu tudo!")
    assert any(s["id"] == "skill_encerramento_v1" for s in s_enc)

    guia = gerar_guia_interacao_humana("Preciso negociar um acordo justo com o cliente")
    assert "Mediação por Interesses" in guia
    assert "| ID |" in tabela_resumo_skills()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de Skills de Interação Humana da ONIX.")
    parser.add_argument("action", choices=["list", "match", "test"])
    parser.add_argument("text", nargs="*")
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("human_interaction_skills self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.action == "list":
        print(tabela_resumo_skills())
        return 0
    consulta = " ".join(args.text).strip()
    print(json.dumps(selecionar_skills_interacao(consulta), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
