#!/usr/bin/env python3
"""
ONIX Skill — 8 Pilares de Desenvolvimento Cognitivo & Inteligência (cognitive_growth_pillars.py)

Incorpora e operacionaliza no cérebro da ONIX os 8 pilares de expansão cognitiva:
  1. Leitura regular e variada (vocabulário, repertório e modelos mentais)
  2. Escrita ativa / à mão (consolidação de memória e organização do pensamento)
  3. Lógica e matemática (análise de cenários, abstração e decisão)
  4. Aprendizado de novos idiomas (atenção executiva, flexibilidade cognitiva e memória)
  5. Pensamento crítico e filosofia (avaliação de premissas e argumentos)
  6. História e atualidades (causas, consequências e padrões sociais)
  7. Jogos de estratégia e lógica (xadrez, planejamento tático e foco sustentado)
  8. Artes e música (coordenação, criatividade e percepção multissensorial)

Uso CLI:
  python onix/skills/cognitive_growth_pillars.py --learn
  python onix/skills/cognitive_growth_pillars.py --plan
  python onix/skills/cognitive_growth_pillars.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SKILLS_DIR = Path(__file__).resolve().parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

PILARES_COGNITIVOS: list[dict[str, Any]] = [
    {
        "id": "pilar_01_leitura",
        "title": "Leitura regular e variada",
        "wiki_topics": ["Leitura", "Literatura"],
        "summary": (
            "Ler com regularidade e variedade — misturando livros, notícias, ciência e textos "
            "progressivamente mais desafiadores — amplia vocabulário, compreensão leitora, "
            "empatia cognitiva e repertório de modelos mentais para resolver problemas complexos."
        ),
        "daily_habit": "20 a 30 minutos alternando não-ficção, ciência/história e literatura.",
        "cognitive_gain": "Vocabulário, abstração verbal e conexão interdisciplinar.",
    },
    {
        "id": "pilar_02_escrita",
        "title": "Escrita à mão e síntese ativa",
        "wiki_topics": ["Escrita", "Memória"],
        "summary": (
            "Escrever à mão anotações, resumos e o que foi aprendido no dia ativa circuitos "
            "motores e semânticos simultaneamente, exigindo reformulação própria (efeito geração), "
            "o que fixa o conteúdo e organiza o pensamento com mais clareza do que copiar passivamente."
        ),
        "daily_habit": "Anotar à mão 3 aprendizados-chave e 1 dúvida ao fim do dia (técnica Feynman).",
        "cognitive_gain": "Retenção de longo prazo, clareza estrutural e metacognição.",
    },
    {
        "id": "pilar_03_logica_matematica",
        "title": "Lógica e matemática aplicada",
        "wiki_topics": ["Lógica", "Matemática"],
        "summary": (
            "Resolver problemas de lógica, probabilidade, estatística e matemática treina o "
            "córtex frontoparietal (System 2) para decompor variáveis, identificar padrões, "
            "evitar vieses cognitivos e tomar decisões fundamentadas sob incerteza."
        ),
        "daily_habit": "Resolver 2 a 3 problemas de raciocínio lógico, sequências ou probabilidade.",
        "cognitive_gain": "Raciocínio dedutivo/indutivo, precisão analítica e tomada de decisão.",
    },
    {
        "id": "pilar_04_novo_idioma",
        "title": "Aprendizado de um novo idioma",
        "wiki_topics": ["Poliglotismo", "Linguística"],
        "summary": (
            "Aprender outra língua fortalece a atenção seletiva, a memória de trabalho e a "
            "flexibilidade cognitiva, pois obriga o cérebro a alternar sistemas gramaticais, "
            "fonéticos e estruturas culturais de pensamento."
        ),
        "daily_habit": "15 minutos diários de vocabulário contextual + escuta ativa + produção de frases.",
        "cognitive_gain": "Controle executivo, reserva cognitiva e neuroplasticidade.",
    },
    {
        "id": "pilar_05_pensamento_critico",
        "title": "Pensamento crítico e filosofia",
        "wiki_topics": ["Pensamento crítico", "Filosofia"],
        "summary": (
            "Questionar premissas implícitas, avaliar evidências, detectar falácias e entender "
            "como argumentos e ideias se formam evita respostas prontas, manipulações e conclusões "
            "precipitadas."
        ),
        "daily_habit": "Testar 1 afirmação importante do dia: qual a evidência, a premissa e o contra-argumento?",
        "cognitive_gain": "Autonomia intelectual, calibração de confiança e imunidade a falácias.",
    },
    {
        "id": "pilar_06_historia_atualidades",
        "title": "História e atualidades",
        "wiki_topics": ["História", "Geopolítica"],
        "summary": (
            "Estudar o contexto histórico em conjunto com acontecimentos atuais revela causas, "
            "consequências de segunda ordem, ciclos econômicos e padrões sociais recorrentes."
        ),
        "daily_habit": "Conectar 1 notícia atual a seu antecedente histórico e impacto de longo prazo.",
        "cognitive_gain": "Visão sistêmica, contexto macro e previsão de consequências.",
    },
    {
        "id": "pilar_07_jogos_estrategia",
        "title": "Jogos de estratégia e lógica",
        "wiki_topics": ["Xadrez", "Teoria dos jogos"],
        "summary": (
            "Xadrez, jogos de tabuleiro, palavras cruzadas e quebra-cabeças lógicos exercitam "
            "planejamento antecipado (árvore de decisão), cálculo de variantes, memória espacial "
            "e foco sustentado."
        ),
        "daily_habit": "1 partida de xadrez rápido ou 10 minutos de puzzles táticos/lógicos.",
        "cognitive_gain": "Planejamento estratégico, antecipação e foco profundo.",
    },
    {
        "id": "pilar_08_artes_musica",
        "title": "Artes e música",
        "wiki_topics": ["Teoria musical", "Arte"],
        "summary": (
            "Tocar um instrumento, desenhar ou pintar integra ambos os hemisférios cerebrais "
            "(corpo caloso), desenvolvendo coordenação motora fina, criatividade, reconhecimento "
            "de padrões estéticos/rítmicos e novas formas de percepção."
        ),
        "daily_habit": "15 minutos de prática musical, desenho ou criação visual livre.",
        "cognitive_gain": "Criatividade divergente, coordenação e integração inter-hemisférica.",
    },
]


def obter_pilares_inteligencia() -> list[dict[str, Any]]:
    """Retorna os 8 pilares estruturados de desenvolvimento cognitivo."""
    return list(PILARES_COGNITIVOS)


def gerar_plano_treino_mental(foco: str = "") -> str:
    """Gera um roteiro prático semanal combinando todos os 8 pilares de inteligência."""
    linhas = [
        "Plano ONIX de Expansão Cognitiva (8 Pilares de Inteligência)",
        f"Foco personalizado: {foco}" if foco else "Foco: Equilíbrio integral (Analítico + Criativo + Estratégico)",
        "",
    ]
    for idx, p in enumerate(PILARES_COGNITIVOS, start=1):
        linhas.append(f"{idx}. {p['title']}")
        linhas.append(f"   - Hábito diário: {p['daily_habit']}")
        linhas.append(f"   - Ganho neural: {p['cognitive_gain']}")
    return "\n".join(linhas)


def registrar_conhecimento_pilares(aprender_wikipedia: bool = True) -> dict[str, Any]:
    """
    Grava permanentemente os 8 pilares na base enciclopédica local (`wikipedia_knowledge.db`),
    na Memória Semântica (`semantic_memory.db`) e aprende os artigos correspondentes na Wikipedia.
    """
    salvos_locais = 0
    try:
        from wikipedia_learner import salvar_artigo_wiki, aprender_lote_wikipedia  # type: ignore[import-not-found]
        for p in PILARES_COGNITIVOS:
            ok = salvar_artigo_wiki(
                {
                    "title": p["title"],
                    "summary": f"{p['summary']} Hábito diário: {p['daily_habit']} Ganho cognitivo: {p['cognitive_gain']}",
                    "url": "onix://cognitive_growth_pillars/" + p["id"],
                    "lang": "pt",
                    "related": p["wiki_topics"],
                },
                domain="desenvolvimento_cognitivo",
            )
            if ok:
                salvos_locais += 1
        wiki_res = aprender_lote_wikipedia(limite=18, expandir_relacionados=True) if aprender_wikipedia else {"learned_now": 0}
    except Exception:
        wiki_res = {"learned_now": 0}

    try:
        from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
        sm = SemanticMemory(use_ollama=False)
        resumo_8 = "; ".join(f"{p['title']} ({p['cognitive_gain']})" for p in PILARES_COGNITIVOS)
        sm.adicionar(
            f"8 Pilares para aprender e expandir a inteligência: {resumo_8}",
            tags=["aprendizado", "inteligencia", "pilares_cognitivos", "habitos"],
        )
    except Exception:
        pass

    return {
        "pillars_registered": salvos_locais,
        "wiki_batch_learned": int(wiki_res.get("learned_now", 0)),
        "total_wiki_articles": int(wiki_res.get("total_articles", 0)),
    }


def self_test() -> bool:
    assert len(obter_pilares_inteligencia()) == 8
    plano = gerar_plano_treino_mental("foco e lógica")
    assert "Leitura regular" in plano and "Artes e música" in plano
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="8 Pilares de Desenvolvimento Cognitivo da ONIX.")
    parser.add_argument("--learn", action="store_true", help="Registra os 8 pilares e aprende artigos correlatos na Wikipedia.")
    parser.add_argument("--plan", action="store_true", help="Exibe plano prático de treino mental.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("cognitive_growth_pillars self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.learn:
        print(json.dumps(registrar_conhecimento_pilares(aprender_wikipedia=True), ensure_ascii=False, indent=2))
        return 0
    print(gerar_plano_treino_mental())
    return 0


if __name__ == "__main__":
    sys.exit(main())
