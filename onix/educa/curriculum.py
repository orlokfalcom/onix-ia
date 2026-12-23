"""ONIX CURRICULUM INTELLIGENCE — 7 Níveis, 12 Áreas Expansíveis e Alinhamento Regulatório Real."""

from __future__ import annotations

from typing import Any

EDUCATION_LEVELS: dict[str, dict[str, Any]] = {
    "educacao_infantil": {
        "label": "Educação Infantil",
        "sublevels": ["Bebês (0-1a6m)", "Crianças bem pequenas (1a7m-3a11m)", "Crianças pequenas (4a-5a11m)"],
        "normative_reference": "BNCC — Educação Infantil (MEC, 2018) e LDB Lei nº 9.394/1996",
        "mandatory_framework": "Direitos de Aprendizagem (Conviver, Brincar, Participar, Explorar, Expressar, Conhecer-se) e 5 Campos de Experiências.",
        "recommended_depth": 1,
    },
    "fundamental_iniciais": {
        "label": "Ensino Fundamental — Anos Iniciais (1º ao 5º ano)",
        "sublevels": ["1º ano", "2º ano", "3º ano", "4º ano", "5º ano"],
        "normative_reference": "BNCC — Ensino Fundamental Anos Iniciais (MEC, 2018), Complemento de Computação (CNE/CEB nº 1/2022) e LDB",
        "mandatory_framework": "Alfabetização, letramento, resolução de problemas e pensamento computacional progressivo.",
        "recommended_depth": 2,
    },
    "fundamental_finais": {
        "label": "Ensino Fundamental — Anos Finais (6º ao 9º ano)",
        "sublevels": ["6º ano", "7º ano", "8º ano", "9º ano"],
        "normative_reference": "BNCC — Ensino Fundamental Anos Finais (MEC, 2018) e Complemento de Computação (CNE/CEB nº 1/2022)",
        "mandatory_framework": "Aprofundamento disciplinar, cultura digital, educação financeira e projetos interdisciplinares.",
        "recommended_depth": 3,
    },
    "ensino_medio": {
        "label": "Ensino Médio (1ª a 3ª série)",
        "sublevels": ["1ª série", "2ª série", "3ª série", "Preparatório ENEM/Vestibulares"],
        "normative_reference": "BNCC — Ensino Médio (MEC, 2018), Lei nº 14.945/2024 (Política Nacional do Ensino Médio) e Matriz de Referência ENEM/INEP",
        "mandatory_framework": "Formação Geral Básica (4 Áreas do Conhecimento) + Itinerários Formativos / Educação Profissional.",
        "recommended_depth": 4,
    },
    "educacao_profissional": {
        "label": "Educação Profissional e Tecnológica (Técnico / FIC)",
        "sublevels": ["FIC / Qualificação", "Aprendizagem", "Técnico Integrado", "Técnico Concomitante/Subsequente", "Especialização Técnica"],
        "normative_reference": "Catálogo Nacional de Cursos Técnicos (CNCT/MEC) e DCNs da Educação Profissional (CNE/CP nº 1/2021)",
        "mandatory_framework": "Alinhamento a perfil profissional de conclusão, competências técnicas e carga horária do CNCT.",
        "recommended_depth": 4,
    },
    "ensino_superior": {
        "label": "Ensino Superior (Graduação, Pós, Mestrado & Doutorado)",
        "sublevels": ["Tecnólogo", "Bacharelado", "Licenciatura", "Especialização/MBA", "Mestrado", "Doutorado", "Pós-doutorado"],
        "normative_reference": "Diretrizes Curriculares Nacionais (DCNs/CNE), PPC institucional e normas ABNT/integridade científica",
        "mandatory_framework": "Rigor teórico-metodológico, referências verificáveis e proibição absoluta de fabricação de resultados ou citações.",
        "recommended_depth": 5,
    },
    "corporativo": {
        "label": "Formação Profissional e Corporativa",
        "sublevels": ["Onboarding", "Capacitação Técnica", "Trilha de Liderança", "Certificação Preparatória", "Educação Continuada"],
        "normative_reference": "Referenciais de competências corporativas, boas práticas de mercado e normas ISO/LGPD aplicáveis",
        "mandatory_framework": "Foco em aplicação prática, estudo de casos reais, métricas de desempenho e transferência para o trabalho.",
        "recommended_depth": 4,
    },
}

