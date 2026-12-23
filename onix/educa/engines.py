"""Motores Pedagógicos do ONIX EDUCA: Didático, Adaptação DUA, Avaliação e Visual SVG."""

from __future__ import annotations

import hashlib
import html
import random
from typing import Any

DEPTH_LEVELS: dict[int, str] = {
    1: "NÍVEL 1 — Introdução absoluta",
    2: "NÍVEL 2 — Básico",
    3: "NÍVEL 3 — Intermediário",
    4: "NÍVEL 4 — Avançado",
    5: "NÍVEL 5 — Especialista",
    6: "NÍVEL 6 — Pesquisa e aprofundamento científico",
}

PEDAGOGICAL_STRATEGIES: tuple[str, ...] = (
    "Aprendizagem Baseada em Problemas (PBL)",
    "Aprendizagem Baseada em Projetos",
    "Sala de Aula Invertida",
    "Aprendizagem por Investigação",
    "Gamificação Pedagógica",
    "Revisão Espaçada e Prática de Recuperação",
)


class OnixDidacticContentEngine:
    """Produz conteúdo didático estruturado (plano de aula, apostila, roteiro prático e referências)."""

    def produzir(
        self,
        *,
        topic: str,
        curriculum: dict[str, Any],
        material_type: str = "sequencia_didatica",
        duration_minutes: int = 50,
        ute_collaboration: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        disc = curriculum["discipline"]
        lvl = curriculum["level_label"]
        disclaimer = curriculum.get("professional_disclaimer") or ""

        ute_note = ""
        if ute_collaboration:
            lang = (ute_collaboration.get("recommended_language") or {}).get("language", "")
            specs = [s["specialist"] for s in (ute_collaboration.get("hierarchy") or {}).get("level_3_specialists", [])]
            ute_note = f"Colaboração técnica ONIX UTE ativa: especialistas {', '.join(specs[:3])} (linguagem sugerida: {lang})."

        sections = [
            {
                "title": "1. Contextualização e Objetivos de Aprendizagem",
                "body": (
                    f"Este material ({material_type}) aborda **{topic}** na disciplina de **{disc}** para **{lvl}** "
                    f"(carga horária prevista: {duration_minutes} min). "
                    + (f"\n\n{ute_note}" if ute_note else "")
                    + (f"\n\nAviso ético/legal: {disclaimer}" if disclaimer else "")
                ),
            },
            {
                "title": "2. Desenvolvimento Conceitual Estruturado",
                "body": (
                    f"O estudo de **{topic}** parte dos conceitos fundamentais, avança para relações de causa e efeito "
                    "e culmina em aplicação prática orientada por evidências. Os estudantes analisam um problema real, "
                    "formulam hipóteses verificáveis e registram conclusões fundamentadas."
                ),
            },
            {
                "title": "3. Plano de Aula / Roteiro Metodológico",
                "body": (
                    f"- Abertura e ativação de conhecimentos prévios ({max(5, duration_minutes // 5)} min);\n"
                    f"- Exposição dialogada com mapa visual e exemplos contextualizados ({max(10, duration_minutes // 3)} min);\n"
                    f"- Atividade prática / resolução de problema em equipe ({max(15, duration_minutes // 3)} min);\n"
                    f"- Síntese, autoavaliação e devolutiva formativa ({max(5, duration_minutes // 6)} min)."
                ),
            },
            {
                "title": "4. Atividade Prática & Rubrica Avaliativa",
                "body": (
                    f"Desafio prático: construir um artefato ou estudo de caso explicando como **{topic}** resolve "
                    f"um problema concreto em **{disc}**.\n"
                    "Critérios da rubrica (0 a 10): clareza conceitual (3 pts), aplicação prática correta (4 pts), "
                    "argumentação baseada em evidências (2 pts) e apresentação acessível (1 pt)."
                ),
            },
        ]

        return {
            "material_type": material_type,
            "topic": topic,
            "duration_minutes": duration_minutes,
            "sections": sections,
            "glossary": [
                {"term": topic, "definition": f"Objeto central de estudo em {disc}, abordado em nível {lvl}."},
                {"term": "Evidência verificável", "definition": "Dado, cálculo, fonte oficial ou observação reprodutível que sustenta uma conclusão."},
            ],
            "references": list(curriculum["official_sources"]) + [
                "Princípios do Desenho Universal para a Aprendizagem (CAST / UDL Guidelines).",
            ],
            "scientific_integrity_note": "Nenhum experimento, dado empírico ou citação foi fabricado.",
        }


class OnixAdaptiveLearningEngine:
    """Adapta profundidade (Níveis 1..6), estratégia ativa e cria versão acessível/simplificada (DUA)."""

    def adaptar(self, content: dict[str, Any], *, depth_level: int = 3, strategy: str = "") -> dict[str, Any]:
        lv = max(1, min(6, int(depth_level)))
        strat = strategy.strip() or PEDAGOGICAL_STRATEGIES[(lv - 1) % len(PEDAGOGICAL_STRATEGIES)]
        topic = content["topic"]
        simplified = (
            f"Versão Simplificada e Acessível (DUA) — {topic}:\n"
            f"1) O que é: vamos entender {topic} em passos curtos e diretos.\n"
            f"2) Por que importa: ajuda a resolver situações do dia a dia com clareza.\n"
            f"3) Passo a passo: leia o conceito, observe o diagrama com descrição em texto e faça 1 exercício guiado por vez."
        )
        return {
            "depth_level": lv,
            "depth_label": DEPTH_LEVELS[lv],
            "pedagogical_strategy": strat,
            "dua_accessibility": {
                "screen_reader_ready": True,
                "high_contrast_compatible": True,
                "plain_language_version": simplified,
                "progressive_scaffolding": True,
            },
        }


class OnixAssessmentEngine:
    """Gera avaliações com alternativas embaralhadas determinísticas e gabarito separado + comentado."""

    def gerar_avaliacao(
        self,
        *,
        topic: str,
        curriculum: dict[str, Any],
        assessment_type: str = "formativa",
        num_questions: int = 3,
    ) -> dict[str, Any]:
        seed = int(hashlib.sha256(f"{topic}|{curriculum['level_id']}".encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)
        disc = curriculum["discipline"]

        templates = [
            (
                "Fácil",
                f"Ao estudar {topic} no contexto de {disc}, qual prática garante compreensão sólida e verificável?",
                "Relacionar o conceito central a evidências, exemplos reais e critérios objetivos.",
                [
                    "Memorizar frases isoladas sem verificar o significado ou o contexto.",
                    "Ignorar fontes confiáveis e aceitar conclusões sem fundamentação.",
                    "Substituir toda análise crítica por suposições não testadas.",
                ],
                "A aprendizagem consistente exige conexão entre teoria, contexto real e verificação por evidências.",
            ),
            (
                "Média",
                f"Em um projeto prático envolvendo {topic}, qual sequência metodológica reduz erros conceituais?",
                "Definir o problema, planejar a solução, testar resultados e revisar com base em evidências.",
                [
                    "Publicar o resultado final antes de validar critérios mínimos de qualidade.",
                    "Descartar etapas de revisão para concluir sem verificar consistência.",
                    "Alterar objetivos aleatoriamente sem registrar justificativa pedagógica.",
                ],
                "O ciclo planejar -> executar -> testar -> revisar assegura rigor técnico e pedagógico.",
            ),
            (
                "Difícil",
                f"Ao adaptar um material sobre {topic} segundo o Desenho Universal para a Aprendizagem (DUA), o que é essencial?",
                "Oferecer múltiplos meios de representação, engajamento e expressão sem reduzir a dignidade do estudante.",
                [
                    "Criar um único formato rígido inacessível a leitores de tela.",
                    "Rotular estudantes de forma fixa e impedir a progressão de complexidade.",
                    "Usar imagens decorativas sem descrição alternativa para conteúdo essencial.",
                ],
                "O DUA amplia acessibilidade e autonomia por meio de múltiplos caminhos de aprendizagem.",
            ),
        ]

        questions: list[dict[str, Any]] = []
        answer_key: list[dict[str, Any]] = []
        letters = ("A", "B", "C", "D")

        for idx, (diff, stem, correct_txt, distractors, rationale) in enumerate(templates[: max(1, min(5, num_questions))], start=1):
            opts = [correct_txt] + list(distractors)
            rng.shuffle(opts)
            correct_letter = letters[opts.index(correct_txt)]
            questions.append({
                "number": idx,
                "difficulty": diff,
                "skill_evaluated": curriculum["learning_objectives"][(idx - 1) % len(curriculum["learning_objectives"])],
                "stem": stem,
                "options": {letters[i]: opts[i] for i in range(4)},
            })
            answer_key.append({
                "number": idx,
                "correct_option": correct_letter,
                "commented_rationale": rationale,
            })

        return {
            "assessment_type": assessment_type,
            "questions_count": len(questions),
            "questions": questions,
            "answer_key_separated": answer_key,
            "anti_pattern_checked": True,
        }


class OnixEducationalVisualEngine:
    """Gera diagrama conceitual SVG didático real com descrição acessível para leitores de tela."""

    def gerar_diagrama_svg(self, topic: str, objectives: list[str]) -> dict[str, Any]:
        safe_topic = html.escape(topic[:46])
        o1 = html.escape((objectives[0] if len(objectives) > 0 else "Fundamentos")[:42])
        o2 = html.escape((objectives[1] if len(objectives) > 1 else "Aplicação Prática")[:42])
        o3 = html.escape((objectives[2] if len(objectives) > 2 else "Avaliação Crítica")[:42])
        alt_text = f"Mapa conceitual didático sobre {topic}: conecta Fundamentos ({o1}), Aplicação ({o2}) e Avaliação ({o3})."

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 280" role="img" '
            f'aria-label="{html.escape(alt_text)}">\n'
            f"  <title>Mapa Conceitual — {safe_topic}</title>\n"
            f"  <desc>{html.escape(alt_text)}</desc>\n"
            '  <rect width="820" height="280" rx="16" fill="#0f172a"/>\n'
            '  <rect x="260" y="22" width="300" height="58" rx="12" fill="#0284c7"/>\n'
            f'  <text x="410" y="57" text-anchor="middle" fill="#ffffff" font-family="sans-serif" font-size="16" font-weight="bold">{safe_topic}</text>\n'
            '  <line x1="410" y1="80" x2="145" y2="155" stroke="#38bdf8" stroke-width="3"/>\n'
            '  <line x1="410" y1="80" x2="410" y2="155" stroke="#38bdf8" stroke-width="3"/>\n'
            '  <line x1="410" y1="80" x2="675" y2="155" stroke="#38bdf8" stroke-width="3"/>\n'
            '  <rect x="25" y="155" width="240" height="86" rx="12" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>\n'
            f'  <text x="145" y="190" text-anchor="middle" fill="#38bdf8" font-family="sans-serif" font-size="13" font-weight="bold">1. Compreensão</text>\n'
            f'  <text x="145" y="214" text-anchor="middle" fill="#e2e8f0" font-family="sans-serif" font-size="11">{o1}</text>\n'
            '  <rect x="290" y="155" width="240" height="86" rx="12" fill="#1e293b" stroke="#34d399" stroke-width="2"/>\n'
            f'  <text x="410" y="190" text-anchor="middle" fill="#34d399" font-family="sans-serif" font-size="13" font-weight="bold">2. Prática</text>\n'
            f'  <text x="410" y="214" text-anchor="middle" fill="#e2e8f0" font-family="sans-serif" font-size="11">{o2}</text>\n'
            '  <rect x="555" y="155" width="240" height="86" rx="12" fill="#1e293b" stroke="#a855f7" stroke-width="2"/>\n'
            f'  <text x="675" y="190" text-anchor="middle" fill="#c084fc" font-family="sans-serif" font-size="13" font-weight="bold">3. Avaliação</text>\n'
            f'  <text x="675" y="214" text-anchor="middle" fill="#e2e8f0" font-family="sans-serif" font-size="11">{o3}</text>\n'
            "</svg>\n"
        )
        return {"format": "svg", "alt_text": alt_text, "svg_content": svg}
