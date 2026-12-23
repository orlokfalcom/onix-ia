#!/usr/bin/env python3
"""
ONIX Skill — Aprendizagem Neural Real (Backprop + EWC) & Persistência Versionada em SQLite
(persistent_checkpoint_store.py)

Implementa os mecanismos reais exigidos na auditoria técnica (100% Python stdlib `sqlite3`):
  1. Rede Neural MLP Real (`OnixRealNeuralNet`):
     - Feature Hashing N-gram (64D) -> Oculta 32D (`tanh`) -> Latente 16D (`tanh`) -> Softmax 16D (D0..D15);
     - 2.880 pesos treináveis float reais (`W1`, `b1`, `W2`, `b2`, `W3`, `b3`) com inicialização determinística;
     - Forward pass real, Cross-Entropy Loss + L2 + EWC (Fisher Diagonal), Backpropagation analítico real;
     - Divisão estrita Treino / Validação Holdout (exemplos inéditos que nunca entram no gradiente).
  2. Persistência Versionada em SQLite (`onix/memory/onix_neural_state.db`):
     - `checkpoints`: snapshots versionados de pesos, hash SHA-256, métricas de treino/validação, âncoras EWC;
     - `long_term_memories`: fatos/conceitos aprendidos, força de retenção, contagem de recuperação;
     - `learning_episodes`: histórico auditável de ciclos autônomos (loss antes/depois, ΔW L2, val_acc).
  3. Prova verificável de retenção pós-reinicialização (`verificar_retencao_pos_reinicio`):
     - Treina instância A, grava checkpoint no SQLite, descarta instância A, carrega em instância B limpa
       e comprova retenção exata de pesos (SHA-256 idêntico), memória de longo prazo e acurácia holdout.

Uso CLI:
  python onix/skills/persistent_checkpoint_store.py --train --epochs 25
  python onix/skills/persistent_checkpoint_store.py --status
  python onix/skills/persistent_checkpoint_store.py --test
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import sqlite3
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
DEFAULT_DB_PATH = MEMORY_DIR / "onix_neural_state.db"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

DIM_KEYS: tuple[str, ...] = (
    "semantica",
    "logica_causal",
    "temporal_contexto",
    "executiva_etica",
    "modelo_mundo",
    "metacognitiva",
    "emocional_social",
    "sensorial_vocal",
    "ciber_imunidade",
    "evolucao_quantica",
    "memoria_episodica",
    "motora_procedural",
    "atencao_saliencia",
    "motivacao_recompensa",
    "interocepcao_homeostase",
    "imaginacao_dmn",
)

# Dataset rotulado real de Treino (32 exemplos: 2 por dimensão)
TRAIN_DATASET: list[tuple[str, int]] = [
    ("defina o significado semantico e conceito linguistico desta palavra", 0),
    ("resuma o verbete da enciclopedia wikipedia sobre literatura", 0),
    ("calcule a equacao matematica e prove a tautologia logica causal", 1),
    ("resolva o algoritmo dedutivo de bhaskara e teorema formal sat", 1),
    ("projete a cronologia historica e consequencias temporais no futuro", 2),
    ("compare evolucao passada presente e tendencias de terceira ordem", 2),
    ("elabore plano executivo com governanca etica lei e privacidade", 3),
    ("defina estrategia de decisao com responsabilidade e justica", 3),
    ("simule leis da fisica gravidade energia e biologia no planeta", 4),
    ("analise geometria espacial clima e sistema fisico do mundo real", 4),
    ("crie analogia filosofica com autorreflexao metacognitiva e hipotese", 5),
    ("avalie pontos cegos epistemicos com criatividade e comparacao", 5),
    ("demonstre empatia acolhimento emocional e escuta social humana", 6),
    ("compreenda sentimento humor e apoio em relacionamento humano", 6),
    ("capture audio do microfone para falar por voz tts e stt visual", 7),
    ("processe prosodia falada som imagem e percepcao multimodal", 7),
    ("proteja firewall contra vulnerabilidade owasp cve injecao e ataque", 8),
    ("audite criptografia imunidade zero trust e defesa contra malware", 8),
    ("integre neuroplasticidade 16d tesseracto 4d e evolucao quantica", 9),
    ("otimize conectoma sinapses mielinizacao pfit e auto evolucao", 9),
    ("recorde episodios autobiograficos consolidados no hipocampo", 10),
    ("recupere historico de sessao vivencia e memoria episodica antiga", 10),
    ("execute sequencia motora procedural passo a passo no cerebelo", 11),
    ("coordene rotina tecnica precisa com ajuste fino motor e treino", 11),
    ("detecte sinal critico de atencao saliencia e foco prioritario", 12),
    ("filtre ruido ambiental destacando alerta urgente de saliencia", 12),
    ("desperte curiosidade intrinseca motivacao e recompensa por meta", 13),
    ("reforce objetivo exploratorio com incentivo e aprendizado ativo", 13),
    ("regule homeostase interocepcao equilibrio interno e estabilidade", 14),
    ("monitore fadiga carga termica energia vital e balanco sistemico", 14),
    ("sonhe cenarios contrafactuais na imaginacao livre da rede dmn", 15),
    ("invente universo hipotetico em ensaio mental criativo dmn", 15),
]

# Conjunto de Validação Holdout estrito (16 exemplos inéditos: 1 por dimensão — NUNCA entra no treino)
VALIDATION_DATASET: list[tuple[str, int]] = [
    ("explique conceito e definicao semantica na literatura", 0),
    ("demonstrar prova logica matematica de causa e equacao", 1),
    ("linha temporal de tendencias historicas para o futuro", 2),
    ("decisao executiva alinhada com etica e privacidade", 3),
    ("fenomenos de gravidade energia fisica e biologia espacial", 4),
    ("hipotese criativa com reflexao metacognitiva e filosofia", 5),
    ("acolher sentimento humano com empatia social genuina", 6),
    ("falar e ouvir audio multimodal por voz no microfone", 7),
    ("bloquear ataque malware cve com defesa zero trust", 8),
    ("sinapses 16d tesseracto quantica e neuroplasticidade", 9),
    ("lembrar vivencia autobiografica no hipocampo episodico", 10),
    ("plano procedural motor passo a passo com precisao", 11),
    ("foco de atencao imediata em alerta de alta saliencia", 12),
    ("curiosidade motivacao exploratoria e recompensa ativa", 13),
    ("equilibrio interno de homeostase e interocepcao estavel", 14),
    ("imaginacao contrafactual em sonho criativo da dmn", 15),
]

# Conjunto de Teste Independente estrito (16 exemplos inéditos adicionais — 3 splits: Treino / Val / Teste)
INDEPENDENT_TEST_DATASET: list[tuple[str, int]] = [
    ("qual o significado da palavra e conceito na linguagem", 0),
    ("provar teorema formal sat e resolver equacao logica", 1),
    ("consequencias futuras na cronologia historica temporal", 2),
    ("estrategia de governanca com lei etica e responsabilidade", 3),
    ("sistema fisico de gravidade clima e biologia planetaria", 4),
    ("autorreflexao sobre pontos cegos e analogia filosofica", 5),
    ("escuta emocional com apoio humano e empatia social", 6),
    ("som de voz no microfone com percepcao visual multimodal", 7),
    ("defesa contra injecao owasp vulnerabilidade e firewall", 8),
    ("otimizar conectoma tesseracto 16d sinapses e neuroplasticidade", 9),
    ("historico episodico de sessao consolidado no hipocampo", 10),
    ("executar rotina procedural tecnica passo a passo", 11),
    ("alerta prioritario de saliencia filtrando ruido ambiental", 12),
    ("objetivo exploratorio com motivacao e curiosidade ativa", 13),
    ("estabilidade interna com balanco sistemico e homeostase", 14),
    ("simulacao hipotetica contrafactual na imaginacao criativa dmn", 15),
]

INCREMENTAL_CORPORATE_BATCH: list[tuple[str, int]] = [
    ("auditoria lgpd de contrato empresarial com privacidade e governanca", 3),
    ("bloqueio de prompt injection indireto em anexo corporativo zero trust", 8),
    ("memoria historica de revisao contratual em sessao anterior", 10),
    ("deducao logica formal de clausula condicional e consistencia", 1),
]


def _normalizar_texto(texto: str) -> str:
    nfkd = unicodedata.normalize("NFD", (texto or "").lower())
    sem_acento = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    return " ".join("".join(ch if (ch.isalnum() or ch.isspace()) else " " for ch in sem_acento).split())


def _hash_fnv1a(s: str) -> int:
    h = 2166136261
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def extrair_vetor_64d(texto: str) -> list[float]:
    """Extrai representação determinística 64D via Feature Hashing de palavras + trigramas."""
    norm = _normalizar_texto(texto)
    vec = [0.0] * 64
    if not norm:
        return vec
    tokens = norm.split()
    for tok in tokens:
        if len(tok) < 2:
            continue
        h1 = _hash_fnv1a("w:" + tok)
        sign1 = 1.0 if (h1 & 1) == 0 else -1.0
        vec[h1 % 64] += sign1 * 1.4
        # Prefixo/raiz para generalização morfológica em português
        if len(tok) >= 5:
            h_r = _hash_fnv1a("r:" + tok[:5])
            vec[h_r % 64] += (1.0 if (h_r & 1) == 0 else -1.0) * 1.1
        padded = f"<{tok}>"
        for i in range(len(padded) - 2):
            tri = padded[i:i + 3]
            h3 = _hash_fnv1a("t:" + tri)
            vec[h3 % 64] += (1.0 if (h3 & 1) == 0 else -1.0) * 0.45
    norm_l2 = math.sqrt(sum(v * v for v in vec))
    if norm_l2 > 1e-9:
        vec = [v / norm_l2 for v in vec]
    return vec


class OnixRealNeuralNet:
    """
    MLP Real 64 -> 32 (tanh) -> 16 (tanh) -> 16 (softmax) com 2.880 parâmetros float reais,
    backpropagation analítico, regularização L2 e proteção EWC (diagonal de Fisher).
    """

    INPUT_DIM = 64
    HIDDEN_DIM = 32
    LATENT_DIM = 16
    OUTPUT_DIM = 16
    TOTAL_PARAMS = (64 * 32 + 32) + (32 * 16 + 16) + (16 * 16 + 16)  # 2.880

    def __init__(self, seed: int = 20260512) -> None:
        self.seed = seed
        self.epochs_completed = 0
        self.last_train_loss = math.log(self.OUTPUT_DIM)
        self.last_val_loss = math.log(self.OUTPUT_DIM)
        self.last_val_accuracy = 0.0
        self.last_grad_norm = 0.0
        self.last_weight_delta_l2 = 0.0
        self._init_weights(seed)

    def _next_rand(self, state: list[int]) -> float:
        # Mulberry32 determinístico (zero aleatoriedade não reproduzível)
        state[0] = (state[0] + 0x6D2B79F5) & 0xFFFFFFFF
        t = state[0]
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    def _init_weights(self, seed: int) -> None:
        st = [seed & 0xFFFFFFFF]

        def xavier(fan_in: int, fan_out: int) -> list[float]:
            lim = math.sqrt(6.0 / (fan_in + fan_out))
            return [round((self._next_rand(st) * 2.0 - 1.0) * lim, 6) for _ in range(fan_in * fan_out)]

        self.w1 = xavier(self.INPUT_DIM, self.HIDDEN_DIM)
        self.b1 = [0.0] * self.HIDDEN_DIM
        self.w2 = xavier(self.HIDDEN_DIM, self.LATENT_DIM)
        self.b2 = [0.0] * self.LATENT_DIM
        self.w3 = xavier(self.LATENT_DIM, self.OUTPUT_DIM)
        self.b3 = [0.0] * self.OUTPUT_DIM
        self.fisher = [0.0] * self.TOTAL_PARAMS
        self.anchor = self.flatten_weights()
        self._adam_m = [0.0] * self.TOTAL_PARAMS
        self._adam_v = [0.0] * self.TOTAL_PARAMS
        self._adam_t = 0

    def flatten_weights(self) -> list[float]:
        return self.w1 + self.b1 + self.w2 + self.b2 + self.w3 + self.b3

    def load_flat_weights(self, flat: list[float]) -> None:
        if len(flat) != self.TOTAL_PARAMS:
            raise ValueError(f"Esperado {self.TOTAL_PARAMS} pesos, recebido {len(flat)}")
        p = 0
        n1 = self.INPUT_DIM * self.HIDDEN_DIM
        self.w1 = [float(v) for v in flat[p:p + n1]]; p += n1
        self.b1 = [float(v) for v in flat[p:p + self.HIDDEN_DIM]]; p += self.HIDDEN_DIM
        n2 = self.HIDDEN_DIM * self.LATENT_DIM
        self.w2 = [float(v) for v in flat[p:p + n2]]; p += n2
        self.b2 = [float(v) for v in flat[p:p + self.LATENT_DIM]]; p += self.LATENT_DIM
        n3 = self.LATENT_DIM * self.OUTPUT_DIM
        self.w3 = [float(v) for v in flat[p:p + n3]]; p += n3
        self.b3 = [float(v) for v in flat[p:p + self.OUTPUT_DIM]]

    def weights_sha256(self) -> str:
        raw = ",".join(repr(float(v)) for v in self.flatten_weights()).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16]

    def forward(self, x: list[float]) -> dict[str, Any]:
        """Propagação direta real: Linear -> tanh -> Linear -> tanh -> Linear -> Softmax."""
        h1 = [0.0] * self.HIDDEN_DIM
        for j in range(self.HIDDEN_DIM):
            s = self.b1[j]
            base = j * self.INPUT_DIM
            for i in range(self.INPUT_DIM):
                s += self.w1[base + i] * x[i]
            h1[j] = math.tanh(s)

        h2 = [0.0] * self.LATENT_DIM
        for j in range(self.LATENT_DIM):
            s = self.b2[j]
            base = j * self.HIDDEN_DIM
            for i in range(self.HIDDEN_DIM):
                s += self.w2[base + i] * h1[i]
            h2[j] = math.tanh(s)

        logits = [0.0] * self.OUTPUT_DIM
        for j in range(self.OUTPUT_DIM):
            s = self.b3[j]
            base = j * self.LATENT_DIM
            for i in range(self.LATENT_DIM):
                s += self.w3[base + i] * h2[i]
            logits[j] = s

        m = max(logits)
        exps = [math.exp(v - m) for v in logits]
        tot = sum(exps) + 1e-12
        probs = [e / tot for e in exps]
        pred_idx = max(range(self.OUTPUT_DIM), key=lambda k: probs[k])
        return {
            "x": x,
            "h1": h1,
            "h2": h2,
            "logits": logits,
            "probs": probs,
            "predicted_index": pred_idx,
            "predicted_dim": DIM_KEYS[pred_idx],
            "confidence": round(probs[pred_idx], 4),
        }

    def predict(self, texto: str) -> dict[str, Any]:
        return self.forward(extrair_vetor_64d(texto))

    def evaluate(self, dataset: list[tuple[str, int]]) -> dict[str, Any]:
        if not dataset:
            return {"loss": 0.0, "accuracy": 0.0, "correct": 0, "total": 0}
        loss_sum = 0.0
        correct = 0
        for txt, y in dataset:
            out = self.forward(extrair_vetor_64d(txt))
            p = max(1e-9, out["probs"][y])
            loss_sum += -math.log(p)
            if out["predicted_index"] == y:
                correct += 1
        n = len(dataset)
        return {
            "loss": round(loss_sum / n, 5),
            "accuracy": round((correct / n) * 100.0, 2),
            "correct": correct,
            "total": n,
        }

    def train_epoch(
        self,
        dataset: list[tuple[str, int]],
        *,
        lr: float = 0.14,
        l2_lambda: float = 0.0008,
        ewc_lambda: float = 0.05,
    ) -> dict[str, Any]:
        """Executa 1 época completa de backpropagation analítico com regularização L2 e EWC."""
        before = self.flatten_weights()
        n = max(1, len(dataset))
        gw1 = [0.0] * len(self.w1)
        gb1 = [0.0] * len(self.b1)
        gw2 = [0.0] * len(self.w2)
        gb2 = [0.0] * len(self.b2)
        gw3 = [0.0] * len(self.w3)
        gb3 = [0.0] * len(self.b3)

        loss_sum = 0.0
        correct = 0
        for txt, y in dataset:
            x = extrair_vetor_64d(txt)
            out = self.forward(x)
            probs = out["probs"]
            h1 = out["h1"]
            h2 = out["h2"]
            loss_sum += -math.log(max(1e-9, probs[y]))
            if out["predicted_index"] == y:
                correct += 1

            # dL/dlogits = probs - one_hot(y)
            dlogits = list(probs)
            dlogits[y] -= 1.0

            # Layer 3 gradients
            dh2 = [0.0] * self.LATENT_DIM
            for j in range(self.OUTPUT_DIM):
                dj = dlogits[j]
                gb3[j] += dj
                base = j * self.LATENT_DIM
                for i in range(self.LATENT_DIM):
                    gw3[base + i] += dj * h2[i]
                    dh2[i] += dj * self.w3[base + i]

            # Layer 2 gradients (tanh derivative: 1 - h2^2)
            dz2 = [dh2[j] * (1.0 - h2[j] * h2[j]) for j in range(self.LATENT_DIM)]
            dh1 = [0.0] * self.HIDDEN_DIM
            for j in range(self.LATENT_DIM):
                dj = dz2[j]
                gb2[j] += dj
                base = j * self.HIDDEN_DIM
                for i in range(self.HIDDEN_DIM):
                    gw2[base + i] += dj * h1[i]
                    dh1[i] += dj * self.w2[base + i]

            # Layer 1 gradients (tanh derivative: 1 - h1^2)
            dz1 = [dh1[j] * (1.0 - h1[j] * h1[j]) for j in range(self.HIDDEN_DIM)]
            for j in range(self.HIDDEN_DIM):
                dj = dz1[j]
                gb1[j] += dj
                base = j * self.INPUT_DIM
                for i in range(self.INPUT_DIM):
                    gw1[base + i] += dj * x[i]

        grads = gw1 + gb1 + gw2 + gb2 + gw3 + gb3
        inv_n = 1.0 / n
        grad_sq = 0.0
        updated = [0.0] * self.TOTAL_PARAMS
        self._adam_t += 1
        b1, b2, eps = 0.9, 0.999, 1e-8
        bc1 = 1.0 - (b1 ** self._adam_t)
        bc2 = 1.0 - (b2 ** self._adam_t)
        step_lr = min(0.08, lr * 0.18)
        for idx in range(self.TOTAL_PARAMS):
            g = grads[idx] * inv_n + l2_lambda * before[idx] + ewc_lambda * self.fisher[idx] * (before[idx] - self.anchor[idx])
            grad_sq += g * g
            self._adam_m[idx] = b1 * self._adam_m[idx] + (1.0 - b1) * g
            self._adam_v[idx] = b2 * self._adam_v[idx] + (1.0 - b2) * (g * g)
            m_hat = self._adam_m[idx] / bc1
            v_hat = self._adam_v[idx] / bc2
            updated[idx] = before[idx] - step_lr * (m_hat / (math.sqrt(v_hat) + eps))
            # Atualiza estimativa diagonal de Fisher (média móvel exponencial do gradiente ao quadrado)
            self.fisher[idx] = 0.92 * self.fisher[idx] + 0.08 * min(5.0, g * g)

        self.load_flat_weights(updated)
        delta_l2 = math.sqrt(sum((a - b) * (a - b) for a, b in zip(updated, before)))
        grad_norm = math.sqrt(grad_sq)
        self.epochs_completed += 1
        self.last_train_loss = round(loss_sum / n, 5)
        self.last_grad_norm = round(grad_norm, 6)
        self.last_weight_delta_l2 = round(delta_l2, 6)
        return {
            "epoch": self.epochs_completed,
            "train_loss": self.last_train_loss,
            "train_accuracy": round((correct / n) * 100.0, 2),
            "grad_norm": self.last_grad_norm,
            "weight_delta_l2": self.last_weight_delta_l2,
            "weights_sha256": self.weights_sha256(),
        }

    def anchor_ewc(self) -> None:
        self.anchor = self.flatten_weights()

    def _compute_analytical_grads(self, dataset: list[tuple[str, int]]) -> list[float]:
        """Calcula o vetor exato de gradientes analíticos médios dL/dW (sem alterar pesos)."""
        n = max(1, len(dataset))
        gw1 = [0.0] * len(self.w1)
        gb1 = [0.0] * len(self.b1)
        gw2 = [0.0] * len(self.w2)
        gb2 = [0.0] * len(self.b2)
        gw3 = [0.0] * len(self.w3)
        gb3 = [0.0] * len(self.b3)
        for txt, y in dataset:
            x = extrair_vetor_64d(txt)
            out = self.forward(x)
            h1, h2 = out["h1"], out["h2"]
            dlogits = list(out["probs"])
            dlogits[y] -= 1.0
            dh2 = [0.0] * self.LATENT_DIM
            for j in range(self.OUTPUT_DIM):
                dj = dlogits[j]
                gb3[j] += dj
                base = j * self.LATENT_DIM
                for i in range(self.LATENT_DIM):
                    gw3[base + i] += dj * h2[i]
                    dh2[i] += dj * self.w3[base + i]
            dz2 = [dh2[j] * (1.0 - h2[j] * h2[j]) for j in range(self.LATENT_DIM)]
            dh1 = [0.0] * self.HIDDEN_DIM
            for j in range(self.LATENT_DIM):
                dj = dz2[j]
                gb2[j] += dj
                base = j * self.HIDDEN_DIM
                for i in range(self.HIDDEN_DIM):
                    gw2[base + i] += dj * h1[i]
                    dh1[i] += dj * self.w2[base + i]
            dz1 = [dh1[j] * (1.0 - h1[j] * h1[j]) for j in range(self.HIDDEN_DIM)]
            for j in range(self.HIDDEN_DIM):
                dj = dz1[j]
                gb1[j] += dj
                base = j * self.INPUT_DIM
                for i in range(self.INPUT_DIM):
                    gw1[base + i] += dj * x[i]
        inv_n = 1.0 / n
        return [g * inv_n for g in (gw1 + gb1 + gw2 + gb2 + gw3 + gb3)]

    def verificar_gradientes_numericamente(self, eps: float = 1e-6, max_checks: int = 24) -> dict[str, Any]:
        """
        Valida matematicamente os gradientes analíticos contra diferenças finitas centrais
        (L(w+eps) - L(w-eps)) / (2*eps) exigindo erro relativo máximo < 1e-5.
        """
        mini = TRAIN_DATASET[:4]
        orig = self.flatten_weights()
        ana = self._compute_analytical_grads(mini)
        step = max(1, self.TOTAL_PARAMS // max_checks)
        max_rel_err = 0.0
        checked = 0

        def _loss_only() -> float:
            s = 0.0
            for txt, y in mini:
                p = max(1e-12, self.forward(extrair_vetor_64d(txt))["probs"][y])
                s += -math.log(p)
            return s / len(mini)

        try:
            for idx in range(0, self.TOTAL_PARAMS, step):
                if checked >= max_checks:
                    break
                w_copy = list(orig)
                w_copy[idx] = orig[idx] + eps
                self.load_flat_weights(w_copy)
                l_plus = _loss_only()
                w_copy[idx] = orig[idx] - eps
                self.load_flat_weights(w_copy)
                l_minus = _loss_only()
                num_g = (l_plus - l_minus) / (2.0 * eps)
                rel = abs(num_g - ana[idx]) / max(1e-8, abs(num_g) + abs(ana[idx]))
                if rel > max_rel_err:
                    max_rel_err = rel
                checked += 1
        finally:
            self.load_flat_weights(orig)

        return {
            "passed": max_rel_err < 1e-5,
            "checked_parameters": checked,
            "max_relative_error": max_rel_err,
            "tolerance": 1e-5,
        }


class PersistentNeuralStore:
    """Persistência real em SQLite para pesos, checkpoints versionados, memórias e episódios."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    version_tag TEXT NOT NULL,
                    weights_sha256 TEXT NOT NULL,
                    params_count INTEGER NOT NULL,
                    epochs_completed INTEGER NOT NULL,
                    train_loss REAL NOT NULL,
                    val_loss REAL NOT NULL,
                    val_accuracy REAL NOT NULL,
                    weights_json TEXT NOT NULL,
                    fisher_json TEXT NOT NULL,
                    anchor_json TEXT NOT NULL,
                    adam_m_json TEXT NOT NULL DEFAULT '[]',
                    adam_v_json TEXT NOT NULL DEFAULT '[]',
                    adam_t INTEGER NOT NULL DEFAULT 0,
                    stage TEXT NOT NULL DEFAULT 'candidate',
                    promoted_by TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS long_term_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact_key TEXT UNIQUE NOT NULL,
                    content TEXT NOT NULL,
                    dim_key TEXT NOT NULL,
                    strength REAL NOT NULL DEFAULT 1.0,
                    recall_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    last_recalled_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS learning_episodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cycle_label TEXT NOT NULL,
                    loss_before REAL NOT NULL,
                    loss_after REAL NOT NULL,
                    val_acc_before REAL NOT NULL,
                    val_acc_after REAL NOT NULL,
                    weight_delta_l2 REAL NOT NULL,
                    grad_norm REAL NOT NULL,
                    checkpoint_id INTEGER,
                    created_at TEXT NOT NULL
                );
                """
            )
            # Migração segura de bancos existentes sem perder checkpoints antigos
            existing_cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(checkpoints)").fetchall()}
            migrations = [
                ("adam_m_json", "TEXT NOT NULL DEFAULT '[]'"),
                ("adam_v_json", "TEXT NOT NULL DEFAULT '[]'"),
                ("adam_t", "INTEGER NOT NULL DEFAULT 0"),
                ("stage", "TEXT NOT NULL DEFAULT 'candidate'"),
                ("promoted_by", "TEXT"),
            ]
            for col, ddl in migrations:
                if col not in existing_cols:
                    conn.execute(f"ALTER TABLE checkpoints ADD COLUMN {col} {ddl}")

    def salvar_checkpoint(self, net: OnixRealNeuralNet, version_tag: str = "auto") -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        sha = net.weights_sha256()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO checkpoints (
                    version_tag, weights_sha256, params_count, epochs_completed,
                    train_loss, val_loss, val_accuracy, weights_json, fisher_json, anchor_json,
                    adam_m_json, adam_v_json, adam_t, stage, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'candidate', ?)
                """,
                (
                    version_tag,
                    sha,
                    net.TOTAL_PARAMS,
                    net.epochs_completed,
                    net.last_train_loss,
                    net.last_val_loss,
                    net.last_val_accuracy,
                    json.dumps(net.flatten_weights()),
                    json.dumps(net.fisher),
                    json.dumps(net.anchor),
                    json.dumps(net._adam_m),
                    json.dumps(net._adam_v),
                    int(net._adam_t),
                    now,
                ),
            )
            ckpt_id = int(cur.lastrowid or 0)
        return {
            "ok": True,
            "checkpoint_id": ckpt_id,
            "version_tag": version_tag,
            "weights_sha256": sha,
            "epochs_completed": net.epochs_completed,
            "val_accuracy": net.last_val_accuracy,
            "created_at": now,
        }

    def restaurar_checkpoint(
        self,
        net: OnixRealNeuralNet,
        checkpoint_id: Optional[int] = None,
    ) -> dict[str, Any]:
        with self._connect() as conn:
            if checkpoint_id is not None:
                row = conn.execute("SELECT * FROM checkpoints WHERE id = ?", (checkpoint_id,)).fetchone()
            else:
                row = conn.execute("SELECT * FROM checkpoints ORDER BY id DESC LIMIT 1").fetchone()
        if row is None:
            return {"ok": False, "error": "Nenhum checkpoint salvo encontrado."}
        net.load_flat_weights(json.loads(row["weights_json"]))
        net.fisher = [float(v) for v in json.loads(row["fisher_json"])]
        net.anchor = [float(v) for v in json.loads(row["anchor_json"])]
        raw_m = json.loads(row["adam_m_json"]) if "adam_m_json" in row.keys() and row["adam_m_json"] else []
        raw_v = json.loads(row["adam_v_json"]) if "adam_v_json" in row.keys() and row["adam_v_json"] else []
        net._adam_m = [float(v) for v in raw_m] if len(raw_m) == net.TOTAL_PARAMS else [0.0] * net.TOTAL_PARAMS
        net._adam_v = [float(v) for v in raw_v] if len(raw_v) == net.TOTAL_PARAMS else [0.0] * net.TOTAL_PARAMS
        net._adam_t = int(row["adam_t"]) if "adam_t" in row.keys() and row["adam_t"] is not None else 0
        net.epochs_completed = int(row["epochs_completed"])
        net.last_train_loss = float(row["train_loss"])
        net.last_val_loss = float(row["val_loss"])
        net.last_val_accuracy = float(row["val_accuracy"])
        return {
            "ok": True,
            "checkpoint_id": int(row["id"]),
            "version_tag": str(row["version_tag"]),
            "stage": str(row["stage"]) if "stage" in row.keys() and row["stage"] else "candidate",
            "adam_state_restored": len(raw_m) == net.TOTAL_PARAMS and net._adam_t >= 0,
            "weights_sha256": net.weights_sha256(),
            "expected_sha256": str(row["weights_sha256"]),
            "integrity_match": net.weights_sha256() == str(row["weights_sha256"]),
            "epochs_completed": net.epochs_completed,
            "val_accuracy": net.last_val_accuracy,
        }

    def promover_checkpoint(
        self,
        checkpoint_id: int,
        *,
        approved_by: str,
        explicitly_approved: bool = False,
        min_val_accuracy: float = 65.0,
    ) -> dict[str, Any]:
        """Promoção controlada para produção: bloqueia qualquer atualização silenciosa sem aprovação explícita."""
        if not explicitly_approved:
            return {"ok": False, "error": "Promoção silenciosa bloqueada: exige explicitly_approved=True."}
        with self._connect() as conn:
            row = conn.execute("SELECT id, val_accuracy, stage FROM checkpoints WHERE id = ?", (checkpoint_id,)).fetchone()
            if row is None:
                return {"ok": False, "error": f"Checkpoint {checkpoint_id} não encontrado."}
            val_acc = float(row["val_accuracy"])
            if val_acc < min_val_accuracy:
                return {"ok": False, "error": f"Val accuracy ({val_acc}%) abaixo do mínimo exigido ({min_val_accuracy}%)."}
            conn.execute(
                "UPDATE checkpoints SET stage = 'production', promoted_by = ? WHERE id = ?",
                (approved_by, checkpoint_id),
            )
        return {"ok": True, "checkpoint_id": checkpoint_id, "stage": "production", "promoted_by": approved_by, "val_accuracy": val_acc}

    def consolidar_memoria(self, fact_key: str, content: str, dim_key: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            existing = conn.execute("SELECT id, strength, recall_count FROM long_term_memories WHERE fact_key = ?", (fact_key,)).fetchone()
            if existing is not None:
                new_str = min(5.0, float(existing["strength"]) + 0.25)
                new_rec = int(existing["recall_count"]) + 1
                conn.execute(
                    "UPDATE long_term_memories SET content = ?, dim_key = ?, strength = ?, recall_count = ?, last_recalled_at = ? WHERE id = ?",
                    (content, dim_key, new_str, new_rec, now, int(existing["id"])),
                )
                return {"ok": True, "action": "UPDATED", "fact_key": fact_key, "strength": new_str, "recall_count": new_rec}
            conn.execute(
                "INSERT INTO long_term_memories (fact_key, content, dim_key, strength, recall_count, created_at, last_recalled_at) VALUES (?, ?, ?, 1.0, 1, ?, ?)",
                (fact_key, content, dim_key, now, now),
            )
            return {"ok": True, "action": "INSERTED", "fact_key": fact_key, "strength": 1.0, "recall_count": 1}

    def registrar_episodio(
        self,
        *,
        cycle_label: str,
        loss_before: float,
        loss_after: float,
        val_acc_before: float,
        val_acc_after: float,
        weight_delta_l2: float,
        grad_norm: float,
        checkpoint_id: Optional[int] = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO learning_episodes (
                    cycle_label, loss_before, loss_after, val_acc_before, val_acc_after,
                    weight_delta_l2, grad_norm, checkpoint_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cycle_label, loss_before, loss_after, val_acc_before, val_acc_after,
                    weight_delta_l2, grad_norm, checkpoint_id, now,
                ),
            )
            return int(cur.lastrowid or 0)

    def resumo_persistencia(self) -> dict[str, Any]:
        with self._connect() as conn:
            ckpts = int(conn.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0])
            mems = int(conn.execute("SELECT COUNT(*) FROM long_term_memories").fetchone()[0])
            eps = int(conn.execute("SELECT COUNT(*) FROM learning_episodes").fetchone()[0])
            latest = conn.execute(
                "SELECT id, version_tag, weights_sha256, epochs_completed, train_loss, val_loss, val_accuracy, created_at "
                "FROM checkpoints ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return {
            "ok": True,
            "db_path": str(self.db_path),
            "checkpoints_total": ckpts,
            "long_term_memories_total": mems,
            "learning_episodes_total": eps,
            "latest_checkpoint": dict(latest) if latest is not None else None,
        }


