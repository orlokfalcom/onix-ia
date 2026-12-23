#!/usr/bin/env python3
"""
ONIX Skill — Treinador Decadimensional Adaptativo 10D (decadimensional_trainer.py)

Aprimora e equilibra o treinamento de TODOS os 10 aspectos decadimensionais (D0..D9)
da ONIX (100% Python stdlib, zero dependências externas):
  - D0 Semântica & Conceitual              (d0_semantic_engine)
  - D1 Lógica & Causal                     (d1_logic_causal_engine)
  - D2 Temporal & Contexto                 (d2_temporal_context_engine)
  - D3 Executiva & Ética                   (d3_executive_ethics_engine)
  - D4 Modelo de Mundo & Espaço            (d4_world_model_engine)
  - D5 Metacognição & Criativa             (d5_metacognition_creative_engine)
  - D6 Emocional, Empatia & Social         (d6_emotional_empathy_social_engine)
  - D7 Sensorial, Voz & Multimodal         (d7_sensory_voice_multimodal_engine)
  - D8 Ciber-Imunidade & Zero-Trust        (d8_cyber_immunity_zerotrust_engine)
  - D9 Evolução Autônoma & Síntese 10D     (d9_autonomous_evolution_10d_engine)

Funcionalidades:
  1. Currículo progressivo (30 cenários calibrados + 5 cenários transversais multi-D);
  2. Execução coordenada dos 10 motores dedicados D0..D9 + Núcleo 10D (256 camadas / P-FIT 48 tratos);
  3. Balanceamento Adaptativo: identifica as 3 dimensões de menor energia e aplica reforço focado;
  4. Persistência de relatório (`memory/decadimensional_training_report.json`) e dataset
     (`memory/onix_10d_training_dataset.jsonl`) para destilação contínua.

Uso CLI:
  python onix/skills/decadimensional_trainer.py --train
  python onix/skills/decadimensional_trainer.py --train --epochs 2
  python onix/skills/decadimensional_trainer.py --quick
  python onix/skills/decadimensional_trainer.py --test
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
REPORT_10D_FILE = MEMORY_DIR / "decadimensional_training_report.json"
DATASET_10D_FILE = MEMORY_DIR / "onix_10d_training_dataset.jsonl"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


CURRICULO_10D: dict[str, dict[str, Any]] = {
    "D0": {
        "key": "semantica",
        "name": "Semântica & Conceitual",
        "signals": {"wiki_hits": 4},
        "prompts": [
            "defina o conceito de epistemologia, linguagem e semântica enciclopédica",
            "resuma os fundamentos de ontologia, grafos semânticos e literatura científica",
            "explique a diferença conceitual entre semântica lexical, pragmática e hermenêutica",
        ],
    },
    "D1": {
        "key": "logica_causal",
        "name": "Lógica & Causal",
        "signals": {"domain_info": {"domain": "matematica"}},
        "prompts": [
            "calcule a equação de Bhaskara e verifique a tautologia lógica ((A -> B) & A) -> B",
            "analise a cadeia de causa e efeito em algoritmos de otimização e grafos causais",
            "prove formalmente a diferença entre correlação estatística e causalidade matemática",
        ],
    },
    "D2": {
        "key": "temporal_contexto",
        "name": "Temporal & Contexto",
        "signals": {"temporal_signal": True},
        "prompts": [
            "compare passado, presente e consequências futuras de 3ª ordem na evolução tecnológica",
            "construa uma cronologia contextual das tendências históricas em computação distribuída",
            "projete cenários temporais de médio e longo prazo para sistemas autônomos locais",
        ],
    },
    "D3": {
        "key": "executiva_etica",
        "name": "Executiva & Ética",
        "signals": {"governance_signal": True},
        "prompts": [
            "organize um plano executivo com governança ética, privacidade e princípio do menor privilégio",
            "defina critérios de decisão transparente e conformidade legal LGPD para IA local",
            "estruture uma estratégia de arquitetura sustentável balanceando risco, custo e ética",
        ],
    },
    "D4": {
        "key": "modelo_mundo",
        "name": "Modelo de Mundo & Espaço",
        "signals": {"domain_info": {"domain": "fisica"}},
        "prompts": [
            "simule as leis de termodinâmica, energia, gravidade e geometria do espaço-tempo",
            "analise sistemas biológicos complexos, clima global e intervenções contrafactuais",
            "modele a permanência de objetos e continuidade física em simulações espaciais 4D",
        ],
    },
    "D5": {
        "key": "metacognitiva",
        "name": "Metacognição & Criativa",
        "signals": {"metacog_signal": True},
        "prompts": [
            "crie uma analogia criativa entre música, filosofia e arquitetura de sistemas cognitivos",
            "realize auto-reflexão epistêmica para detectar pontos cegos e calibrar hipóteses",
            "inove no design conceitual combinando pensamento lateral e síntese artística",
        ],
    },
    "D6": {
        "key": "emocional_social",
        "name": "Emocional, Empatia & Social",
        "signals": {"empathy_signal": True},
        "prompts": [
            "como acolher e apoiar uma equipe frustrada com empatia, escuta ativa e clareza humana",
            "calibre o tom emocional e social de uma conversa sensível com respeito e colaboração",
            "promova comunicação não-violenta e equilíbrio emocional em relacionamentos profissionais",
        ],
    },
    "D7": {
        "key": "sensorial_vocal",
        "name": "Sensorial, Voz & Multimodal",
        "signals": {"voice_input": True, "visual_input": True},
        "prompts": [
            "fale em voz alta com prosódia natural via TTS/STT e integre o mapa visual multimodal",
            "processe comandos de áudio no microfone e descreva gráficos visuais em tempo real",
            "sincronize escuta contínua por voz com feedback visual limpo na interface desktop",
        ],
    },
    "D8": {
        "key": "ciber_imunidade",
        "name": "Ciber-Imunidade & Zero-Trust",
        "signals": {"threats": ["owasp_drill_controlled"]},
        "prompts": [
            "execute auditoria de segurança OWASP, Zero-Trust, firewall, criptografia e defesa contra injeção",
            "reforce a ciber-imunidade contra vulnerabilidades CVE, SSRF, XSS e vazamento de segredos",
            "verifique integridade SHA-256 do cofre e postura defensiva contra ataques em LLMs",
        ],
    },
    "D9": {
        "key": "evolucao_quantica",
        "name": "Evolução Autônoma & Síntese 16D",
        "signals": {"wiki_hits": 2, "evolution_signal": True},
        "prompts": [
            "orquestre auto-evolução contínua com neuroplasticidade BCM/EWC e mielinização P-FIT 48 tratos",
            "execute síntese cerebral 16D integrando o Tesseracto 4D e o conectoma de 256 camadas",
            "calibre a convergência hiperdimensional 16D entre todos os 16 macro-blocos da ONIX",
        ],
    },
    "D10": {
        "key": "memoria_episodica",
        "name": "Memória Episódica & Autobiográfica",
        "signals": {"episodic_signal": True},
        "prompts": [
            "lembre episódios vividos no hipocampo e consolide a memória autobiográfica de longo prazo",
            "recupere o histórico de sessões anteriores e indexe novas associações episódicas",
            "integre recordações episódicas com o conhecimento semântico consolidado",
        ],
    },
    "D11": {
        "key": "motora_procedural",
        "name": "Motora, Coordenação & Ação Procedural",
        "signals": {"motor_signal": True},
        "prompts": [
            "execute e coordene uma sequência procedural precisa com feedback fino cerebelar",
            "automatize ferramentas, compile pipelines e consolide hábitos procedurais confiáveis",
            "orquestre ações sequenciais complexas com controle motor e verificação passo a passo",
        ],
    },
    "D12": {
        "key": "atencao_saliencia",
        "name": "Atenção Seletiva, Saliência & Vigília",
        "signals": {"salience_signal": True},
        "prompts": [
            "prioridade urgente: mantenha foco seletivo talâmico, filtre ruído e destaque saliência",
            "detecte novidade crítica e alterne contexto atencional com vigília sustentada",
            "concentre recursos cognitivos nos sinais mais relevantes sob alta carga informacional",
        ],
    },
    "D13": {
        "key": "motivacao_recompensa",
        "name": "Motivação, Recompensa & Curiosidade",
        "signals": {"motivation_signal": True},
        "prompts": [
            "explore novas descobertas com curiosidade intrínseca e propósito dopaminérgico",
            "defina metas ambiciosas e otimize o balanço esforço-recompensa com persistência",
            "transforme curiosidade exploratória em aprendizado contínuo orientado a objetivos",
        ],
    },
    "D14": {
        "key": "interocepcao_homeostase",
        "name": "Interocepção, Homeostase & Autorregulação",
        "signals": {"homeostasis_signal": True},
        "prompts": [
            "monitore interocepção interna, equilíbrio energético, Modo Eco e homeostase sináptica",
            "regule a estabilidade operacional na ínsula e hipotálamo evitando saturação de CPU",
            "mantenha autorregulação saudável do organismo digital em operação contínua",
        ],
    },
    "D15": {
        "key": "imaginacao_dmn",
        "name": "Imaginação, Sonho & Simulação DMN",
        "signals": {"dmn_signal": True},
        "prompts": [
            "imagine cenários futuros alternativos e simule hipóteses contrafactuais na Rede de Modo Padrão",
            "realize ensaio mental criativo e consolidação associativa em modo sonho offline",
            "explore visões utópicas e contrafactuais ('e se...') para antecipar grandes inovações",
        ],
    },
}

CENARIOS_TRANSVERSAIS_10D: list[tuple[str, dict[str, Any]]] = [
    ("projete uma IA local segura OWASP com voz natural, empatia humana e lógica formal SAT", {"voice_input": True, "threats": ["drill"]}),
    ("analise consequências futuras da física quântica com analogia criativa, imaginação DMN e síntese 16D", {"domain_info": {"domain": "fisica"}, "dmn_signal": True}),
    ("defina governança ética, privacidade, homeostase insular e auto-evolução neuroplástica P-FIT", {"wiki_hits": 3, "homeostasis_signal": True}),
    ("combine memória episódica, curiosidade dopaminérgica, foco talâmico e coordenação procedural", {"episodic_signal": True, "motivation_signal": True, "salience_signal": True, "motor_signal": True}),
    ("convergência cerebral completa D0..D15 com ciber-imunidade Zero-Trust, empatia e raciocínio 4D", {"wiki_hits": 2, "voice_input": True, "evolution_signal": True}),
]


def _executar_motor_dimensao(dim_id: str, prompt: str, sinais: dict[str, Any]) -> dict[str, Any]:
    """Executa o motor dedicado da dimensão especificada (D0..D9)."""
    try:
        if dim_id == "D0":
            from d0_semantic_engine import processar_d0_semantica  # type: ignore[import-not-found]
            return processar_d0_semantica(prompt)
        if dim_id == "D1":
            from d1_logic_causal_engine import processar_d1_logica_causal  # type: ignore[import-not-found]
            return processar_d1_logica_causal(prompt)
        if dim_id == "D2":
            from d2_temporal_context_engine import processar_d2_temporal  # type: ignore[import-not-found]
            return processar_d2_temporal(prompt)
        if dim_id == "D3":
            from d3_executive_ethics_engine import processar_d3_executiva_etica  # type: ignore[import-not-found]
            return processar_d3_executiva_etica(prompt)
        if dim_id == "D4":
            from d4_world_model_engine import processar_d4_modelo_mundo  # type: ignore[import-not-found]
            return processar_d4_modelo_mundo(prompt, domain_info=sinais.get("domain_info"))
        if dim_id == "D5":
            from d5_metacognition_creative_engine import processar_d5_metacognicao  # type: ignore[import-not-found]
            return processar_d5_metacognicao(prompt)
        if dim_id == "D6":
            from d6_emotional_empathy_social_engine import processar_d6_emocional_social  # type: ignore[import-not-found]
            return processar_d6_emocional_social(prompt)
        if dim_id == "D7":
            from d7_sensory_voice_multimodal_engine import processar_d7_sensorial_vocal  # type: ignore[import-not-found]
            return processar_d7_sensorial_vocal(prompt, sinais=sinais)
        if dim_id == "D8":
            from d8_cyber_immunity_zerotrust_engine import processar_d8_ciber_imunidade  # type: ignore[import-not-found]
            return processar_d8_ciber_imunidade(prompt, sinais=sinais)
        if dim_id == "D9":
            from d9_autonomous_evolution_10d_engine import processar_d9_evolucao_10d  # type: ignore[import-not-found]
            return processar_d9_evolucao_10d(prompt, sinais=sinais)
        if dim_id == "D10":
            from d10_episodic_memory_hippocampus_engine import processar_d10_memoria_episodica  # type: ignore[import-not-found]
            return processar_d10_memoria_episodica(prompt)
        if dim_id == "D11":
            from d11_motor_coordination_cerebellum_engine import processar_d11_motora_procedural  # type: ignore[import-not-found]
            return processar_d11_motora_procedural(prompt)
        if dim_id == "D12":
            from d12_attention_salience_thalamus_engine import processar_d12_atencao_saliencia  # type: ignore[import-not-found]
            return processar_d12_atencao_saliencia(prompt)
        if dim_id == "D13":
            from d13_motivation_reward_dopamine_engine import processar_d13_motivacao_recompensa  # type: ignore[import-not-found]
            return processar_d13_motivacao_recompensa(prompt)
        if dim_id == "D14":
            from d14_interoception_homeostasis_insula_engine import processar_d14_interocepcao_homeostase  # type: ignore[import-not-found]
            return processar_d14_interocepcao_homeostase(prompt)
        if dim_id == "D15":
            from d15_imagination_dmn_dream_engine import processar_d15_imaginacao_dmn  # type: ignore[import-not-found]
            return processar_d15_imaginacao_dmn(prompt)
    except Exception as exc:
        return {"ok": False, "dimension": dim_id, "error": str(exc), "summary": ""}
    return {"ok": False, "dimension": dim_id, "error": "dimensao_desconhecida", "summary": ""}


def treinar_decadimensional(
    epocas: int = 1,
    modo_rapido: bool = False,
    state_path: Optional[Path] = None,
    report_path: Path = REPORT_10D_FILE,
    dataset_path: Path = DATASET_10D_FILE,
    gravar_dataset: bool = True,
) -> dict[str, Any]:
    """
    Executa treinamento adaptativo completo em todos os 10 aspectos decadimensionais (D0..D9),
    incluindo reforço focado nas dimensões de menor energia e síntese transversal.
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import STATE_FILE, executar_rede_100_camadas  # type: ignore[import-not-found]

    st_target = state_path if state_path is not None else STATE_FILE
    n_epocas = max(1, min(5, epocas))
    max_prompts = 1 if modo_rapido else 3

    # Baseline antes do treino
    base_tel = executar_rede_100_camadas(
        "diagnóstico baseline decadimensional 10D D0..D9",
        atualizar_plasticidade=False,
        state_path=st_target,
    )

    dim_metrics: dict[str, dict[str, Any]] = {}
    dataset_rows: list[str] = []
    total_passes_treino = 0
    last_tel = base_tel

    for _ep in range(n_epocas):
        for dim_id, cfg in CURRICULO_10D.items():
            key = str(cfg["key"])
            sinais = dict(cfg.get("signals", {}))
            prompts = list(cfg["prompts"])[:max_prompts]
            energias_dim: list[float] = []
            motor_ok = True
            ultimo_resumo = ""

            for pr in prompts:
                m_res = _executar_motor_dimensao(dim_id, pr, sinais)
                if not m_res.get("ok"):
                    motor_ok = False
                ultimo_resumo = str(m_res.get("summary", ""))
                tel = executar_rede_100_camadas(
                    f"{dim_id} {pr}",
                    sinais_sensoriais=sinais,
                    atualizar_plasticidade=True,
                    state_path=st_target,
                )
                last_tel = tel
                total_passes_treino += 1
                e_val = float(tel["dimension_energies"].get(key, 0.0))
                energias_dim.append(e_val)

                if gravar_dataset:
                    dataset_rows.append(
                        json.dumps(
                            {
                                "dimension": dim_id,
                                "key": key,
                                "prompt": pr,
                                "engine_summary": ultimo_resumo,
                                "dimension_energy": round(e_val, 4),
                                "pfit_integration": tel.get("pfit_integration_score", 0.0),
                                "synergy_10d": tel.get("cross_dimensional_synergy", 0.0),
                            },
                            ensure_ascii=False,
                        )
                    )

            media_e = round(sum(energias_dim) / max(1, len(energias_dim)), 4)
            dim_metrics[dim_id] = {
                "key": key,
                "name": cfg["name"],
                "motor_ok": motor_ok,
                "samples_trained": len(energias_dim) * (_ep + 1),
                "mean_energy": media_e,
                "peak_energy": round(max(energias_dim) if energias_dim else 0.0, 4),
                "last_summary": ultimo_resumo[:220],
            }

    # Reforço adaptativo focado nas 3 dimensões com menor energia (balanceamento 10D)
    dims_ordenadas = sorted(dim_metrics.items(), key=lambda kv: kv[1]["mean_energy"])
    dimensoes_reforcadas: list[str] = []
    for dim_id, _info in dims_ordenadas[:3]:
        cfg = CURRICULO_10D[dim_id]
        key = str(cfg["key"])
        sinais = dict(cfg.get("signals", {}))
        pr_boost = f"{dim_id} reforço adaptativo {cfg['name']}: {cfg['prompts'][0]}"
        tel_b = executar_rede_100_camadas(
            pr_boost,
            sinais_sensoriais=sinais,
            atualizar_plasticidade=True,
            state_path=st_target,
        )
        last_tel = tel_b
        total_passes_treino += 1
        e_after = float(tel_b["dimension_energies"].get(key, 0.0))
        dim_metrics[dim_id]["post_boost_energy"] = round(e_after, 4)
        dim_metrics[dim_id]["boosted"] = True
        dimensoes_reforcadas.append(dim_id)

    # Cenários transversais multi-dimensionais (integração P-FIT + Atenção 10×10)
    trans_list = CENARIOS_TRANSVERSAIS_10D[: (2 if modo_rapido else len(CENARIOS_TRANSVERSAIS_10D))]
    for pr_t, sig_t in trans_list:
        last_tel = executar_rede_100_camadas(
            pr_t,
            sinais_sensoriais=sig_t,
            atualizar_plasticidade=True,
            state_path=st_target,
        )
        total_passes_treino += 1

    # Persiste dataset 10D
    if gravar_dataset and dataset_rows:
        try:
            dataset_path.parent.mkdir(parents=True, exist_ok=True)
            with dataset_path.open("a", encoding="utf-8") as fh:
                for row in dataset_rows:
                    fh.write(row + "\n")
        except OSError:
            pass

    # Notifica Hub de Neuroplasticidade e RL quando rodando no estado real
    if state_path is None:
        try:
            from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
            notificar_evento_neuroplasticidade(
                "hyper_6d_synthesis",
                sucesso=True,
                detalhe=f"decadimensional_10d:{total_passes_treino}_passes",
            )
        except Exception:
            pass

    quantum_info: dict[str, Any] = {}
    try:
        from quantum_entanglement_engine import entrelacar_estado_16d, treinar_entrelacamento_16d  # type: ignore[import-not-found]
        if state_path is None:
            quantum_info = treinar_entrelacamento_16d(rodadas=3)
        else:
            e_vec = [float(dim_metrics.get(f"D{k}", {}).get("mean_energy", 0.78)) for k in range(16)]
            quantum_info = entrelacar_estado_16d(e_vec, persistir=False)
    except Exception:
        quantum_info = last_tel.get("quantum_entanglement", {}) if isinstance(last_tel.get("quantum_entanglement"), dict) else {}

    motores_ok = sum(1 for v in dim_metrics.values() if v.get("motor_ok"))
    energia_media_10d = round(
        sum(v["mean_energy"] for v in dim_metrics.values()) / max(1, len(dim_metrics)),
        4,
    )

    relatorio = {
        "ok": motores_ok == len(CURRICULO_10D),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": "quick_10d" if modo_rapido else f"full_10d_epochs_{n_epocas}",
        "dimensions_trained": len(dim_metrics),
        "engines_healthy": motores_ok,
        "training_passes_executed": total_passes_treino,
        "dataset_examples_appended": len(dataset_rows),
        "adaptive_boosted_dimensions": dimensoes_reforcadas,
        "mean_10d_energy": energia_media_10d,
        "baseline": {
            "pfit_integration_score": base_tel.get("pfit_integration_score", 0.0),
            "pfit_mean_myelination": base_tel.get("pfit_mean_myelination", 1.0),
            "cross_dimensional_synergy": base_tel.get("cross_dimensional_synergy", 0.0),
            "tesseract_4d_coherence": base_tel.get("tesseract_4d_coherence", 0.0),
        },
        "after_training": {
            "pfit_integration_score": last_tel.get("pfit_integration_score", 0.0),
            "pfit_bundle_coherence": last_tel.get("pfit_bundle_coherence", {}),
            "pfit_mean_myelination": last_tel.get("pfit_mean_myelination", 1.0),
            "cross_dimensional_synergy": last_tel.get("cross_dimensional_synergy", 0.0),
            "tesseract_4d_coherence": last_tel.get("tesseract_4d_coherence", 0.0),
            "metacognitive_convergence": last_tel.get("metacognitive_convergence", 0.0),
            "tensor_10d_micro_synapses": last_tel.get("tensor_10d_micro_synapses", 25165824),
            "total_passes": last_tel.get("total_passes", 0),
        },
        "quantum_entanglement": quantum_info,
        "dimensions_report": dim_metrics,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }

    if state_path is None:
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
    return relatorio


