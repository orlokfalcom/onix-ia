#!/usr/bin/env python3
"""
ONIX v6.0 — Orquestrador de Auto-Treinamento Adaptativo com Promotion Gate
(auto_training_orchestrator_v6.py)

Evolui o auto-treinamento da ONIX para um pipeline científico e auditável em produção
(100% Python stdlib + SQLite):
  1. Hard-Example Mining & Active Learning: avalia a MLP real (64->32->16->16) na validação
     e identifica as dimensões (D0..D15) com maior erro/entropia preditiva para reforço;
  2. Currículo Dinâmico sem Data Leakage: combina TRAIN_DATASET + exemplos dirigidos às
     dimensões difíceis (pool de aumento + lote incremental), mantendo VALIDATION_DATASET
     e INDEPENDENT_TEST_DATASET estritamente isolados;
  3. Cosine Annealing LR Schedule + Early Stopping + Best-Weight Snapshot em memória;
  4. Regularização EWC (Fisher Diagonal) + Replay Estratificado contra esquecimento catastrófico;
  5. Promotion Gate com Rollback Automático: só promove novo checkpoint em produção se
     `val_acc` e `independent_test_acc` não regredirem e `forgetting_delta <= 5.0%`;
  6. Histórico versionado de experimentos na tabela SQLite `auto_training_runs`.

Uso CLI:
  python onix/skills/auto_training_orchestrator_v6.py --run --epochs 18
  python onix/skills/auto_training_orchestrator_v6.py --history
  python onix/skills/auto_training_orchestrator_v6.py --test
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import math
import sqlite3
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
DEFAULT_DB_PATH = MEMORY_DIR / "onix_neural_state.db"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

from persistent_checkpoint_store import (  # type: ignore[import-not-found]
    DIM_KEYS,
    INCREMENTAL_CORPORATE_BATCH,
    INDEPENDENT_TEST_DATASET,
    OnixRealNeuralNet,
    PersistentNeuralStore,
    TRAIN_DATASET,
    VALIDATION_DATASET,
)

# Exemplos complementares rotulados (sem sobreposição com validação ou teste independente)
CURRICULUM_AUGMENTATION_POOL: list[tuple[str, int]] = [
    ("significado lexico de termo tecnico e definicao enciclopedica clara", 0),
    ("vocabulario linguistico conceito gramatical e interpretacao textual", 0),
    ("prova dedutiva formal de implicacao logica e resolucao de equacao", 1),
    ("silogismo aritmetico inferencia matematica e verificacao booleana", 1),
    ("previsao temporal de segunda ordem e linha historica de eventos", 2),
    ("evolucao cronologica de ciclos passados e cenarios prospectivos", 2),
    ("projecao cronologica de mudancas futuras e tendencias de longo prazo", 2),
    ("conformidade etica lgpd governanca corporativa e privacidade de dados", 3),
    ("politica organizacional de responsabilidade transparencia e diretriz", 3),
    ("mecanica classica gravidade termodinamica energia e sistema biologico", 4),
    ("fenomenos naturais de fisica celeste ecossistema materia e espaco", 4),
    ("dinamica gravitacional energia cinetica biosfera e fenomenos espaciais", 4),
    ("revisao metacognitiva de hipoteses pontos cegos e analogia estrutural", 5),
    ("reflexao filosofica sobre vieses cognitivos e sintese criativa", 5),
    ("escuta empatica acolhimento emocional e teoria da mente social", 6),
    ("compreender sentimentos humanos relacoes afetivas e apoio genuino", 6),
    ("transcricao de audio voz microfone prosodia e percepcao multimodal", 7),
    ("fala sintetica reconhecimento vocal sinais sonoros e visao integrada", 7),
    ("deteccao de intrusao firewall zero trust bloqueio de exploit e malware", 8),
    ("mitigacao de vulnerabilidades ataque cibernetico cve defesa e escudo", 8),
    ("contencao imediata contra invasao ransomware virus e ameaça zero trust", 8),
    ("plasticidade sinaptica conectoma 16d tesseracto e consolidacao ewc", 9),
    ("evolucao quantica neural amplificacao de sinapses e mielinizacao", 9),
    ("recuperacao de episodio passado no hipocampo e memoria autobiografica", 10),
    ("lembrancas vividas contexto historico pessoal e recordacao episodica", 10),
    ("plano procedural executavel passo a passo com ajuste motor fino", 11),
    ("automacao de rotina tecnica precisa coordenacao motora e execucao", 11),
    ("priorizacao imediata de alerta critico de alta saliencia no sinal", 12),
    ("foco seletivo atencional filtragem de ruido e vigilia imediata", 12),
    ("curiosidade intrinseca exploratoria recompensa dopaminergica e meta", 13),
    ("motivacao ativa para aprender desafios objetivos e exploracao", 13),
    ("regulacao homeostatica equilibrio termico interocepcao e estabilidade", 14),
    ("balanco sistemico interno monitoramento vital e autorregulacao", 14),
    ("simulacao mental contrafactual criativa na rede de modo padrao dmn", 15),
    ("devaneio imaginativo cenarios hipoteticos e ensaio mental criativo", 15),
]


def _snapshot_net(net: OnixRealNeuralNet) -> dict[str, Any]:
    return {
        "weights": list(net.flatten_weights()),
        "fisher": list(net.fisher),
        "anchor": list(net.anchor),
        "adam_m": list(net._adam_m),
        "adam_v": list(net._adam_v),
        "adam_t": int(net._adam_t),
        "epochs_completed": int(net.epochs_completed),
        "last_train_loss": float(net.last_train_loss),
        "last_val_loss": float(net.last_val_loss),
        "last_val_accuracy": float(net.last_val_accuracy),
    }


def _restore_net(net: OnixRealNeuralNet, snap: dict[str, Any]) -> None:
    net.load_flat_weights(list(snap["weights"]))
    net.fisher = list(snap["fisher"])
    net.anchor = list(snap["anchor"])
    net._adam_m = list(snap["adam_m"])
    net._adam_v = list(snap["adam_v"])
    net._adam_t = int(snap["adam_t"])
    net.epochs_completed = int(snap["epochs_completed"])
    net.last_train_loss = float(snap["last_train_loss"])
    net.last_val_loss = float(snap["last_val_loss"])
    net.last_val_accuracy = float(snap["last_val_accuracy"])


class AutoTrainingRunStore:
    """Persistência auditável em SQLite dos ciclos de auto-treinamento v6.0."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auto_training_runs (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    epochs_requested INTEGER NOT NULL,
                    epochs_executed INTEGER NOT NULL,
                    lr_max REAL NOT NULL,
                    lr_min REAL NOT NULL,
                    hard_dims_json TEXT NOT NULL,
                    val_acc_before REAL NOT NULL,
                    val_acc_after REAL NOT NULL,
                    test_acc_before REAL NOT NULL,
                    test_acc_after REAL NOT NULL,
                    forgetting_delta_pct REAL NOT NULL,
                    overfitting_gap_pct REAL NOT NULL,
                    best_val_loss REAL NOT NULL,
                    early_stopped INTEGER NOT NULL,
                    promoted INTEGER NOT NULL,
                    rollback_triggered INTEGER NOT NULL,
                    checkpoint_id INTEGER,
                    weights_sha256 TEXT NOT NULL,
                    latency_ms REAL NOT NULL
                )
                """
            )

    def registrar_run(self, rec: dict[str, Any]) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO auto_training_runs (
                    run_id, created_at, strategy, epochs_requested, epochs_executed,
                    lr_max, lr_min, hard_dims_json, val_acc_before, val_acc_after,
                    test_acc_before, test_acc_after, forgetting_delta_pct,
                    overfitting_gap_pct, best_val_loss, early_stopped,
                    promoted, rollback_triggered, checkpoint_id, weights_sha256, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["run_id"],
                    rec["created_at"],
                    rec["strategy"],
                    int(rec["epochs_requested"]),
                    int(rec["epochs_executed"]),
                    float(rec["lr_max"]),
                    float(rec["lr_min"]),
                    json.dumps(rec["hard_dims"], ensure_ascii=False),
                    float(rec["val_acc_before"]),
                    float(rec["val_acc_after"]),
                    float(rec["test_acc_before"]),
                    float(rec["test_acc_after"]),
                    float(rec["forgetting_delta_pct"]),
                    float(rec["overfitting_gap_pct"]),
                    float(rec["best_val_loss"]),
                    1 if rec["early_stopped"] else 0,
                    1 if rec["promoted"] else 0,
                    1 if rec["rollback_triggered"] else 0,
                    rec.get("checkpoint_id"),
                    rec["weights_sha256"],
                    float(rec["latency_ms"]),
                ),
            )

    def listar_historico(self, limite: int = 20) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM auto_training_runs ORDER BY created_at DESC LIMIT ?",
                (max(1, min(100, limite)),),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["hard_dims"] = json.loads(d.pop("hard_dims_json", "[]"))
            d["early_stopped"] = bool(d["early_stopped"])
            d["promoted"] = bool(d["promoted"])
            d["rollback_triggered"] = bool(d["rollback_triggered"])
            out.append(d)
        return out


def cosine_annealing_lr(epoch: int, total_epochs: int, lr_max: float, lr_min: float) -> float:
    """Agenda cossenoidal de taxa de aprendizado: alta exploração inicial -> convergência fina."""
    if total_epochs <= 1:
        return lr_max
    progress = min(1.0, max(0.0, float(epoch) / float(total_epochs - 1)))
    return lr_min + 0.5 * (lr_max - lr_min) * (1.0 + math.cos(math.pi * progress))


def minerar_dimensoes_dificeis(net: OnixRealNeuralNet, top_k: int = 4) -> list[dict[str, Any]]:
    """
    Active Learning / Hard-Example Mining sobre VALIDATION_DATASET (somente leitura, sem gradiente):
    identifica dimensões com erro de classificação ou maior entropia preditiva.
    """
    scored: list[dict[str, Any]] = []
    for texto, label in VALIDATION_DATASET:
        out = net.predict(texto)
        probs = out["probs"]
        pred = int(out["predicted_index"])
        entropy = -sum(p * math.log(max(p, 1e-12)) for p in probs)
        prob_true = float(probs[label])
        difficulty = (1.0 if pred != label else 0.0) * 2.0 + (1.0 - prob_true) + 0.25 * entropy
        scored.append({
            "dim_index": label,
            "dim_id": f"D{label}",
            "dim_key": DIM_KEYS[label],
            "correct": pred == label,
            "prob_true": round(prob_true, 4),
            "entropy": round(entropy, 4),
            "difficulty_score": round(difficulty, 4),
        })
    scored.sort(key=lambda x: x["difficulty_score"], reverse=True)
    return scored[: max(1, min(len(scored), top_k))]


def construir_curriculo_adaptativo(hard_dims: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """
    Constrói lote balanceado (Curriculum + Hard-Example Oversampling + Replay Corporativo)
    garantindo zero contaminação dos splits de Validação e Teste Independente.
    """
    hard_indices = {int(h["dim_index"]) for h in hard_dims}
    pool: list[tuple[str, int]] = list(TRAIN_DATASET) + list(INCREMENTAL_CORPORATE_BATCH)
    for txt, lbl in CURRICULUM_AUGMENTATION_POOL:
        pool.append((txt, lbl))
        if lbl in hard_indices:
            pool.append((txt, lbl))
    return pool


def executar_auto_treinamento_adaptativo(
    *,
    epochs: int = 18,
    lr_max: float = 0.22,
    lr_min: float = 0.03,
    patience: int = 6,
    ewc_lambda: float = 0.05,
    max_forgetting_pct: float = 5.0,
    strategy: str = "cosine_hard_mining_ewc",
    db_path: Path = DEFAULT_DB_PATH,
    forcar_rollback_teste: bool = False,
) -> dict[str, Any]:
    """
    Executa 1 ciclo completo de Auto-Treinamento Adaptativo v6.0 com Promotion Gate
    e Rollback Automático se houver regressão em validação ou teste independente.
    """
    t0 = time.perf_counter()
    run_id = f"at6_{uuid.uuid4().hex[:10]}"
    store = PersistentNeuralStore(db_path=db_path)
    run_store = AutoTrainingRunStore(db_path=db_path)

    # 1. Carrega rede atual do último checkpoint (ou inicializa determinística)
    net = OnixRealNeuralNet(seed=42)
    restored = store.restaurar_checkpoint(net)
    prev_ckpt_id: Optional[int] = int(restored["checkpoint_id"]) if restored.get("ok") else None

    # Baseline pré-treino (3 splits isolados)
    before_train = net.evaluate(TRAIN_DATASET)
    before_val = net.evaluate(VALIDATION_DATASET)
    before_test = net.evaluate(INDEPENDENT_TEST_DATASET)
    baseline_snap = _snapshot_net(net)

    # 2. Hard-Example Mining (somente leitura, sem gradiente)
    hard_dims = minerar_dimensoes_dificeis(net, top_k=4)
    curriculum = construir_curriculo_adaptativo(hard_dims)

    # Ancora EWC antes do ciclo incremental
    net.anchor_ewc()

    # 3. Loop de treinamento com Cosine Annealing + Fine-Tune LR Adaptativo + Early Stopping
    best_snap = _snapshot_net(net)
    best_val_loss = float(before_val["loss"])
    best_val_acc = float(before_val["accuracy"])
    no_improve = 0
    early_stopped = False
    epochs_executed = 0
    epoch_trace: list[dict[str, Any]] = []

    # Se o modelo já parte de um checkpoint bem convergido (>=70% holdout), reduz LR para fine-tuning fino
    eff_lr_max = min(lr_max, 0.055) if (restored.get("ok") and before_val["accuracy"] >= 70.0) else lr_max
    eff_lr_min = min(lr_min, eff_lr_max * 0.25)

    n_epochs = max(1, min(60, int(epochs)))
    for ep in range(n_epochs):
        lr_now = cosine_annealing_lr(ep, n_epochs, lr_max=eff_lr_max, lr_min=eff_lr_min)
        tr_ep = net.train_epoch(curriculum, lr=lr_now, l2_lambda=0.0006, ewc_lambda=ewc_lambda)
        val_ep = net.evaluate(VALIDATION_DATASET)
        epochs_executed = ep + 1

        epoch_trace.append({
            "epoch": epochs_executed,
            "lr": round(lr_now, 5),
            "train_loss": tr_ep["train_loss"],
            "train_acc": tr_ep["train_accuracy"],
            "val_loss": val_ep["loss"],
            "val_acc": val_ep["accuracy"],
        })

        improved = (val_ep["loss"] < best_val_loss - 1e-4) or (
            val_ep["accuracy"] > best_val_acc + 1e-4
        )
        if improved:
            best_val_loss = float(val_ep["loss"])
            best_val_acc = float(val_ep["accuracy"])
            best_snap = _snapshot_net(net)
            no_improve = 0
        else:
            no_improve += 1
            if no_improve >= max(2, patience):
                early_stopped = True
                break

    # Restaura o melhor snapshot encontrado no ciclo
    _restore_net(net, best_snap)
    net.anchor_ewc()

    after_train = net.evaluate(TRAIN_DATASET)
    after_val = net.evaluate(VALIDATION_DATASET)
    after_test = net.evaluate(INDEPENDENT_TEST_DATASET)

    net.last_train_loss = float(after_train["loss"])
    net.last_val_loss = float(after_val["loss"])
    net.last_val_accuracy = float(after_val["accuracy"])

    forgetting_delta = round(max(0.0, float(before_val["accuracy"]) - float(after_val["accuracy"])), 2)
    overfitting_gap = round(float(after_train["accuracy"]) - float(after_val["accuracy"]), 2)

    # 4. Promotion Gate rigoroso (Zero Silent Degradation)
    gate_val_ok = float(after_val["accuracy"]) >= float(before_val["accuracy"])
    gate_test_ok = float(after_test["accuracy"]) >= float(before_test["accuracy"]) - 0.5
    gate_forgetting_ok = forgetting_delta <= float(max_forgetting_pct)
    promoted = bool(gate_val_ok and gate_test_ok and gate_forgetting_ok and not forcar_rollback_teste)
    rollback_triggered = not promoted

    checkpoint_id: Optional[int] = prev_ckpt_id
    if promoted:
        ckpt_meta = store.salvar_checkpoint(net, version_tag=f"auto_train_v6_{run_id}")
        checkpoint_id = int(ckpt_meta["checkpoint_id"])
        final_sha = str(ckpt_meta["weights_sha256"])
        if float(after_val["accuracy"]) >= 65.0:
            store.promover_checkpoint(
                checkpoint_id,
                approved_by="auto_training_orchestrator_v6",
                explicitly_approved=True,
                min_val_accuracy=65.0,
            )
    else:
        _restore_net(net, baseline_snap)
        final_sha = net.weights_sha256()

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    created_at = datetime.now(timezone.utc).isoformat()
    record = {
        "ok": True,
        "run_id": run_id,
        "created_at": created_at,
        "strategy": strategy,
        "epochs_requested": n_epochs,
        "epochs_executed": epochs_executed,
        "lr_max": lr_max,
        "lr_min": lr_min,
        "hard_dims": [h["dim_id"] for h in hard_dims],
        "hard_dims_detail": hard_dims,
        "val_acc_before": before_val["accuracy"],
        "val_acc_after": after_val["accuracy"] if promoted else before_val["accuracy"],
        "candidate_val_acc": after_val["accuracy"],
        "test_acc_before": before_test["accuracy"],
        "test_acc_after": after_test["accuracy"] if promoted else before_test["accuracy"],
        "candidate_test_acc": after_test["accuracy"],
        "train_acc_after": after_train["accuracy"],
        "forgetting_delta_pct": forgetting_delta,
        "overfitting_gap_pct": overfitting_gap,
        "best_val_loss": round(best_val_loss, 5),
        "early_stopped": early_stopped,
        "promoted": promoted,
        "rollback_triggered": rollback_triggered,
        "promotion_gate": {
            "val_non_regression": gate_val_ok,
            "test_non_regression": gate_test_ok,
            "forgetting_within_limit": gate_forgetting_ok,
        },
        "checkpoint_id": checkpoint_id,
        "weights_sha256": final_sha,
        "epoch_trace_tail": epoch_trace[-5:],
        "latency_ms": latency_ms,
    }
    run_store.registrar_run(record)
    return record


def self_test() -> bool:
    """Valida Hard-Example Mining, Cosine Annealing, Promotion Gate e Rollback em SQLite isolado."""
    assert cosine_annealing_lr(0, 10, 0.20, 0.02) == 0.20
    assert abs(cosine_annealing_lr(9, 10, 0.20, 0.02) - 0.02) < 1e-9

    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "test_auto_train.db"
        # 1. Ciclo normal: deve melhorar e promover checkpoint #1
        r1 = executar_auto_treinamento_adaptativo(epochs=16, patience=6, db_path=db)
        assert r1["ok"] is True
        assert r1["promoted"] is True and r1["rollback_triggered"] is False
        assert r1["val_acc_after"] >= 75.0, f"val_acc insuficiente: {r1['val_acc_after']}"
        assert r1["test_acc_after"] >= 68.0, f"test_acc insuficiente: {r1['test_acc_after']}"
        assert r1["checkpoint_id"] == 1
        assert len(r1["hard_dims"]) == 4

        # 2. Ciclo com regressão simulada -> Promotion Gate DEVE acionar Rollback sem alterar checkpoint #1
        r2 = executar_auto_treinamento_adaptativo(
            epochs=4,
            db_path=db,
            forcar_rollback_teste=True,
        )
        assert r2["promoted"] is False and r2["rollback_triggered"] is True
        assert r2["checkpoint_id"] == 1
        assert r2["weights_sha256"] == r1["weights_sha256"]

        hist = AutoTrainingRunStore(db_path=db).listar_historico(limite=10)
        assert len(hist) == 2
        assert any(h["promoted"] for h in hist) and any(h["rollback_triggered"] for h in hist)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="ONIX v6.0 — Orquestrador de Auto-Treinamento Adaptativo.")
    parser.add_argument("--run", action="store_true", help="Executa ciclo adaptativo com Promotion Gate.")
    parser.add_argument("--epochs", type=int, default=18, help="Épocas máximas (Cosine Annealing + Early Stopping).")
    parser.add_argument("--history", action="store_true", help="Exibe histórico de runs em SQLite.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("auto_training_orchestrator_v6 self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.history:
        print(json.dumps(AutoTrainingRunStore().listar_historico(limite=20), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(executar_auto_treinamento_adaptativo(epochs=args.epochs), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