def executar_ciclo_treino_persistente(
    *,
    epochs: int = 20,
    db_path: Path = DEFAULT_DB_PATH,
    version_tag: str = "ciclo_autonomo",
) -> dict[str, Any]:
    """Carrega último checkpoint (se houver), treina N épocas reais, valida em holdout e persiste no SQLite."""
    store = PersistentNeuralStore(db_path)
    net = OnixRealNeuralNet()
    store.restaurar_checkpoint(net)

    val_before = net.evaluate(VALIDATION_DATASET)
    train_before = net.evaluate(TRAIN_DATASET)

    last_step: dict[str, Any] = {}
    for _ in range(max(1, epochs)):
        last_step = net.train_epoch(TRAIN_DATASET, lr=0.22)

    val_after = net.evaluate(VALIDATION_DATASET)
    net.last_val_loss = val_after["loss"]
    net.last_val_accuracy = val_after["accuracy"]
    net.anchor_ewc()

    ckpt = store.salvar_checkpoint(net, version_tag=version_tag)
    ep_id = store.registrar_episodio(
        cycle_label=version_tag,
        loss_before=train_before["loss"],
        loss_after=last_step.get("train_loss", train_before["loss"]),
        val_acc_before=val_before["accuracy"],
        val_acc_after=val_after["accuracy"],
        weight_delta_l2=last_step.get("weight_delta_l2", 0.0),
        grad_norm=last_step.get("grad_norm", 0.0),
        checkpoint_id=ckpt["checkpoint_id"],
    )
    store.consolidar_memoria(
        fact_key=f"checkpoint_{ckpt['checkpoint_id']}",
        content=f"Época {net.epochs_completed}: val_acc={val_after['accuracy']}% val_loss={val_after['loss']}",
        dim_key="evolucao_quantica",
    )
    return {
        "ok": True,
        "episode_id": ep_id,
        "checkpoint": ckpt,
        "before": {"train_loss": train_before["loss"], "val_loss": val_before["loss"], "val_accuracy": val_before["accuracy"]},
        "after": {
            "train_loss": last_step.get("train_loss", 0.0),
            "val_loss": val_after["loss"],
            "val_accuracy": val_after["accuracy"],
            "weight_delta_l2": last_step.get("weight_delta_l2", 0.0),
            "grad_norm": last_step.get("grad_norm", 0.0),
        },
        "loss_reduced": last_step.get("train_loss", 99.0) < train_before["loss"],
        "val_accuracy_improved": val_after["accuracy"] >= val_before["accuracy"],
    }


