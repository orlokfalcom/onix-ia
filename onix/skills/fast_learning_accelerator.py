#!/usr/bin/env python3
"""
ONIX Skill — Acelerador de Aprendizado Rápido & Eficiente (fast_learning_accelerator.py)

100% Python stdlib, Zero-Trust e alta eficiência computacional:
  1. Repetição Espaçada SM-2 (`registrar_item_sm2`, `revisar_fila_sm2`):
     consolida conceitos críticos no momento ótimo antes do esquecimento;
  2. Aprendizado Ativo por Incerteza (`selecionar_focos_incerteza`):
     seleciona apenas as dimensões D0..D15 de menor energia para máximo ganho por ciclo;
  3. Destilação & Chunking Denso (`destilar_texto_em_chunks`):
     extrai frases/conceitos de maior densidade informacional, removendo redundância;
  4. Ciclo Relâmpago (`ciclo_aprendizado_rapido`):
     executa destilação + SM-2 + reforço focado em < 3 segundos.

Uso CLI:
  python onix/skills/fast_learning_accelerator.py --test
  python onix/skills/fast_learning_accelerator.py --run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
SM2_DB = MEMORY_DIR / "fast_learning_sm2.db"
REPORT_16D_FILE = MEMORY_DIR / "decadimensional_training_report.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


_TRIGGER_FAST_LEARN_RE = re.compile(
    r"\b(aprender\s+r[aá]pido|aprendizado\s+r[aá]pido|acelerar\s+aprendizado|revis[aã]o\s+espa[cç]ada|destilar\s+conhecimento|fast\s*learn)\b",
    re.IGNORECASE,
)

_STOPWORDS = {
    "de", "da", "do", "das", "dos", "e", "o", "a", "os", "as", "em", "no", "na",
    "um", "uma", "para", "com", "por", "que", "se", "como", "mais", "ao", "à",
    "the", "and", "of", "to", "in", "is", "for", "with", "on", "that", "this",
}


def _inicializar_sm2_db(db_path: Path = SM2_DB) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sm2_cards (
                card_id TEXT PRIMARY KEY,
                dimension TEXT NOT NULL,
                concept TEXT NOT NULL,
                summary TEXT NOT NULL,
                ease_factor REAL NOT NULL DEFAULT 2.5,
                interval_days INTEGER NOT NULL DEFAULT 1,
                repetitions INTEGER NOT NULL DEFAULT 0,
                next_review_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def destilar_texto_em_chunks(texto: str, max_chunks: int = 5) -> list[str]:
    """
    Destila um texto longo nos trechos de maior densidade informacional (chunking rápido),
    pontuando termos raros/técnicos e eliminando sentenças redundantes.
    """
    sentencas = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", (texto or "").strip()) if len(s.strip()) >= 24]
    if not sentencas:
        return [texto.strip()[:220]] if (texto or "").strip() else []

    freq: dict[str, int] = {}
    toks_por_sent: list[list[str]] = []
    for s in sentencas:
        toks = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{3,}", s.lower()) if t not in _STOPWORDS]
        toks_por_sent.append(toks)
        for t in set(toks):
            freq[t] = freq.get(t, 0) + 1

    n_sent = max(1, len(sentencas))
    pontuadas: list[tuple[float, str]] = []
    vistas: set[str] = set()
    for s, toks in zip(sentencas, toks_por_sent):
        if not toks:
            continue
        chave = " ".join(sorted(set(toks))[:6])
        if chave in vistas:
            continue
        vistas.add(chave)
        idf_sum = sum(math.log((n_sent + 1.0) / (freq.get(t, 1) + 0.5)) for t in set(toks))
        score = idf_sum / math.sqrt(len(toks) + 1.0)
        pontuadas.append((score, s[:240]))

    pontuadas.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in pontuadas[:max(1, max_chunks)]]


def registrar_item_sm2(
    concept: str,
    summary: str,
    dimension: str = "D0",
    quality: int = 4,
    db_path: Path = SM2_DB,
) -> dict[str, Any]:
    """
    Registra ou atualiza um card de aprendizado com algoritmo SM-2 (quality 0..5).
    """
    _inicializar_sm2_db(db_path)
    q = max(0, min(5, int(quality)))
    cid = hashlib.blake2b(f"{dimension}:{concept.lower().strip()}".encode("utf-8"), digest_size=12).hexdigest()
    now = datetime.now(timezone.utc)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    try:
        row = conn.execute(
            "SELECT ease_factor, interval_days, repetitions FROM sm2_cards WHERE card_id = ?",
            (cid,),
        ).fetchone()
        ef = float(row[0]) if row else 2.5
        interval = int(row[1]) if row else 1
        reps = int(row[2]) if row else 0

        if q < 3:
            reps = 0
            interval = 1
        else:
            if reps == 0:
                interval = 1
            elif reps == 1:
                interval = 6
            else:
                interval = max(1, round(interval * ef))
            reps += 1

        ef = max(1.3, round(ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)), 4))
        next_dt = (now + timedelta(days=interval)).isoformat()

        conn.execute(
            """
            INSERT INTO sm2_cards (card_id, dimension, concept, summary, ease_factor, interval_days, repetitions, next_review_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(card_id) DO UPDATE SET
                summary = excluded.summary,
                ease_factor = excluded.ease_factor,
                interval_days = excluded.interval_days,
                repetitions = excluded.repetitions,
                next_review_at = excluded.next_review_at,
                updated_at = excluded.updated_at
            """,
            (cid, dimension, concept[:140], summary[:320], ef, interval, reps, next_dt, now.isoformat()),
        )
        conn.commit()
    finally:
        conn.close()

    return {"ok": True, "card_id": cid, "dimension": dimension, "interval_days": interval, "ease_factor": ef}


def revisar_fila_sm2(limite: int = 8, db_path: Path = SM2_DB) -> dict[str, Any]:
    """Recupera cards vencidos ou de menor fator de facilidade para revisão ativa rápida."""
    _inicializar_sm2_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    try:
        total = int(conn.execute("SELECT COUNT(*) FROM sm2_cards").fetchone()[0])
        rows = conn.execute(
            """
            SELECT card_id, dimension, concept, summary, ease_factor, interval_days
            FROM sm2_cards
            WHERE next_review_at <= ?
            ORDER BY ease_factor ASC, next_review_at ASC
            LIMIT ?
            """,
            (now_iso, max(1, limite)),
        ).fetchall()
        if not rows:
            rows = conn.execute(
                """
                SELECT card_id, dimension, concept, summary, ease_factor, interval_days
                FROM sm2_cards
                ORDER BY ease_factor ASC, updated_at ASC
                LIMIT ?
                """,
                (max(1, limite),),
            ).fetchall()
    finally:
        conn.close()

    cards = [
        {"card_id": r[0], "dimension": r[1], "concept": r[2], "summary": r[3], "ease_factor": r[4], "interval_days": r[5]}
        for r in rows
    ]
    return {"ok": True, "total_cards": total, "selected_for_review": len(cards), "cards": cards}


def selecionar_focos_incerteza(top_n: int = 4, report_path: Path = REPORT_16D_FILE) -> list[dict[str, Any]]:
    """
    Aprendizado Ativo (Uncertainty Sampling):
    identifica as dimensões D0..D15 de menor energia para concentrar o treino onde há maior ganho.
    """
    if report_path.is_file():
        try:
            rep = json.loads(report_path.read_text(encoding="utf-8"))
            dims = rep.get("dimensions_report", {})
            if isinstance(dims, dict) and dims:
                ordenadas = sorted(
                    ((k, float(v.get("mean_energy", 0.7)), v.get("name", k)) for k, v in dims.items()),
                    key=lambda item: item[1],
                )
                return [{"id": k, "mean_energy": e, "name": nm} for k, e, nm in ordenadas[:max(1, top_n)]]
        except (OSError, json.JSONDecodeError):
            pass
    return [
        {"id": "D11", "mean_energy": 0.695, "name": "Motora, Coordenação & Procedural"},
        {"id": "D10", "mean_energy": 0.714, "name": "Memória Episódica & Autobiográfica"},
        {"id": "D12", "mean_energy": 0.740, "name": "Atenção Seletiva, Saliência & Vigília"},
    ][:top_n]


def ciclo_aprendizado_rapido(
    texto_fonte: Optional[str] = None,
    db_path: Path = SM2_DB,
) -> dict[str, Any]:
    """
    Executa um ciclo rápido (< 3s) de aprendizado eficiente:
      1. Seleciona dimensões prioritárias por incerteza;
      2. Destila conhecimento em chunks densos (ou revisa fila SM-2);
      3. Consolida cards SM-2 e notifica o barramento de neuroplasticidade.
    """
    t0 = time.perf_counter()
    focos = selecionar_focos_incerteza(top_n=3)
    chunks: list[str] = []
    if texto_fonte:
        chunks = destilar_texto_em_chunks(texto_fonte, max_chunks=4)
        for idx, ch in enumerate(chunks):
            dim_alvo = focos[idx % len(focos)]["id"]
            registrar_item_sm2(f"Chunk {idx+1} ({dim_alvo})", ch, dimension=dim_alvo, quality=4, db_path=db_path)

    fila = revisar_fila_sm2(limite=6, db_path=db_path)
    try:
        from neuroplasticity_hub import notificar_evento_neuroplasticidade  # type: ignore[import-not-found]
        notificar_evento_neuroplasticidade(
            "omnidirectional_16d_plasticity",
            sucesso=True,
            detalhe=f"FastLearn focos={[f['id'] for f in focos]}",
        )
    except Exception:
        pass

    return {
        "ok": True,
        "uncertainty_focus_dimensions": focos,
        "distilled_chunks_count": len(chunks),
        "sm2_total_cards": fila["total_cards"],
        "sm2_reviewed_count": fila["selected_for_review"],
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def responder_aprendizado_rapido_se_aplicavel(prompt: str) -> Optional[str]:
    """Hook para `neural_pipeline.py`: executa aprendizado rápido e revisão espaçada sob demanda."""
    txt = (prompt or "").strip()
    if not txt or not _TRIGGER_FAST_LEARN_RE.search(txt):
        return None
    res = ciclo_aprendizado_rapido(texto_fonte=txt if len(txt) > 60 else None)
    focos_str = ", ".join(f"{f['id']} ({f['mean_energy']:.1%})" for f in res["uncertainty_focus_dimensions"])
    return (
        f"**Acelerador de Aprendizado Rápido ONIX**\n"
        f"- **Focos por Incerteza (Active Learning):** `{focos_str}`\n"
        f"- **Cards SM-2 (Repetição Espaçada):** `{res['sm2_total_cards']}` salvos (`{res['sm2_reviewed_count']}` selecionados)\n"
        f"- **Chunks destilados nesta execução:** `{res['distilled_chunks_count']}` • Latência: `{res['latency_ms']} ms`"
    )


def self_test() -> bool:
    """Valida destilação por densidade, algoritmo SM-2 e ciclo rápido isolado."""
    chunks = destilar_texto_em_chunks(
        "A neuroplasticidade sináptica permite reorganizar redes neurais rapidamente. "
        "O algoritmo SM-2 agenda revisões espaçadas antes do esquecimento cognitivo. "
        "O aprendizado ativo por incerteza prioriza dimensões com menor eficiência atual.",
        max_chunks=2,
    )
    assert len(chunks) == 2

    with tempfile.TemporaryDirectory() as td:
        db_f = Path(td) / "sm2_test.db"
        r1 = registrar_item_sm2("Neuroplasticidade BCM", chunks[0], dimension="D9", quality=5, db_path=db_f)
        assert r1["ok"] is True and r1["interval_days"] == 1
        r2 = registrar_item_sm2("Neuroplasticidade BCM", chunks[0], dimension="D9", quality=5, db_path=db_f)
        assert r2["interval_days"] == 6
        cyc = ciclo_aprendizado_rapido(texto_fonte="Entrelaçamento quântico amplia sinergia entre dimensões cognitivas.", db_path=db_f)
        assert cyc["ok"] is True and cyc["sm2_total_cards"] >= 2
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Acelerador de Aprendizado Rápido & Eficiente da ONIX.")
    parser.add_argument("--run", action="store_true", help="Executa ciclo de aprendizado rápido.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("fast_learning_accelerator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(ciclo_aprendizado_rapido(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
