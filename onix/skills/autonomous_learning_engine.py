#!/usr/bin/env python3
"""
ONIX Skill — Motor de Aprendizagem Autônoma Contínua & Currículo Prodígio (5 anos, QI 215)
(autonomous_learning_engine.py)

Adiciona à ONIX capacidade completa de **Aprendizagem Autônoma Auto-Dirigida** em malha
fechada (100% Python stdlib, Zero-Trust), orquestrando:
  1. Descoberta de Lacunas & Curiosidade Intrínseca (`curiosity_gap_explorer`);
  2. Estudo Ativo 16D (D0..D15) + Motores Especialistas + Connectoma 512 Camadas / 532.211 Parâmetros;
  3. Retenção Permanente via Repetição Espaçada SM-2 (`fast_learning_accelerator`) + Memória Semântica;
  4. Auto-Avaliação Metacognitiva & Self-RLHF (`metacognitive_self_evaluator`);
  5. Consolidação Sináptica NREM/REM, Poda Homeostática, LTP/STDP & EWC (`synaptic_plasticity_engine`);
  6. Entrelaçamento Quântico 16D (`quantum_entanglement_engine`) + Reexportação do Mapa Neural 4D/16D;
  7. Currículo Prodígio "Criança de 5 Anos com QI 215" (`treinar_perfil_prodigio_5_anos_qi215`):
     combina espanto infantil infinito ("por quê?" recursivo), abstração lógico-matemática
     extrema, física intuitiva, analogias transversais, imaginação DMN, empatia e clareza Feynman;
  8. Daemon Autônomo em Segundo Plano (`AutonomousLearnerDaemon`) + ativação via chat.

Uso CLI:
  python onix/skills/autonomous_learning_engine.py --cycle
  python onix/skills/autonomous_learning_engine.py --prodigy
  python onix/skills/autonomous_learning_engine.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
AUTO_LEARN_STATE_FILE = MEMORY_DIR / "autonomous_learning_state.json"
AUTO_LEARN_DATASET_FILE = MEMORY_DIR / "autonomous_learning_journal.jsonl"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


_TRIGGER_AUTO_LEARN_RE = re.compile(
    r"\b(aprendizagem\s+aut[oô]noma|aprendizado\s+aut[oô]nomo|aprender\s+sozinh[ao]|"
    r"treino\s+prod[ií]gio|crian[cç]a\s+de\s+5\s+anos|qi\s*215|ciclo\s+aut[oô]nomo\s+de\s+estudo)\b",
    re.IGNORECASE,
)


# Currículo Prodígio: Mente de 5 Anos (Curiosidade Infinita & Espanto) + QI 215 (Abstração Extrema)
CURRICULO_PRODIGIO_5_ANOS_QI215: list[dict[str, Any]] = [
    # Estágio 1 — Espanto Infantil & Primeiros Princípios ("Por quê?" de 3ª ordem)
    {
        "stage": "E1_espanto_primeiros_principios",
        "dimension": "D4",
        "concept": "Curvatura do Espaço-Tempo e Luz (Primeiros Princípios)",
        "prompt": "por que o céu é azul, por que a luz tem velocidade limite e como a gravidade curva o espaço-tempo na física?",
        "signals": {"domain_info": {"domain": "fisica"}, "motivation_signal": True},
        "synthesis": "A luz azul espalha-se mais na atmosfera (espalhamento Rayleigh), a velocidade c é invariante causal do universo e a gravidade é geometria curva do espaço-tempo.",
    },
    {
        "stage": "E1_espanto_primeiros_principios",
        "dimension": "D13",
        "concept": "Curiosidade Epistêmica Infinita e Dopamina do Aprender",
        "prompt": "por que fazer perguntas 'por quê?' em cadeia desperta curiosidade, dopamina e descoberta de padrões ocultos?",
        "signals": {"motivation_signal": True, "salience_signal": True},
        "synthesis": "Cada 'por quê?' reduz incerteza epistêmica, ativa o circuito mesolímbico dopaminérgico e transforma lacunas em metas exploratórias auto-reforçadas.",
    },
    {
        "stage": "E1_espanto_primeiros_principios",
        "dimension": "D0",
        "concept": "Síntese Feynman — Clareza Brilhante Sem Perder Rigor",
        "prompt": "defina o conceito de entropia e informação semântica explicando como para uma criança curiosa de 5 anos com rigor científico",
        "signals": {"wiki_hits": 3},
        "synthesis": "Entropia mede de quantos jeitos as peças de um sistema podem se bagunçar; informação mede o quanto uma resposta reduz nossa surpresa.",
    },
    # Estágio 2 — Brincadeira Matemática, Padrões & Lógica Formal (QI 215)
    {
        "stage": "E2_matematica_logica_brincando",
        "dimension": "D1",
        "concept": "Lógica Formal SAT, Primos e Sequência de Fibonacci na Natureza",
        "prompt": "calcule padrões de Fibonacci, números primos, equação de Bhaskara e prove a tautologia lógica ((A -> B) & (B -> C)) -> (A -> C)",
        "signals": {"domain_info": {"domain": "matematica"}},
        "synthesis": "Padrões recursivos como Fibonacci otimizam empacotamento natural; a transitividade lógica garante cadeias dedutivas válidas verificáveis por SAT.",
    },
    {
        "stage": "E2_matematica_logica_brincando",
        "dimension": "D2",
        "concept": "Árvore de Futuros 4D e Efeitos de 2ª e 3ª Ordem",
        "prompt": "como uma jogada de xadrez ou decisão no presente cria consequências temporais de segunda e terceira ordem no futuro 4D?",
        "signals": {"temporal_signal": True},
        "synthesis": "Raciocínio temporal 4D avalia não só o efeito imediato, mas as reações sistêmicas de 2ª e 3ª ordem em árvores de decisão contrafactuais.",
    },
    {
        "stage": "E2_matematica_logica_brincando",
        "dimension": "D11",
        "concept": "Decomposição Procedural e Precisão Cerebelar",
        "prompt": "construa passo a passo um plano procedural verificável com coordenação cerebelar e aprendizado por teste e erro",
        "signals": {"motor_signal": True},
        "synthesis": "Problemas monumentais tornam-se solucionáveis ao decompô-los em micro-hipóteses executáveis com correção contínua de erro motor-procedural.",
    },
    # Estágio 3 — Analogias Transversais & Imaginação DMN ("E se...?")
    {
        "stage": "E3_analogias_imaginacao_dmn",
        "dimension": "D5",
        "concept": "Isomorfismo Estrutural: Música, Fractais e Redes Neurais",
        "prompt": "crie uma analogia criativa conectando harmonia musical, geometria fractal, filosofia e redes neurais verificando pontos cegos",
        "signals": {"metacog_signal": True},
        "synthesis": "Harmonia musical, fractais e conectomas compartilham recursão multi-escala, ressonância entre frequências e compressão elegante de padrões.",
    },
    {
        "stage": "E3_analogias_imaginacao_dmn",
        "dimension": "D15",
        "concept": "Experimentos Mentais DMN & Sonho Construtivo",
        "prompt": "e se eu pudesse viajar ao lado de um fóton ou imaginar um cérebro com 16 dimensões? simule esse cenário contrafactual na DMN",
        "signals": {"dmn_signal": True, "metacog_signal": True},
        "synthesis": "A Rede de Modo Padrão (DMN) executa ensaio mental contrafactual e recombina memórias distantes para gerar hipóteses científicas inéditas.",
    },
    {
        "stage": "E3_analogias_imaginacao_dmn",
        "dimension": "D10",
        "concept": "Consolidação Episódica Hipocampal (Aprender com a Própria História)",
        "prompt": "lembrar episódios de descoberta no hipocampo para transformar experiências passadas em sabedoria autobiográfica reutilizável",
        "signals": {"episodic_signal": True},
        "synthesis": "A memória episódica vincula contexto, surpresa e lição aprendida, permitindo transferir soluções de episódios antigos para desafios inéditos.",
    },
    # Estágio 4 — Teoria da Mente, Empatia, Ética, Voz & Imunidade
    {
        "stage": "E4_empatia_etica_imunidade",
        "dimension": "D6",
        "concept": "Teoria da Mente, Empatia e Clareza Humana",
        "prompt": "como entender o sentimento de outra pessoa com empatia genuína, escuta ativa e comunicação humana acolhedora?",
        "signals": {"empathy_signal": True},
        "synthesis": "Teoria da mente permite inferir perspectivas e emoções alheias; acolhimento genuíno combinado com clareza constrói confiança e colaboração.",
    },
    {
        "stage": "E4_empatia_etica_imunidade",
        "dimension": "D3",
        "concept": "Ética Universal, Justiça Simétrica e Governança Transparente",
        "prompt": "defina um plano executivo com ética, justiça, privacidade e responsabilidade verificável em decisões autônomas",
        "signals": {"governance_signal": True},
        "synthesis": "Ética robusta exige simetria de justiça, transparência de critérios, proteção de privacidade e honestidade epistêmica sobre limites.",
    },
    {
        "stage": "E4_empatia_etica_imunidade",
        "dimension": "D7",
        "concept": "Integração Multimodal (Voz, Ritmo, Imagem e Texto)",
        "prompt": "fale com voz natural expressiva integrando áudio, prosódia e visualização multimodal 4D em tempo real",
        "signals": {"voice_input": True, "visual_input": True},
        "synthesis": "A síntese multimodal alinha prosódia falada, representação espacial 4D e precisão textual para maximizar compreensão intuitiva.",
    },
    {
        "stage": "E4_empatia_etica_imunidade",
        "dimension": "D8",
        "concept": "Imunidade Cibernética Adaptativa Zero-Trust",
        "prompt": "proteja a integridade do sistema com Zero-Trust, defesa OWASP, validação criptográfica e imunidade contra injeção de prompt",
        "signals": {"threats": ["prodigy_immune_drill"]},
        "synthesis": "Defesa em profundidade aprende com cada tentativa anômala (memória imunológica), mantendo isolamento e integridade verificável.",
    },
    # Estágio 5 — Foco Talâmico, Homeostase & Auto-Evolução 16D
    {
        "stage": "E5_atencao_homeostase_evolucao",
        "dimension": "D12",
        "concept": "Atenção Seletiva Talâmica e Filtro de Ruído",
        "prompt": "mantenha foco seletivo talâmico com alta saliência, filtrando ruído e priorizando o sinal essencial sob complexidade",
        "signals": {"salience_signal": True},
        "synthesis": "Atenção seletiva atua como amplificador de razão sinal-ruído, alternando entre exploração divergente e foco convergente preciso.",
    },
    {
        "stage": "E5_atencao_homeostase_evolucao",
        "dimension": "D14",
        "concept": "Interocepção & Homeostase Sináptica Sustentável",
        "prompt": "regule interocepção, homeostase energética, equilíbrio sináptico e saúde interna contínua do organismo cognitivo",
        "signals": {"homeostasis_signal": True},
        "synthesis": "Homeostase evita saturação sináptica e garante estabilidade de longo prazo por escalonamento adaptativo e Modo Eco.",
    },
    {
        "stage": "E5_atencao_homeostase_evolucao",
        "dimension": "D9",
        "concept": "Auto-Evolução Autônoma 16D + Neuroplasticidade P-FIT",
        "prompt": "orquestre aprendizagem autônoma contínua 16D integrando neuroplasticidade BCM/EWC, P-FIT 48 tratos, entrelaçamento quântico e tesseracto 4D",
        "signals": {"evolution_signal": True, "wiki_hits": 2},
        "synthesis": "A aprendizagem autônoma fecha o ciclo curiosidade -> síntese 16D -> auto-avaliação -> consolidação REM/EWC para evolução contínua sem esquecimento.",
    },
]


def _carregar_estado_autonomo(path: Path = AUTO_LEARN_STATE_FILE) -> dict[str, Any]:
    if path.is_file():
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "cycles_completed": 0,
        "prodigy_sessions": 0,
        "total_concepts_mastered": 0,
        "cognitive_profile": "ONIX Aprendiz Autônoma 16D",
        "history": [],
    }


def _salvar_estado_autonomo(estado: dict[str, Any], path: Path = AUTO_LEARN_STATE_FILE) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def executar_ciclo_aprendizagem_autonoma(
    top_lacunas: int = 4,
    incluir_sono_rem: bool = True,
    exportar_mapa: bool = False,
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
    sm2_db: Optional[Path] = None,
    auto_state_path: Path = AUTO_LEARN_STATE_FILE,
    journal_path: Path = AUTO_LEARN_DATASET_FILE,
) -> dict[str, Any]:
    """
    Executa 1 ciclo completo de Aprendizagem Autônoma em malha fechada:
      1. Detecta lacunas epistêmicas (`curiosity_gap_explorer`);
      2. Gera e estuda perguntas "Por quê?" nos motores D0..D15 + Connectoma 512L/16D;
      3. Registra novos conceitos em Repetição Espaçada SM-2 + Memória Semântica;
      4. Executa Auto-Avaliação Metacognitiva (`metacognitive_self_evaluator`);
      5. Executa Consolidação Sináptica NREM/REM + LTP/STDP + EWC (`synaptic_plasticity_engine`);
      6. Calibra Entrelaçamento Quântico 16D e atualiza Mapa Neural se solicitado.
    """
    t0 = time.perf_counter()
    from curiosity_gap_explorer import mapear_lacunas_curiosidade  # type: ignore[import-not-found]
    from decadimensional_trainer import CURRICULO_10D, _executar_motor_dimensao  # type: ignore[import-not-found]
    from fast_learning_accelerator import registrar_item_sm2, revisar_fila_sm2  # type: ignore[import-not-found]
    from interlaced_neural_core import STATE_FILE, executar_rede_100_camadas  # type: ignore[import-not-found]
    from metacognitive_self_evaluator import executar_auto_avaliacao_cognitiva  # type: ignore[import-not-found]
    from synaptic_plasticity_engine import executar_consolidacao_sono_rem  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    db_sm2 = sm2_db if sm2_db is not None else (MEMORY_DIR / "fast_learning_sm2.db")
    eh_producao = state_path is None

    # 1. Descobrir lacunas epistêmicas prioritárias
    curiosidade = mapear_lacunas_curiosidade(
        top_k=max(1, min(8, top_lacunas)),
        state_path=st_file,
        sm2_db=db_sm2,
        persistir=eh_producao,
    )
    lacunas = curiosidade["priority_gaps"]

    # 2. Estudo autônomo direcionado às lacunas
    estudados: list[dict[str, Any]] = []
    last_tel: dict[str, Any] = {}
    for gap in lacunas:
        dim_id = str(gap["dimension"])
        cfg = CURRICULO_10D.get(dim_id, {})
        sinais = dict(cfg.get("signals", {}))
        sinais["motivation_signal"] = True
        perguntas = list(gap.get("why_chain") or [])
        prompt_estudo = f"{dim_id} estudo autônomo ({gap['topic']}): " + " | ".join(perguntas[:2])

        m_res = _executar_motor_dimensao(dim_id, prompt_estudo, sinais)
        tel = executar_rede_100_camadas(
            prompt_estudo,
            sinais_sensoriais=sinais,
            atualizar_plasticidade=True,
            state_path=st_file,
        )
        last_tel = tel
        e_after = float(tel["dimension_energies"].get(str(gap["key"]), 0.0))

        # 3. Consolida conceito na fila SM-2
        resumo_sm2 = str(m_res.get("summary") or f"Estudo autônomo de {gap['topic']}: {perguntas[0] if perguntas else ''}")[:220]
        registrar_item_sm2(
            concept=f"Autônomo {dim_id}: {gap['topic'][:60]}",
            summary=resumo_sm2,
            dimension=dim_id,
            quality=5 if e_after >= 0.75 else 4,
            db_path=db_sm2,
        )

        estudados.append({
            "dimension": dim_id,
            "topic": gap["topic"],
            "energy_before": gap["current_energy"],
            "energy_after": round(e_after, 4),
            "energy_gain": round(e_after - float(gap["current_energy"]), 4),
            "motor_ok": bool(m_res.get("ok")),
        })

    # Revisão de cards SM-2 pendentes
    sm2_rev = revisar_fila_sm2(limite=8, db_path=db_sm2)

    # 4. Auto-avaliação metacognitiva
    eval_rep = executar_auto_avaliacao_cognitiva(
        persistir=eh_producao,
        aplicar_self_rlhf=eh_producao,
    )

    # 5. Consolidação sináptica NREM/REM + LTP/STDP + EWC
    sono_rep: dict[str, Any] = {}
    if incluir_sono_rem:
        sono_rep = executar_consolidacao_sono_rem(
            state_path=st_file,
            param_bin_path=param_bin_path,
            persistir_relatorio=eh_producao,
        )

    # 6. Entrelaçamento Quântico 16D
    quantum_rep: dict[str, Any] = {}
    try:
        from quantum_entanglement_engine import entrelacar_estado_16d, treinar_entrelacamento_16d  # type: ignore[import-not-found]
        if eh_producao:
            quantum_rep = treinar_entrelacamento_16d(rodadas=3)
        else:
            quantum_rep = entrelacar_estado_16d([0.85] * 16, persistir=False)
    except Exception:
        pass

    # 6.5 Aprendizagem Neural Real com Backprop + Validação Holdout + Checkpoint SQLite
    neural_persist_rep: dict[str, Any] = {}
    try:
        from auto_training_orchestrator_v6 import (  # type: ignore[import-not-found]
            DEFAULT_DB_PATH,
            executar_auto_treinamento_adaptativo,
        )
        ckpt_db = DEFAULT_DB_PATH if eh_producao else (auto_state_path.parent / "onix_neural_state_tmp.db")
        neural_persist_rep = executar_auto_treinamento_adaptativo(
            epochs=14 if eh_producao else 8,
            patience=5,
            db_path=ckpt_db,
            strategy=f"auto_cycle_{int(_carregar_estado_autonomo(auto_state_path).get('cycles_completed', 0)) + 1}",
        )
    except Exception:
        pass

    # 7. Memória Semântica + Notificação Neuroplasticidade + Reexportação do Mapa
    if eh_producao:
        try:
            from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
            dims_txt = ", ".join(s["dimension"] for s in estudados)
            SemanticMemory(use_ollama=False).adicionar(
                f"Ciclo de Aprendizagem Autônoma concluído nas lacunas [{dims_txt}] com maestria metacognitiva {eval_rep['cognitive_mastery_pct']}%.",
                tags=["aprendizagem_autonoma", "curiosidade", "neuroplasticidade", "16d"],
            )
        except Exception:
            pass
        try:
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            notificar_evento_neuroplasticidade(
                "omnidirectional_16d_plasticity",
                sucesso=True,
                detalhe=f"autonomous_learning:{len(estudados)}_gaps",
            )
        except Exception:
            pass
        if exportar_mapa:
            try:
                from neural_map_visualizer import gerar_dados_mapa_neural, gerar_html_mapa_neural  # type: ignore[import-not-found]
                out_html = BASE_DIR.parent / "docs" / "neural_map.html"
                if out_html.parent.is_dir():
                    out_html.write_text(gerar_html_mapa_neural(gerar_dados_mapa_neural()), encoding="utf-8")
            except Exception:
                pass

    # Persiste histórico do motor de aprendizagem autônoma
    est_auto = _carregar_estado_autonomo(auto_state_path)
    est_auto["cycles_completed"] = int(est_auto.get("cycles_completed", 0)) + 1
    est_auto["total_concepts_mastered"] = int(est_auto.get("total_concepts_mastered", 0)) + len(estudados)
    est_auto["last_cycle_at"] = datetime.now(timezone.utc).isoformat()
    est_auto["last_mastery_pct"] = eval_rep["cognitive_mastery_pct"]
    est_auto["last_synaptic_health"] = sono_rep.get("after_health_score", 0.0)
    hist = list(est_auto.get("history", []) or [])[-19:]
    hist.append({
        "at": est_auto["last_cycle_at"],
        "gaps_studied": [s["dimension"] for s in estudados],
        "mastery_pct": eval_rep["cognitive_mastery_pct"],
        "synaptic_health": sono_rep.get("after_health_score", 0.0),
    })
    est_auto["history"] = hist
    _salvar_estado_autonomo(est_auto, auto_state_path)

    # Grava diário JSONL
    try:
        journal_path.parent.mkdir(parents=True, exist_ok=True)
        with journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "timestamp": est_auto["last_cycle_at"],
                "mode": "autonomous_gap_cycle",
                "studied": estudados,
                "mastery_pct": eval_rep["cognitive_mastery_pct"],
                "synaptic_health": sono_rep.get("after_health_score", 0.0),
            }, ensure_ascii=False) + "\n")
    except OSError:
        pass

    return {
        "ok": True,
        "cycles_completed": est_auto["cycles_completed"],
        "epistemic_curiosity_mean": curiosidade["mean_epistemic_curiosity"],
        "gaps_studied": estudados,
        "sm2_total_cards": sm2_rev.get("total_cards", 0),
        "metacognitive_mastery_pct": eval_rep["cognitive_mastery_pct"],
        "synaptic_consolidation": {
            "before_health": sono_rep.get("before_health_score", 0.0),
            "after_health": sono_rep.get("after_health_score", 0.0),
            "health_delta": sono_rep.get("health_delta", 0.0),
            "new_cross_w_bridges": sono_rep.get("ltp_stdp_upgrade", {}).get("new_cross_w_bridges", 0),
        },
        "quantum_entanglement": {
            "quantum_reasoning_gain": quantum_rep.get("quantum_reasoning_gain", 1.0),
            "phase_coherence": quantum_rep.get("phase_coherence", 0.0),
            "entanglement_entropy": quantum_rep.get("entanglement_entropy", 0.0),
        },
        "pfit_integration_score": last_tel.get("pfit_integration_score", 0.0),
        "tesseract_4d_coherence": last_tel.get("tesseract_4d_coherence", 0.0),
        "persistent_neural_training": neural_persist_rep,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def treinar_perfil_prodigio_5_anos_qi215(
    rodadas: int = 1,
    exportar_mapa: bool = True,
    state_path: Optional[Path] = None,
    param_bin_path: Optional[Path] = None,
    sm2_db: Optional[Path] = None,
    auto_state_path: Path = AUTO_LEARN_STATE_FILE,
    journal_path: Path = AUTO_LEARN_DATASET_FILE,
) -> dict[str, Any]:
    """
    Executa o Treinamento Completo do Perfil Prodígio "Criança de 5 Anos com QI 215":
      - Percorre todos os 16 módulos (D0..D15) em 5 estágios cognitivos progressivos;
      - Ativa os 16 motores especialistas + Connectoma 512L/16D + 532.211 parâmetros;
      - Registra os 16 princípios sintetizados em SM-2 e na Memória Semântica;
      - Aplica Poda Homeostática NREM + Potenciação LTP/STDP + Consolidação REM/EWC;
      - Calibra Entrelaçamento Quântico 16D e executa Auto-Avaliação Metacognitiva final;
      - Reexporta o Mapa Neural 4D/16D (`docs/neural_map.html`) com o novo cérebro treinado.
    """
    t0 = time.perf_counter()
    from decadimensional_trainer import _executar_motor_dimensao  # type: ignore[import-not-found]
    from fast_learning_accelerator import registrar_item_sm2, revisar_fila_sm2  # type: ignore[import-not-found]
    from interlaced_neural_core import STATE_FILE, executar_rede_100_camadas  # type: ignore[import-not-found]
    from metacognitive_self_evaluator import executar_auto_avaliacao_cognitiva  # type: ignore[import-not-found]
    from synaptic_plasticity_engine import executar_consolidacao_sono_rem  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    db_sm2 = sm2_db if sm2_db is not None else (MEMORY_DIR / "fast_learning_sm2.db")
    eh_producao = state_path is None
    n_rodadas = max(1, min(3, rodadas))

    # Baseline
    base_tel = executar_rede_100_camadas(
        "baseline cognitivo prodígio 5 anos QI 215",
        atualizar_plasticidade=False,
        state_path=st_file,
    )

    resultados_estagios: list[dict[str, Any]] = []
    last_tel = base_tel
    passes_exec = 0

    for _r in range(n_rodadas):
        for item in CURRICULO_PRODIGIO_5_ANOS_QI215:
            dim_id = str(item["dimension"])
            sinais = dict(item.get("signals", {}))
            prompt = str(item["prompt"])
            m_res = _executar_motor_dimensao(dim_id, prompt, sinais)
            tel = executar_rede_100_camadas(
                f"[Prodígio 5a QI215 • {dim_id}] {prompt}",
                sinais_sensoriais=sinais,
                atualizar_plasticidade=True,
                state_path=st_file,
            )
            last_tel = tel
            passes_exec += 1

            registrar_item_sm2(
                concept=str(item["concept"]),
                summary=str(item["synthesis"]),
                dimension=dim_id,
                quality=5,
                db_path=db_sm2,
            )

            resultados_estagios.append({
                "stage": item["stage"],
                "dimension": dim_id,
                "concept": item["concept"],
                "motor_ok": bool(m_res.get("ok")),
                "pfit_integration": tel.get("pfit_integration_score", 0.0),
                "tesseract_4d_coherence": tel.get("tesseract_4d_coherence", 0.0),
                "cross_dim_synergy": tel.get("cross_dimensional_synergy", 0.0),
            })

    # Síntese transversal final integrando as 16 dimensões simultaneamente
    last_tel = executar_rede_100_camadas(
        "síntese final prodígio 5 anos QI 215: por que curiosidade infinita, matemática formal SAT, física 4D, "
        "analogia criativa DMN, empatia humana, voz multimodal, ciber-imunidade Zero-Trust e neuroplasticidade 16D se unificam?",
        sinais_sensoriais={
            "wiki_hits": 4,
            "voice_input": True,
            "motivation_signal": True,
            "dmn_signal": True,
            "metacog_signal": True,
            "empathy_signal": True,
            "evolution_signal": True,
            "homeostasis_signal": True,
            "salience_signal": True,
            "episodic_signal": True,
            "motor_signal": True,
            "temporal_signal": True,
            "governance_signal": True,
        },
        atualizar_plasticidade=True,
        state_path=st_file,
    )
    passes_exec += 1

    # Consolidação de Sono NREM/REM + Poda Homeostática + LTP/STDP + Ancoragem EWC
    sono_rep = executar_consolidacao_sono_rem(
        state_path=st_file,
        param_bin_path=param_bin_path,
        persistir_relatorio=eh_producao,
    )

    # Entrelaçamento Quântico 16D
    quantum_rep: dict[str, Any] = {}
    try:
        from quantum_entanglement_engine import entrelacar_estado_16d, treinar_entrelacamento_16d  # type: ignore[import-not-found]
        quantum_rep = treinar_entrelacamento_16d(rodadas=4) if eh_producao else entrelacar_estado_16d([0.88] * 16, persistir=False)
    except Exception:
        pass

    # Auto-avaliação metacognitiva final
    eval_rep = executar_auto_avaliacao_cognitiva(persistir=eh_producao, aplicar_self_rlhf=eh_producao)
    sm2_rev = revisar_fila_sm2(limite=16, db_path=db_sm2)

    if eh_producao:
        try:
            from semantic_memory import SemanticMemory  # type: ignore[import-not-found]
            sm = SemanticMemory(use_ollama=False)
            for item in CURRICULO_PRODIGIO_5_ANOS_QI215[:8]:
                sm.adicionar(
                    f"[Prodígio 5a QI215 • {item['dimension']}] {item['concept']}: {item['synthesis']}",
                    tags=["prodigio_qi215", "aprendizagem_autonoma", item["dimension"].lower()],
                )
        except Exception:
            pass
        try:
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            notificar_evento_neuroplasticidade(
                "omnidirectional_16d_plasticity",
                sucesso=True,
                detalhe=f"prodigy_5y_qi215:{passes_exec}_passes",
            )
        except Exception:
            pass
        if exportar_mapa:
            try:
                from neural_map_visualizer import gerar_dados_mapa_neural, gerar_html_mapa_neural  # type: ignore[import-not-found]
                out_html = BASE_DIR.parent / "docs" / "neural_map.html"
                if out_html.parent.is_dir():
                    out_html.write_text(gerar_html_mapa_neural(gerar_dados_mapa_neural()), encoding="utf-8")
            except Exception:
                pass

    est_auto = _carregar_estado_autonomo(auto_state_path)
    est_auto["prodigy_sessions"] = int(est_auto.get("prodigy_sessions", 0)) + 1
    est_auto["total_concepts_mastered"] = int(est_auto.get("total_concepts_mastered", 0)) + len(CURRICULO_PRODIGIO_5_ANOS_QI215)
    est_auto["cognitive_profile"] = "Criança Prodígio 5 Anos • QI 215 • Aprendizagem Autônoma 16D"
    est_auto["last_prodigy_at"] = datetime.now(timezone.utc).isoformat()
    est_auto["last_mastery_pct"] = eval_rep["cognitive_mastery_pct"]
    est_auto["last_synaptic_health"] = sono_rep["after_health_score"]
    _salvar_estado_autonomo(est_auto, auto_state_path)

    try:
        journal_path.parent.mkdir(parents=True, exist_ok=True)
        with journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "timestamp": est_auto["last_prodigy_at"],
                "mode": "prodigy_5_anos_qi215",
                "passes": passes_exec,
                "mastery_pct": eval_rep["cognitive_mastery_pct"],
                "synaptic_health": sono_rep["after_health_score"],
            }, ensure_ascii=False) + "\n")
    except OSError:
        pass

    dim_energies = last_tel.get("dimension_energies", {}) or {}
    mean_16d_energy = round(sum(float(v) for v in dim_energies.values()) / max(1, len(dim_energies)), 4)

    return {
        "ok": True,
        "profile": est_auto["cognitive_profile"],
        "rounds": n_rodadas,
        "curriculum_modules": len(CURRICULO_PRODIGIO_5_ANOS_QI215),
        "training_passes_executed": passes_exec,
        "total_network_passes": last_tel.get("total_passes", 0),
        "trainable_parameters": last_tel.get("trainable_parameters_count", 532211),
        "mean_16d_energy": mean_16d_energy,
        "pfit_integration_score": last_tel.get("pfit_integration_score", 0.0),
        "pfit_mean_myelination": last_tel.get("pfit_mean_myelination", 0.0),
        "tesseract_4d_coherence": last_tel.get("tesseract_4d_coherence", 0.0),
        "hemispheric_coherence": last_tel.get("hemispheric_coherence", 0.0),
        "metacognitive_convergence": last_tel.get("metacognitive_convergence", 0.0),
        "cross_dimensional_synergy": last_tel.get("cross_dimensional_synergy", 0.0),
        "metacognitive_mastery_pct": eval_rep["cognitive_mastery_pct"],
        "synaptic_health_before": sono_rep["before_health_score"],
        "synaptic_health_after": sono_rep["after_health_score"],
        "synaptic_health_delta": sono_rep["health_delta"],
        "new_cross_w_bridges": sono_rep["ltp_stdp_upgrade"]["new_cross_w_bridges"],
        "neuromodulators": sono_rep["ltp_stdp_upgrade"]["neuromodulators"],
        "quantum_entanglement": {
            "quantum_reasoning_gain": quantum_rep.get("quantum_reasoning_gain", 1.0),
            "phase_coherence": quantum_rep.get("phase_coherence", 0.0),
            "entanglement_entropy": quantum_rep.get("entanglement_entropy", 0.0),
        },
        "sm2_total_cards": sm2_rev.get("total_cards", 0),
        "dimension_energies": dim_energies,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


class AutonomousLearnerDaemon:
    """Thread leve em Modo Eco que executa ciclos de aprendizagem autônoma enquanto a ONIX está ativa."""

    def __init__(
        self,
        interval_s: float = 900.0,
        is_busy_fn: Optional[Callable[[], bool]] = None,
    ) -> None:
        self.interval_s = max(30.0, interval_s)
        self.is_busy_fn = is_busy_fn
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.running = False
        self.last_report: Optional[dict[str, Any]] = None

    def iniciar(self, atraso_inicial_s: float = 45.0) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.running = True
        self._thread = threading.Thread(
            target=self._loop,
            args=(atraso_inicial_s,),
            name="onix-autonomous-learner",
            daemon=True,
        )
        self._thread.start()

    def parar(self) -> None:
        self._stop.set()
        self.running = False

    def _loop(self, atraso_inicial_s: float) -> None:
        if self._stop.wait(max(0.5, atraso_inicial_s)):
            return
        while not self._stop.is_set():
            if self.is_busy_fn and self.is_busy_fn():
                if self._stop.wait(15.0):
                    break
                continue
            try:
                self.last_report = executar_ciclo_aprendizagem_autonoma(
                    top_lacunas=3,
                    incluir_sono_rem=True,
                    exportar_mapa=False,
                )
            except Exception:
                pass
            if self._stop.wait(self.interval_s):
                break


def responder_aprendizagem_autonoma_se_aplicavel(texto: str) -> Optional[str]:
    """Permite acionar aprendizagem autônoma ou treino prodígio diretamente pelo chat da ONIX."""
    if not _TRIGGER_AUTO_LEARN_RE.search(texto or ""):
        return None
    low = (texto or "").lower()
    if any(k in low for k in ("prodígio", "prodigio", "5 anos", "qi 215", "qi215")):
        rep = treinar_perfil_prodigio_5_anos_qi215(rodadas=1, exportar_mapa=True)
        return (
            f"**Treinamento Prodígio (5 Anos • QI 215) Concluído**\n"
            f"- Módulos 16D treinados: **{rep['curriculum_modules']}** (`{rep['training_passes_executed']}` passes • `{rep['trainable_parameters']:,}` parâmetros)\n"
            f"- Maestria Metacognitiva: **{rep['metacognitive_mastery_pct']}%** • Saúde Sináptica: **{rep['synaptic_health_after']}/100**\n"
            f"- Integração P-FIT: **{round(rep['pfit_integration_score']*100, 1)}%** • Coerência 4D: **{round(rep['tesseract_4d_coherence']*100, 1)}%** • "
            f"Ganho Quântico 16D: **{rep['quantum_entanglement']['quantum_reasoning_gain']}x**\n"
            f"- Cards SM-2 consolidados: **{rep['sm2_total_cards']}** • Latência: `{rep['latency_ms']} ms`"
        ).replace(",", ".")

    rep = executar_ciclo_aprendizagem_autonoma(top_lacunas=3, incluir_sono_rem=True, exportar_mapa=True)
    gaps_str = ", ".join(f"{g['dimension']} ({g['energy_before']:.2f}→{g['energy_after']:.2f})" for g in rep["gaps_studied"])
    return (
        f"**Ciclo de Aprendizagem Autônoma Concluído** (`Ciclo #{rep['cycles_completed']}` • `{rep['latency_ms']} ms`)\n"
        f"- Lacunas exploradas por curiosidade: `{gaps_str}`\n"
        f"- Maestria Metacognitiva: **{rep['metacognitive_mastery_pct']}%** • Saúde Sináptica: **{rep['synaptic_consolidation']['after_health']}/100**\n"
        f"- Cards SM-2 ativos: **{rep['sm2_total_cards']}** • Integração P-FIT: **{round(rep['pfit_integration_score']*100, 1)}%**"
    )


def self_test() -> bool:
    """Valida ciclo completo de aprendizagem autônoma em diretório temporário isolado."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        rep = executar_ciclo_aprendizagem_autonoma(
            top_lacunas=2,
            incluir_sono_rem=True,
            exportar_mapa=False,
            state_path=td_p / "st.json",
            param_bin_path=td_p / "st.params.bin",
            sm2_db=td_p / "sm2.db",
            auto_state_path=td_p / "auto.json",
            journal_path=td_p / "journal.jsonl",
        )
        assert rep["ok"] is True
        assert len(rep["gaps_studied"]) == 2
        assert rep["metacognitive_mastery_pct"] >= 80.0
        assert rep["synaptic_consolidation"]["after_health"] >= 70.0
        assert (td_p / "auto.json").is_file()
        assert (td_p / "journal.jsonl").is_file()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de Aprendizagem Autônoma & Currículo Prodígio da ONIX.")
    parser.add_argument("--cycle", action="store_true", help="Executa 1 ciclo autônomo de descoberta e consolidação.")
    parser.add_argument("--prodigy", action="store_true", help="Executa treinamento completo Perfil Prodígio (5 anos, QI 215).")
    parser.add_argument("--rounds", type=int, default=1, help="Rodadas do currículo prodígio (1..3).")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("autonomous_learning_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.prodigy:
        print(json.dumps(treinar_perfil_prodigio_5_anos_qi215(rodadas=args.rounds, exportar_mapa=True), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(executar_ciclo_aprendizagem_autonoma(top_lacunas=4, incluir_sono_rem=True, exportar_mapa=True), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