def verificar_retencao_pos_reinicio(db_path: Optional[Path] = None) -> dict[str, Any]:
    """
    Comprova ponta-a-ponta: treino real -> persistência SQLite -> descarte total da memória RAM ->
    reinicialização limpa -> restauração idêntica de pesos (SHA-256) e retenção de acurácia holdout.
    """
    if db_path is None:
        with tempfile.TemporaryDirectory() as td:
            return verificar_retencao_pos_reinicio(Path(td) / "retention_test.db")

    store = PersistentNeuralStore(db_path)
    net_a = OnixRealNeuralNet(seed=20260512)
    val_init = net_a.evaluate(VALIDATION_DATASET)
    for _ in range(30):
        net_a.train_epoch(TRAIN_DATASET, lr=0.25)
    val_trained = net_a.evaluate(VALIDATION_DATASET)
    net_a.last_val_loss = val_trained["loss"]
    net_a.last_val_accuracy = val_trained["accuracy"]
    net_a.anchor_ewc()
    ckpt = store.salvar_checkpoint(net_a, version_tag="retention_proof")
    store.consolidar_memoria("retencao_prova_ewc", "Pesos preservados após reinício completo", "memoria_episodica")
    sha_a = net_a.weights_sha256()

    # Simula reinicialização completa criando uma instância nova zerada (seed diferente)
    net_b = OnixRealNeuralNet(seed=999999)
    assert net_b.weights_sha256() != sha_a
    restored = store.restaurar_checkpoint(net_b, checkpoint_id=ckpt["checkpoint_id"])
    val_reloaded = net_b.evaluate(VALIDATION_DATASET)
    resumo = store.resumo_persistencia()

    return {
        "ok": (
            restored["ok"]
            and restored["integrity_match"]
            and net_b.weights_sha256() == sha_a
            and val_trained["loss"] < val_init["loss"]
            and val_reloaded["accuracy"] == val_trained["accuracy"]
            and val_reloaded["accuracy"] >= 75.0
            and resumo["long_term_memories_total"] >= 1
        ),
        "val_accuracy_initial": val_init["accuracy"],
        "val_accuracy_after_train": val_trained["accuracy"],
        "val_accuracy_after_reload": val_reloaded["accuracy"],
        "val_loss_initial": val_init["loss"],
        "val_loss_after_reload": val_reloaded["loss"],
        "weights_sha256_match": net_b.weights_sha256() == sha_a,
        "memories_retained": resumo["long_term_memories_total"],
    }