KNOWLEDGE_AREAS: dict[str, dict[str, Any]] = {
    "linguagens": {"label": "Linguagens", "disciplines": ["Língua Portuguesa", "Literatura", "Redação", "Inglês", "Espanhol", "Artes", "Educação Física", "Cultura Digital"], "disclaimer": ""},
    "matematica_exatas": {"label": "Matemática e Ciências Exatas", "disciplines": ["Matemática", "Álgebra", "Geometria", "Cálculo", "Estatística", "Probabilidade", "Física", "Química"], "disclaimer": ""},
    "ciencias_natureza": {"label": "Ciências da Natureza", "disciplines": ["Biologia", "Ecologia", "Genética", "Microbiologia", "Astronomia", "Geologia", "Ciências Ambientais"], "disclaimer": ""},
    "ciencias_humanas": {"label": "Ciências Humanas", "disciplines": ["História", "Geografia", "Filosofia", "Sociologia", "Ciência Política", "Economia"], "disclaimer": ""},
    "tecnologia_computacao": {"label": "Tecnologia e Computação", "disciplines": ["Ciência da Computação", "Engenharia de Software", "Ciência de Dados", "IA", "Cibersegurança", "Redes", "Banco de Dados", "DevOps", "Robótica", "IoT"], "disclaimer": ""},
    "engenharias": {"label": "Engenharias", "disciplines": ["Civil", "Elétrica", "Eletrônica", "Mecânica", "Mecatrônica", "Produção", "Química", "Ambiental", "Software", "Energia"], "disclaimer": ""},
    "saude_biologicas": {"label": "Saúde e Ciências Biológicas", "disciplines": ["Medicina", "Enfermagem", "Farmácia", "Fisioterapia", "Nutrição", "Psicologia", "Saúde Coletiva"], "disclaimer": "Material de caráter estritamente educacional e científico; não substitui habilitação profissional nem protocolos clínicos."},
    "agrarias_ambientais": {"label": "Ciências Agrárias e Ambientais", "disciplines": ["Agronomia", "Veterinária", "Zootecnia", "Engenharia Florestal", "Agroecologia", "Geoprocessamento"], "disclaimer": ""},
    "gestao_negocios": {"label": "Gestão, Negócios e Administração", "disciplines": ["Administração", "Contabilidade", "Finanças", "Marketing", "RH", "Logística", "Empreendedorismo", "Governança"], "disclaimer": ""},
    "direito": {"label": "Direito e Ciências Jurídicas", "disciplines": ["Direito Constitucional", "Civil", "Penal", "Trabalhista", "Tributário", "Digital", "LGPD", "Propriedade Intelectual"], "disclaimer": "Material de caráter estritamente educacional; não constitui parecer jurídico profissional."},
    "arquitetura_design": {"label": "Arquitetura e Design", "disciplines": ["Arquitetura", "Urbanismo", "Design Gráfico", "Design de Produto", "Modelagem 3D", "BIM", "Ergonomia"], "disclaimer": ""},
    "educacao_docencia": {"label": "Educação e Formação Docente", "disciplines": ["Pedagogia", "Didática", "Psicologia da Educação", "Educação Inclusiva", "Avaliação", "Metodologias Ativas", "EaD"], "disclaimer": ""},
}


class OnixCurriculumIntelligence:
    """Alinha qualquer demanda educacional às normas oficiais sem inventar códigos BNCC."""

    def __init__(self) -> None:
        self.areas = dict(KNOWLEDGE_AREAS)

    def registrar_area(self, area_id: str, label: str, disciplines: list[str], disclaimer: str = "") -> None:
        self.areas[area_id] = {"label": label, "disciplines": list(disciplines), "disclaimer": disclaimer}

    def analisar_curriculo(
        self,
        *,
        topic: str,
        level: str = "ensino_medio",
        area: str = "tecnologia_computacao",
        discipline: str = "",
        regional_curriculum: str = "Referência Nacional (BNCC/DCN/CNCT)",
    ) -> dict[str, Any]:
        lvl_key = level if level in EDUCATION_LEVELS else "ensino_medio"
        area_key = area if area in self.areas else "tecnologia_computacao"
        lvl_info = EDUCATION_LEVELS[lvl_key]
        area_info = self.areas[area_key]
        disc = discipline.strip() or (area_info["disciplines"][0] if area_info["disciplines"] else area_info["label"])

        return {
            "level_id": lvl_key,
            "level_label": lvl_info["label"],
            "area_id": area_key,
            "area_label": area_info["label"],
            "discipline": disc,
            "topic": topic,
            "curriculum_version": "Referência vigente (verificação local sem códigos inventados)",
            "regional_adaptation": regional_curriculum,
            "official_sources": [lvl_info["normative_reference"]],
            "mandatory_requirements": [
                lvl_info["mandatory_framework"],
                f"Alinhamento disciplinar em {disc} com progressão pedagógica compatível com {lvl_info['label']}.",
            ],
            "pedagogical_recommendations": [
                "Vincular o código específico da habilidade no currículo estadual/municipal ou PPC institucional antes da aplicação oficial.",
                "Aplicar princípios do Desenho Universal para a Aprendizagem (DUA) com múltiplos meios de representação.",
            ],
            "learning_objectives": [
                f"Compreender os fundamentos conceituais e práticos de {topic} em {disc}.",
                f"Aplicar {topic} na resolução de situações-problema contextualizadas.",
                f"Avaliar criticamente resultados, evidências e limites relacionados a {topic}.",
            ],
            "bncc_code_policy": "NENHUM código BNCC foi inventado; valide o código alfanumérico exato no documento oficial da rede de ensino.",
            "professional_disclaimer": area_info.get("disclaimer", ""),
            "recommended_depth_level": lvl_info["recommended_depth"],
        }