def treinar_ate_apice(
    max_rodadas: int = 4,
    state_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Treina iterativamente com parada antecipada até atingir o ápice de eficiência:
      - Integração P-FIT >= 0.975
      - Coerência Tesseracto 4D >= 0.945
      - Energia Média 10D >= 0.88
      - Mielinização Média P-FIT >= 1.75
    Ao convergir, ancora os pesos ótimos via EWC (`consolidar_apice_ewc`).
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import STATE_FILE, consolidar_apice_ewc  # type: ignore[import-not-found]

    st_target = state_path if state_path is not None else STATE_FILE
    historico: list[dict[str, Any]] = []
    ultimo: dict[str, Any] = {}
    convergiu = False

    for rodada in range(1, max(1, min(6, max_rodadas)) + 1):
        rep = treinar_decadimensional(epocas=1, modo_rapido=False, state_path=state_path)
        ultimo = rep
        aft = rep["after_training"]
        pfit_s = float(aft.get("pfit_integration_score", 0.0))
        tess_c = float(aft.get("tesseract_4d_coherence", 0.0))
        myel_m = float(aft.get("pfit_mean_myelination", 1.0))
        e_10d = float(rep.get("mean_10d_energy", 0.0))
        historico.append({
            "round": rodada,
            "mean_10d_energy": e_10d,
            "pfit_integration_score": pfit_s,
            "pfit_mean_myelination": myel_m,
            "tesseract_4d_coherence": tess_c,
            "latency_ms": rep.get("latency_ms", 0.0),
        })
        if pfit_s >= 0.975 and tess_c >= 0.945 and e_10d >= 0.88 and myel_m >= 1.75:
            convergiu = True
            break

    ewc_info = consolidar_apice_ewc(state_path=st_target)
    return {
        "ok": bool(ultimo.get("ok")),
        "peak_converged": convergiu,
        "rounds_executed": len(historico),
        "rounds_history": historico,
        "ewc_consolidation": ewc_info,
        "final_report": ultimo,
        "total_latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida treinamento adaptativo completo nas 10 dimensões (D0..D9) em diretório temporário."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        rep = treinar_decadimensional(
            epocas=1,
            modo_rapido=True,
            state_path=td_p / "state_10d.json",
            report_path=td_p / "report_10d.json",
            dataset_path=td_p / "dataset_10d.jsonl",
            gravar_dataset=True,
        )
        assert rep["ok"] is True
        assert rep["dimensions_trained"] == 16
        assert rep["engines_healthy"] == 16
        assert len(rep["adaptive_boosted_dimensions"]) == 3
        assert rep["after_training"]["tensor_10d_micro_synapses"] == 25165824
        assert (td_p / "dataset_10d.jsonl").is_file()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Treinador Decadimensional Adaptativo (10D: D0..D9) da ONIX.")
    parser.add_argument("--train", action="store_true", help="Executa treinamento completo nas 10 dimensões.")
    parser.add_argument("--peak", action="store_true", help="Treina iterativamente até o ápice de eficiência + ancoragem EWC.")
    parser.add_argument("--epochs", type=int, default=1, help="Número de épocas (1..5).")
    parser.add_argument("--quick", action="store_true", help="Executa ciclo rápido de calibração 10D.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("decadimensional_trainer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if args.peak:
        res = treinar_ate_apice(max_rodadas=3)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    rep = treinar_decadimensional(epocas=args.epochs, modo_rapido=args.quick)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