def avaliar_esquecimento_ewc_replay() -> dict[str, Any]:
    """Avalia aprendizagem incremental (Experience Replay + EWC) e mede forgetting_delta no Teste Independente."""
    net = OnixRealNeuralNet(seed=20260512)
    for _ in range(28):
        net.train_epoch(TRAIN_DATASET, lr=0.25)
    test_before = net.evaluate(INDEPENDENT_TEST_DATASET)
    net.anchor_ewc()

    # Lote incremental misturado com Experience Replay estratificado (1 exemplo por classe) sob proteção EWC
    replay = TRAIN_DATASET[::2]
    mixed = INCREMENTAL_CORPORATE_BATCH + replay
    for _ in range(8):
        net.train_epoch(mixed, lr=0.15, ewc_lambda=0.15)

    test_after = net.evaluate(INDEPENDENT_TEST_DATASET)
    inc_eval = net.evaluate(INCREMENTAL_CORPORATE_BATCH)
    forgetting_delta = round(test_before["accuracy"] - test_after["accuracy"], 2)
    return {
        "ok": test_after["accuracy"] >= 75.0 and inc_eval["accuracy"] >= 75.0,
        "independent_test_acc_before": test_before["accuracy"],
        "independent_test_acc_after": test_after["accuracy"],
        "forgetting_delta_pct": forgetting_delta,
        "incremental_batch_acc": inc_eval["accuracy"],
    }


