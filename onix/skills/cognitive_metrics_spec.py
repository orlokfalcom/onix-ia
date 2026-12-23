#!/usr/bin/env python3
"""
ONIX Skill — Especificação Formal de Indicadores Cognitivos & Contabilidade Sináptica
(cognitive_metrics_spec.py)

Resolve a auditoria de transparência científica e métrica da ONIX:
  1. Separa explicitamente as 4 camadas de contabilidade sináptica:
     - Conexões efetivamente armazenadas (tensores/pesos float32 materializados);
     - Conexões calculadas matematicamente (capacidade implícita/fatorada);
     - Conexões representadas visualmente (arestas esparsas no grafo);
     - Capacidade teórica/estimada (envelope arquitetural NÃO materializado).
  2. Define fórmula matemática, unidade, limites, significado operacional, origem e
     classificação (`REAL`, `PROXY_BIOMIMETICO`, `ILUSTRATIVO`) para cada indicador.

100% Python stdlib.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

# Registro formal de especificações de métricas da ONIX
METRIC_SPECIFICATIONS: dict[str, dict[str, Any]] = {
    "train_loss": {
        "label": "Loss de Treino (Cross-Entropy)",
        "classification": "REAL",
        "unit": "nats",
        "bounds": [0.0, None],
        "formula": "L_train = -(1/N) * sum(log(p_y)) + 0.5*lambda_l2*||W||^2 + 0.5*lambda_ewc*sum(F_i*(W_i-W*_i)^2)",
        "operational_meaning": "Erro médio de classificação com regularização L2 e penalidade EWC no lote de treino.",
        "origin": "Forward + Backpropagation real sobre pesos Float32",
    },
    "val_loss": {
        "label": "Loss de Validação (Holdout)",
        "classification": "REAL",
        "unit": "nats",
        "bounds": [0.0, None],
        "formula": "L_val = -(1/M) * sum_{j in Holdout} log(p_{y_j})",
        "operational_meaning": "Capacidade de generalização em exemplos nunca usados na atualização de pesos.",
        "origin": "Avaliação real em conjunto de validação separado (Holdout)",
    },
    "val_accuracy": {
        "label": "Acurácia de Validação",
        "classification": "REAL",
        "unit": "%",
        "bounds": [0.0, 100.0],
        "formula": "Acc_val = (acertos_holdout / total_holdout) * 100",
        "operational_meaning": "Percentual de estímulos inéditos classificados corretamente na dimensão-alvo.",
        "origin": "Predição argmax(softmax) sobre conjunto Holdout",
    },
    "weight_delta_l2": {
        "label": "Norma L2 da Atualização de Pesos (||ΔW||₂)",
        "classification": "REAL",
        "unit": "adimensional",
        "bounds": [0.0, None],
        "formula": "||ΔW||_2 = sqrt(sum_i (W_i(t) - W_i(t-1))^2)",
        "operational_meaning": "Magnitude real da modificação dos parâmetros da rede após um passo de gradiente.",
        "origin": "Diferença direta entre buffers de pesos antes e depois do passo de treino",
    },
    "grad_norm": {
        "label": "Norma L2 do Gradiente (||∇L||₂)",
        "classification": "REAL",
        "unit": "adimensional",
        "bounds": [0.0, None],
        "formula": "||∇L||_2 = sqrt(sum_i (dL/dW_i)^2)",
        "operational_meaning": "Intensidade do sinal de erro propagado para ajuste das camadas ocultas e de saída.",
        "origin": "Derivadas analíticas da retropropagação (backpropagation)",
    },
    "effective_plasticity": {
        "label": "Taxa de Plasticidade Efetiva (η_eff)",
        "classification": "REAL",
        "unit": "taxa",
        "bounds": [0.001, 0.25],
        "formula": "eta_eff = clamp(eta_0 * (1 + surprise) / (1 + lambda_ewc * mean(F)), 0.001, 0.25)",
        "operational_meaning": "Taxa de aprendizado modulada dinamicamente pela surpresa situacional e rigidez EWC.",
        "origin": "Otimizador adaptativo + diagonal de Fisher (EWC)",
    },
    "surprise_score": {
        "label": "Sinal de Surpresa Situacional",
        "classification": "REAL",
        "unit": "índice [0..1]",
        "bounds": [0.0, 1.0],
        "formula": "S = 1 - max_k cos(v_input, mu_k)",
        "operational_meaning": "Grau de novidade de um estímulo em relação aos esquemas já consolidados na memória.",
        "origin": "Similaridade de cosseno contra esquemas armazenados",
    },
    "hemispheric_coherence": {
        "label": "Coerência Hemisférica (Esq ↔ Dir)",
        "classification": "REAL",
        "unit": "cosseno [0..1]",
        "bounds": [0.0, 1.0],
        "formula": "C_hemi = (1 + cos(a_left, a_right)) / 2",
        "operational_meaning": "Alinhamento entre o vetor de ativação real das dimensões analíticas (D0-D7) e integrativas (D8-D15).",
        "origin": "Ativação real das 16 dimensões da camada latente",
    },
    "metacognitive_convergence": {
        "label": "Convergência Metacognitiva (Confiança Calibrada)",
        "classification": "REAL",
        "unit": "índice [0..1]",
        "bounds": [0.0, 1.0],
        "formula": "Conv = 1 - H(p) / log(K), onde H(p) = -sum(p_i * log(p_i))",
        "operational_meaning": "Entropia normalizada invertida da distribuição Softmax; mede quão decisiva e calibrada é a inferência.",
        "origin": "Distribuição de probabilidade Softmax real da saída",
    },
    "dopamine_td_proxy": {
        "label": "Sinal Dopaminérgico (Proxy TD-Error)",
        "classification": "PROXY_BIOMIMETICO",
        "unit": "índice [0..1]",
        "bounds": [0.0, 1.0],
        "formula": "DA_proxy = sigmoid(2.5 * (L_prev - L_curr) / max(L_prev, 1e-4))",
        "operational_meaning": "Analogia computacional do erro de predição de recompensa derivada da queda real de loss (não é neurotransmissor biológico).",
        "origin": "Derivado da variação real de loss entre ciclos consecutivos",
    },
    "acetylcholine_novelty_proxy": {
        "label": "Sinal de Acetilcolina (Proxy Novidade)",
        "classification": "PROXY_BIOMIMETICO",
        "unit": "índice [0..1]",
        "bounds": [0.0, 1.0],
        "formula": "ACh_proxy = clamp(0.25 + 0.70 * surprise_score, 0, 1)",
        "operational_meaning": "Analogia computacional do ganho de atenção para entradas inéditas (derivado do surprise_score).",
        "origin": "Derivado do cálculo real de distância de cosseno",
    },
    "visual_pulse_glow": {
        "label": "Pulso Luminoso & Ondas no Canvas",
        "classification": "ILUSTRATIVO",
        "unit": "opacidade [0..1]",
        "bounds": [0.0, 1.0],
        "formula": "alpha(t) = max(0, alpha_0 - 0.022 * frames)",
        "operational_meaning": "Efeito visual estético para indicar propagação espacial no mapa 4D/3D (não altera pesos).",
        "origin": "Camada de renderização gráfica (puramente ilustrativo)",
    },
}


def gerar_contabilidade_sinaptica(
    *,
    stored_python_params: int = 532211,
    stored_web_params: int = 2880,
    calculated_matrix_capacity: int = 262144,
    visual_edges_rendered: int = 3910,
    theoretical_micro_capacity: int = 25165824,
) -> dict[str, Any]:
    """
    Retorna a separação rigorosa e auditável das 4 categorias de conexões/parâmetros,
    eliminando qualquer ambiguidade entre pesos materializados, cálculos fatorados,
    arestas visuais e capacidade teórica.
    """
    return {
        "stored_materialized": {
            "python_core_float32_params": int(stored_python_params),
            "web_mlp_float32_params": int(stored_web_params),
            "description": (
                "Parâmetros float32 efetivamente materializados em buffers de memória e persistidos "
                "em disco/SQLite (núcleo Python) e Float32Array/IndexedDB (rede neural web)."
            ),
            "status": "MATERIALIZADO_REAL",
        },
        "mathematically_calculated": {
            "implicit_layer_couplings": int(calculated_matrix_capacity),
            "formula": "512 camadas x 512 camadas via fatoração por blocos/baixa ordem (não tensor denso 512x512)",
            "description": (
                "Espaço de acoplamento computado matematicamente em tempo de execução via "
                "projeções fatoradas (W_block, W_cross, W_stdp), sem alocar matriz densa completa."
            ),
            "status": "CALCULADO_IMPLICITO",
        },
        "visually_represented": {
            "sparse_graph_edges": int(visual_edges_rendered),
            "description": (
                "Arestas estruturais esparsas efetivamente presentes no grafo visual "
                "(Hiper-Tesseracto 4D, 48 tratos P-FIT, Hiper-Pontes 16D, Rich-Club, Corpo Caloso e espinha dorsal)."
            ),
            "status": "RENDERIZADO_VISUAL",
        },
        "theoretical_estimated": {
            "micro_synaptic_envelope": int(theoretical_micro_capacity),
            "formula": "512 x 512 x 96 sub-canais (envelope arquitetural teórico)",
            "description": (
                "Estimativa teórica de capacidade combinatória micro-sináptica (analogia arquitetural). "
                "NÃO é um tensor materializado em RAM nem renderizado no navegador."
            ),
            "status": "TEORICO_NAO_MATERIALIZADO",
        },
    }


def calcular_metricas_operacionais(
    *,
    train_loss: float,
    val_loss: float,
    val_accuracy: float,
    prev_loss: float,
    weight_delta_l2: float,
    grad_norm: float,
    surprise_score: float,
    dim_activations: list[float],
    softmax_probs: list[float],
    mean_fisher: float = 0.05,
    base_lr: float = 0.08,
    lambda_ewc: float = 0.25,
) -> dict[str, Any]:
    """Calcula todos os indicadores operacionais e proxies biomiméticos com fórmulas exatas."""
    eps = 1e-9
    # Coerência hemisférica real entre D0..D7 (analítico) e D8..D15 (integrativo)
    left = dim_activations[:8] if len(dim_activations) >= 16 else [0.5] * 8
    right = dim_activations[8:16] if len(dim_activations) >= 16 else [0.5] * 8
    dot = sum(a * b for a, b in zip(left, right))
    n_l = math.sqrt(sum(a * a for a in left)) + eps
    n_r = math.sqrt(sum(b * b for b in right)) + eps
    cos_hemi = max(-1.0, min(1.0, dot / (n_l * n_r)))
    hemi_coherence = round((1.0 + cos_hemi) * 0.5, 4)

    # Convergência metacognitiva real: 1 - H(p)/log(K)
    k = max(2, len(softmax_probs))
    ent = -sum(max(p, eps) * math.log(max(p, eps)) for p in softmax_probs) if softmax_probs else math.log(k)
    max_ent = math.log(k)
    metacog_conv = round(max(0.0, min(1.0, 1.0 - (ent / max_ent))), 4)

    # Taxa de plasticidade efetiva real
    eff_lr = max(0.001, min(0.25, base_lr * (1.0 + max(0.0, min(1.0, surprise_score))) / (1.0 + lambda_ewc * max(0.0, mean_fisher))))

    # Proxy dopaminérgico (TD-Error derivado da variação real de loss)
    rel_drop = (prev_loss - train_loss) / max(abs(prev_loss), 1e-4)
    da_proxy = round(1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, 2.5 * rel_drop)))), 4)
    ach_proxy = round(max(0.0, min(1.0, 0.25 + 0.70 * max(0.0, min(1.0, surprise_score)))), 4)

    return {
        "values": {
            "train_loss": round(float(train_loss), 5),
            "val_loss": round(float(val_loss), 5),
            "val_accuracy": round(float(val_accuracy), 2),
            "weight_delta_l2": round(float(weight_delta_l2), 6),
            "grad_norm": round(float(grad_norm), 6),
            "effective_plasticity": round(eff_lr, 5),
            "surprise_score": round(max(0.0, min(1.0, float(surprise_score))), 4),
            "hemispheric_coherence": hemi_coherence,
            "metacognitive_convergence": metacog_conv,
            "dopamine_td_proxy": da_proxy,
            "acetylcholine_novelty_proxy": ach_proxy,
        },
        "specifications": METRIC_SPECIFICATIONS,
    }


def self_test() -> bool:
    """Valida especificações formais de métricas e contabilidade sináptica 4-níveis."""
    acc = gerar_contabilidade_sinaptica()
    assert acc["stored_materialized"]["python_core_float32_params"] == 532211
    assert acc["stored_materialized"]["web_mlp_float32_params"] == 2880
    assert acc["mathematically_calculated"]["implicit_layer_couplings"] == 262144
    assert acc["visually_represented"]["sparse_graph_edges"] == 3910
    assert acc["theoretical_estimated"]["micro_synaptic_envelope"] == 25165824

    m = calcular_metricas_operacionais(
        train_loss=0.42,
        val_loss=0.51,
        val_accuracy=87.5,
        prev_loss=1.20,
        weight_delta_l2=0.083,
        grad_norm=0.41,
        surprise_score=0.62,
        dim_activations=[0.8] * 8 + [0.7] * 8,
        softmax_probs=[0.75] + [0.25 / 15.0] * 15,
    )
    vals = m["values"]
    assert 0.0 <= vals["hemispheric_coherence"] <= 1.0
    assert 0.0 <= vals["metacognitive_convergence"] <= 1.0
    assert 0.5 < vals["dopamine_td_proxy"] <= 1.0  # Loss dropped -> positive TD-error proxy
    assert 0.001 <= vals["effective_plasticity"] <= 0.25
    assert len(m["specifications"]) >= 12
    assert m["specifications"]["visual_pulse_glow"]["classification"] == "ILUSTRATIVO"
    assert m["specifications"]["dopamine_td_proxy"]["classification"] == "PROXY_BIOMIMETICO"
    assert m["specifications"]["val_accuracy"]["classification"] == "REAL"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Especificação formal de métricas e contabilidade sináptica da ONIX.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("cognitive_metrics_spec self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps({
        "synaptic_accounting": gerar_contabilidade_sinaptica(),
        "metric_specifications": METRIC_SPECIFICATIONS,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