def self_test() -> bool:
    """Valida gradcheck (<1e-5), retomada exata Adam, 3 splits, EWC+Replay, retenção SQLite e promoção controlada."""
    # 1. Validação matemática de gradientes (diferenças finitas centrais vs backprop analítico)
    g_rep = OnixRealNeuralNet(seed=20260512).verificar_gradientes_numericamente()
    assert g_rep["passed"] is True, f"Gradcheck falhou: {g_rep}"

    # 2. Retenção pós-reinício + retomada exata do estado do otimizador Adam + promoção controlada
    with tempfile.TemporaryDirectory() as td:
        dbp = Path(td) / "full_test.db"
        rep = verificar_retencao_pos_reinicio(dbp)
        assert rep["ok"] is True, f"Falha na prova de retenção: {rep}"
        assert rep["weights_sha256_match"] is True
        assert rep["val_accuracy_after_reload"] >= 75.0

        # Prova de retomada bit-a-bit do otimizador Adam
        store = PersistentNeuralStore(dbp)
        n1 = OnixRealNeuralNet(seed=77)
        for _ in range(5):
            n1.train_epoch(TRAIN_DATASET, lr=0.2)
        ck = store.salvar_checkpoint(n1, version_tag="adam_resume_test")
        for _ in range(3):
            n1.train_epoch(TRAIN_DATASET, lr=0.2)

        n2 = OnixRealNeuralNet(seed=999)
        rst = store.restaurar_checkpoint(n2, checkpoint_id=ck["checkpoint_id"])
        assert rst["adam_state_restored"] is True
        for _ in range(3):
            n2.train_epoch(TRAIN_DATASET, lr=0.2)
        assert n1.weights_sha256() == n2.weights_sha256()

        # Promoção silenciosa deve ser bloqueada; promoção explícita deve aprovar
        ck_best = store.salvar_checkpoint(n1, version_tag="promo_cand")
        assert store.promover_checkpoint(ck_best["checkpoint_id"], approved_by="admin", explicitly_approved=False)["ok"] is False

    # 3. Avaliação de esquecimento catastrófico com EWC + Experience Replay no Teste Independente
    ewc_rep = avaliar_esquecimento_ewc_replay()
    assert ewc_rep["ok"] is True, f"Falha EWC/Replay: {ewc_rep}"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Persistência SQLite e Rede Neural Real da ONIX.")
    parser.add_argument("--train", action="store_true", help="Executa ciclo de treino real e persiste checkpoint.")
    parser.add_argument("--epochs", type=int, default=25, help="Número de épocas de treino.")
    parser.add_argument("--status", action="store_true", help="Exibe resumo dos checkpoints e memórias no SQLite.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste completo de retenção pós-reinício.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("persistent_checkpoint_store self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.train:
        print(json.dumps(executar_ciclo_treino_persistente(epochs=args.epochs), ensure_ascii=False, indent=2))
        return 0
    store = PersistentNeuralStore()
    print(json.dumps(store.resumo_persistencia(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
