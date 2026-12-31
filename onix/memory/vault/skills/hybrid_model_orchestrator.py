#!/usr/bin/env python3
"""
ONIX v6.0 — Orquestrador Híbrido Multi-Modelo, Failover Automático & Destilação Própria
(hybrid_model_orchestrator.py)

Unifica TODOS os modelos compatíveis com o ONIX em um único catálogo dinâmico e
alterna automaticamente entre eles conforme a tarefa, disponibilidade e desempenho:
  1. Modelos Próprios Armazenados do ONIX:
     - `onix-neural-v6` (MLP Real Backprop+Adam+EWC + Checkpoints SQLite);
     - `onix-connectome-16d` (512 camadas / 532.211 parâmetros treináveis);
     - Modelos forjados em `onix/memory/forged_models/` (`onix-core`, `onix-coder`,
       `onix-dev`, `onix-scientist`, `onix-shield`);
     - Pesos locais em `onix/models/` (`.gguf`, `.onnx`, `.safetensors`, `.bin`).
  2. Servidores Locais Compatíveis (descoberta automática não bloqueante):
     - Ollama (`http://127.0.0.1:11434/api/tags`);
     - LM Studio / vLLM / llama.cpp OpenAI-compatível (`http://127.0.0.1:1234/v1/models`).
  3. Modelos Online Compatíveis (8 provedores abertos/comerciais):
     - OpenAI, Google Gemini, Anthropic Claude, Groq, DeepSeek, OpenRouter, Mistral, Custom.
  4. Roteamento Inteligente + Failover + Circuit Breaker (SQLite):
     - Classifica a tarefa (`coding`, `reasoning`, `security`, `research`, `fast`, `general`);
     - Ordena especialistas disponíveis (`READY`), registra latência e taxa de sucesso;
     - Alterna automaticamente para o próximo modelo se ocorrer erro/timeout/429,
       garantindo 100% de disponibilidade com fallback para os modelos próprios do ONIX.
  5. Destilação Contínua para Aprimoramento dos Modelos Próprios:
     - Captura traces sanitizados (Zero-Trust) de respostas bem-sucedidas de professores
       (online ou locais maiores) em SQLite (`distillation_traces`) + `distillation_dataset.jsonl`;
     - Aprimora os modelos próprios via `auto_training_orchestrator_v6` (com Promotion Gate
       e Rollback automático) + reconstrução dos Modelfiles enriquecidos (`model_forge`).

Uso CLI:
  py -3 onix/skills/hybrid_model_orchestrator.py --catalog
  py -3 onix/skills/hybrid_model_orchestrator.py --route "Otimize uma consulta SQL segura"
  py -3 onix/skills/hybrid_model_orchestrator.py --distill
  py -3 onix/skills/hybrid_model_orchestrator.py --test
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
MODELS_DIR = BASE_DIR / "models"
FORGED_DIR = MEMORY_DIR / "forged_models"
DEFAULT_TELEMETRY_DB = MEMORY_DIR / "hybrid_model_telemetry.db"
DEFAULT_DISTILL_JSONL = MEMORY_DIR / "distillation_dataset.jsonl"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

# Catálogo oficial de modelos online compatíveis com o ONIX v6.0
ONLINE_COMPATIBLE_MODELS: list[dict[str, Any]] = [
    {"id": "openai/gpt-4o", "provider": "openai", "model": "gpt-4o", "env_key": "OPENAI_API_KEY", "specialties": ["reasoning", "coding", "general"], "tier": "flagship"},
    {"id": "openai/gpt-4o-mini", "provider": "openai", "model": "gpt-4o-mini", "env_key": "OPENAI_API_KEY", "specialties": ["fast", "general", "coding"], "tier": "balanced"},
    {"id": "gemini/gemini-2.5-pro", "provider": "gemini", "model": "gemini-2.5-pro", "env_key": "GEMINI_API_KEY", "specialties": ["reasoning", "research", "coding"], "tier": "flagship"},
    {"id": "gemini/gemini-2.5-flash", "provider": "gemini", "model": "gemini-2.5-flash", "env_key": "GEMINI_API_KEY", "specialties": ["fast", "research", "general"], "tier": "balanced"},
    {"id": "anthropic/claude-3-7-sonnet", "provider": "anthropic", "model": "claude-3-7-sonnet-latest", "env_key": "ANTHROPIC_API_KEY", "specialties": ["coding", "reasoning", "security"], "tier": "flagship"},
    {"id": "anthropic/claude-3-5-haiku", "provider": "anthropic", "model": "claude-3-5-haiku-latest", "env_key": "ANTHROPIC_API_KEY", "specialties": ["fast", "general"], "tier": "fast"},
    {"id": "deepseek/deepseek-reasoner", "provider": "deepseek", "model": "deepseek-reasoner", "env_key": "DEEPSEEK_API_KEY", "specialties": ["reasoning", "coding"], "tier": "reasoning"},
    {"id": "deepseek/deepseek-chat", "provider": "deepseek", "model": "deepseek-chat", "env_key": "DEEPSEEK_API_KEY", "specialties": ["coding", "general", "fast"], "tier": "balanced"},
    {"id": "groq/llama-3.3-70b", "provider": "groq", "model": "llama-3.3-70b-versatile", "env_key": "GROQ_API_KEY", "specialties": ["fast", "general", "research"], "tier": "fast"},
    {"id": "mistral/codestral", "provider": "mistral", "model": "codestral-latest", "env_key": "MISTRAL_API_KEY", "specialties": ["coding"], "tier": "specialist"},
    {"id": "mistral/mistral-small", "provider": "mistral", "model": "mistral-small-latest", "env_key": "MISTRAL_API_KEY", "specialties": ["fast", "general"], "tier": "balanced"},
    {"id": "openrouter/auto-multi", "provider": "openrouter", "model": "openai/gpt-4o-mini", "env_key": "OPENROUTER_API_KEY", "specialties": ["general", "reasoning", "coding", "research"], "tier": "router"},
]

CATEGORY_TO_DIM_INDEX: dict[str, int] = {
    "research": 0,   # semantica
    "coding": 1,     # logica_causal
    "reasoning": 5,  # metacognitiva
    "security": 8,   # ciber_imunidade
    "fast": 12,      # atencao_saliencia
    "general": 0,    # semantica
}


def classificar_perfil_tarefa(texto: str) -> str:
    """Classifica o prompt em um dos 6 perfis de roteamento híbrido."""
    low = (texto or "").lower()
    if any(k in low for k in ("owasp", "sqli", "xss", "firewall", "cve", "seguran", "lgpd", "criptograf", "zero trust", "auditoria")):
        return "security"
    if any(k in low for k in ("pesquis", "estude", "aprenda sobre", "artigo", "referência", "referencia", "wikipedia", "arxiv", "online")):
        return "research"
    if any(k in low for k in ("python", "codigo", "código", "api", "sql", "script", "bug", "refator", "teste", "funcao", "função", "docker")):
        return "coding"
    if any(k in low for k in ("arquitetura", "planej", "estrateg", "estratég", "trade-off", "comparar", "prova", "matem", "raciocin", "raciocín")):
        return "reasoning"
    if len(low.split()) <= 8 or any(k in low for k in ("resuma", "traduza", "classifique", "extraia")):
        return "fast"
    return "general"


class HybridModelTelemetryStore:
    """Armazena telemetria de modelos (latência, sucesso, circuit breaker) e traces de destilação."""

    def __init__(self, db_path: Path = DEFAULT_TELEMETRY_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS model_stats (
                    model_id TEXT PRIMARY KEY,
                    calls_total INTEGER NOT NULL DEFAULT 0,
                    calls_ok INTEGER NOT NULL DEFAULT 0,
                    consecutive_failures INTEGER NOT NULL DEFAULT 0,
                    avg_latency_ms REAL NOT NULL DEFAULT 0.0,
                    cooldown_until REAL NOT NULL DEFAULT 0.0,
                    last_used_at TEXT
                );
                CREATE TABLE IF NOT EXISTS distillation_traces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prompt TEXT NOT NULL,
                    category TEXT NOT NULL,
                    dim_index INTEGER NOT NULL,
                    teacher_model TEXT NOT NULL,
                    response_excerpt TEXT NOT NULL,
                    quality_score REAL NOT NULL,
                    latency_ms REAL NOT NULL,
                    consumed INTEGER NOT NULL DEFAULT 0,
                    trace_sha256 TEXT UNIQUE NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS own_model_upgrades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    traces_used INTEGER NOT NULL,
                    promoted INTEGER NOT NULL,
                    val_acc_after REAL NOT NULL,
                    test_acc_after REAL NOT NULL,
                    forged_profiles_count INTEGER NOT NULL,
                    checkpoint_id INTEGER,
                    created_at TEXT NOT NULL
                );
                """
            )

    def registrar_chamada(self, model_id: str, ok: bool, latency_ms: float) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        now_mono = time.time()
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM model_stats WHERE model_id = ?", (model_id,)).fetchone()
            if row is None:
                fails = 0 if ok else 1
                cd = (now_mono + 120.0) if fails >= 3 else 0.0
                conn.execute(
                    "INSERT INTO model_stats (model_id, calls_total, calls_ok, consecutive_failures, avg_latency_ms, cooldown_until, last_used_at) VALUES (?, 1, ?, ?, ?, ?, ?)",
                    (model_id, 1 if ok else 0, fails, round(latency_ms, 2), cd, now_iso),
                )
            else:
                tot = int(row["calls_total"]) + 1
                ok_c = int(row["calls_ok"]) + (1 if ok else 0)
                fails = 0 if ok else int(row["consecutive_failures"]) + 1
                avg_l = round((float(row["avg_latency_ms"]) * 0.75) + (latency_ms * 0.25), 2)
                cd = (now_mono + 180.0) if fails >= 3 else (0.0 if ok else float(row["cooldown_until"]))
                conn.execute(
                    "UPDATE model_stats SET calls_total=?, calls_ok=?, consecutive_failures=?, avg_latency_ms=?, cooldown_until=?, last_used_at=? WHERE model_id=?",
                    (tot, ok_c, fails, avg_l, cd, now_iso, model_id),
                )

    def obter_stats(self) -> dict[str, dict[str, Any]]:
        now_t = time.time()
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM model_stats").fetchall()
        out: dict[str, dict[str, Any]] = {}
        for r in rows:
            tot = max(1, int(r["calls_total"]))
            out[str(r["model_id"])] = {
                "calls_total": int(r["calls_total"]),
                "success_rate_pct": round((int(r["calls_ok"]) / tot) * 100.0, 1),
                "consecutive_failures": int(r["consecutive_failures"]),
                "avg_latency_ms": float(r["avg_latency_ms"]),
                "circuit_open": float(r["cooldown_until"]) > now_t,
                "last_used_at": r["last_used_at"],
            }
        return out

    def registrar_trace_destilacao(
        self,
        *,
        prompt: str,
        category: str,
        teacher_model: str,
        response_text: str,
        latency_ms: float,
        quality_score: float = 0.9,
        distill_jsonl: Path = DEFAULT_DISTILL_JSONL,
    ) -> bool:
        """Armazena trace sanitizado de um modelo professor para aprimorar os modelos próprios do ONIX."""
        clean_p = " ".join((prompt or "").split())[:500]
        clean_r = " ".join((response_text or "").split())[:1200]
        if len(clean_p) < 6 or len(clean_r) < 12:
            return False
        dim_idx = CATEGORY_TO_DIM_INDEX.get(category, 0)
        sha = hashlib.sha256(f"{clean_p}|{teacher_model}|{clean_r[:200]}".encode("utf-8")).hexdigest()[:24]
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO distillation_traces
                    (prompt, category, dim_index, teacher_model, response_excerpt, quality_score, latency_ms, consumed, trace_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (clean_p, category, dim_idx, teacher_model, clean_r, float(quality_score), float(latency_ms), sha, now_iso),
            )
            inserted = cur.rowcount > 0
        if inserted:
            try:
                distill_jsonl.parent.mkdir(parents=True, exist_ok=True)
                with distill_jsonl.open("a", encoding="utf-8") as fh:
                    fh.write(
                        json.dumps(
                            {
                                "timestamp": now_iso,
                                "teacher": teacher_model,
                                "category": category,
                                "dim_index": dim_idx,
                                "prompt": clean_p,
                                "response": clean_r,
                                "quality": quality_score,
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
            except OSError:
                pass
        return inserted

    def obter_traces_pendentes(self, limite: int = 40) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM distillation_traces WHERE consumed = 0 ORDER BY id DESC LIMIT ?",
                (max(1, min(200, limite)),),
            ).fetchall()
        return [dict(r) for r in rows]

    def marcar_traces_consumidos(self, ids: list[int]) -> None:
        if not ids:
            return
        with self._conn() as conn:
            conn.executemany("UPDATE distillation_traces SET consumed = 1 WHERE id = ?", [(int(i),) for i in ids])

    def registrar_upgrade_proprio(
        self,
        *,
        traces_used: int,
        promoted: bool,
        val_acc_after: float,
        test_acc_after: float,
        forged_profiles_count: int,
        checkpoint_id: Optional[int],
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO own_model_upgrades (traces_used, promoted, val_acc_after, test_acc_after, forged_profiles_count, checkpoint_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(traces_used),
                    1 if promoted else 0,
                    float(val_acc_after),
                    float(test_acc_after),
                    int(forged_profiles_count),
                    checkpoint_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

    def resumo_destilacao(self) -> dict[str, Any]:
        with self._conn() as conn:
            tot = int(conn.execute("SELECT COUNT(*) FROM distillation_traces").fetchone()[0])
            pend = int(conn.execute("SELECT COUNT(*) FROM distillation_traces WHERE consumed = 0").fetchone()[0])
            upgs = int(conn.execute("SELECT COUNT(*) FROM own_model_upgrades").fetchone()[0])
            last_u = conn.execute("SELECT * FROM own_model_upgrades ORDER BY id DESC LIMIT 1").fetchone()
        return {
            "traces_total": tot,
            "traces_pending": pend,
            "upgrades_completed": upgs,
            "last_upgrade": dict(last_u) if last_u else None,
        }


def _sondar_ollama_local(timeout_s: float = 0.8) -> list[str]:
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            return [str(m["name"]) for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def _sondar_openai_local(timeout_s: float = 0.8) -> list[str]:
    try:
        with urllib.request.urlopen("http://127.0.0.1:1234/v1/models", timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            return [str(m["id"]) for m in data.get("data", []) if m.get("id")]
    except Exception:
        return []


def descobrir_todos_modelos(
    *,
    sondar_servidores_locais: bool = True,
    telemetry_db: Path = DEFAULT_TELEMETRY_DB,
) -> dict[str, Any]:
    """
    Descobre e cataloga TODOS os modelos compatíveis com o ONIX:
      - Modelos próprios do ONIX (neural MLP SQLite, connectoma 16D, blueprints forjados);
      - Pesos armazenados em `onix/models/` (.gguf, .onnx, .safetensors, .bin);
      - Servidores locais ativos (Ollama, LM Studio/vLLM/llama.cpp);
      - Modelos online compatíveis (OpenAI, Gemini, Anthropic, DeepSeek, Groq, Mistral, OpenRouter).
    """
    store = HybridModelTelemetryStore(db_path=telemetry_db)
    stats = store.obter_stats()

    try:
        from llm_config import carregar_config_llm  # type: ignore[import-not-found]
        llm_cfg = carregar_config_llm()
    except Exception:
        llm_cfg = {"provider": "auto", "model": "", "api_key": ""}

    modelos: list[dict[str, Any]] = []

    # 1. Modelos Próprios do ONIX (sempre READY localmente)
    ckpt_count = 0
    val_acc_ckpt = 0.0
    try:
        from persistent_checkpoint_store import PersistentNeuralStore  # type: ignore[import-not-found]
        res_ps = PersistentNeuralStore().resumo_persistencia()
        ckpt_count = int(res_ps.get("checkpoints_total", 0))
        val_acc_ckpt = float(res_ps.get("latest_val_accuracy", 0.0))
    except Exception:
        pass

    modelos.append({
        "id": "onix/neural-v6",
        "provider": "onix_native",
        "model": "onix-neural-v6",
        "origin": "OWN_LOCAL",
        "status": "READY",
        "specialties": ["reasoning", "security", "research", "coding", "fast", "general"],
        "details": f"MLP Real (64->32->16->16) + EWC + {ckpt_count} checkpoint(s) SQLite (val={val_acc_ckpt}%)",
        "telemetry": stats.get("onix/neural-v6", {}),
    })
    modelos.append({
        "id": "onix/connectome-16d",
        "provider": "onix_native",
        "model": "onix-connectome-512x16d",
        "origin": "OWN_LOCAL",
        "status": "READY",
        "specialties": ["reasoning", "research", "general"],
        "details": "Connectoma 512 camadas / 16D + 532.211 parâmetros float32 locais",
        "telemetry": stats.get("onix/connectome-16d", {}),
    })

    # 2. Perfis Forjados da Fábrica de Modelos (`model_forge`)
    try:
        from model_forge import MODEL_BLUEPRINTS  # type: ignore[import-not-found]
        for pname, pinfo in MODEL_BLUEPRINTS.items():
            mf_path = FORGED_DIR / f"Modelfile.{pname}"
            modelos.append({
                "id": f"onix-forged/{pname}",
                "provider": "onix_forged",
                "model": pname,
                "origin": "OWN_FORGED",
                "status": "STORED" if mf_path.is_file() else "BLUEPRINT_READY",
                "specialties": ["coding"] if "coder" in pname or "dev" in pname else (["security"] if "shield" in pname else ["reasoning", "general"]),
                "details": f"Base CPU={pinfo.get('base_cpu')} / GPU={pinfo.get('base_gpu')} | Modelfile={'pronto' if mf_path.is_file() else 'forjável'}",
                "telemetry": stats.get(f"onix-forged/{pname}", {}),
            })
    except Exception:
        pass

    # 3. Arquivos de pesos locais em `onix/models/` (.gguf, .onnx, .safetensors, .bin)
    if MODELS_DIR.is_dir():
        for ext in ("*.gguf", "*.onnx", "*.safetensors", "*.bin"):
            for arq in sorted(MODELS_DIR.rglob(ext)):
                size_mb = round(arq.stat().st_size / (1024 * 1024), 1)
                mid = f"local-file/{arq.stem}"
                modelos.append({
                    "id": mid,
                    "provider": "local_weights",
                    "model": arq.name,
                    "origin": "STORED_DISK",
                    "status": "STORED",
                    "specialties": ["coding", "reasoning", "general"],
                    "details": f"Arquivo local {arq.suffix} ({size_mb} MB) em {arq.relative_to(BASE_DIR)}",
                    "telemetry": stats.get(mid, {}),
                })

    # 4. Modelos em Servidores Locais (Ollama + LM Studio/vLLM)
    if sondar_servidores_locais:
        for om in _sondar_ollama_local():
            mid = f"ollama/{om}"
            specs = ["coding"] if "coder" in om.lower() else (["reasoning"] if "r1" in om.lower() else ["general", "fast"])
            modelos.append({
                "id": mid,
                "provider": "ollama",
                "model": om,
                "origin": "LOCAL_SERVER",
                "status": "READY",
                "specialties": specs,
                "details": "Servidor Ollama local ativo em 127.0.0.1:11434 (100% privado)",
                "telemetry": stats.get(mid, {}),
            })
        for lm in _sondar_openai_local():
            mid = f"custom_openai/{lm}"
            modelos.append({
                "id": mid,
                "provider": "custom_openai",
                "model": lm,
                "origin": "LOCAL_SERVER",
                "status": "READY",
                "specialties": ["general", "coding", "reasoning"],
                "details": "Servidor OpenAI-compatível local ativo em 127.0.0.1:1234",
                "telemetry": stats.get(mid, {}),
            })

    # 5. Modelos Online Compatíveis (detectando chaves de ambiente ou llm_settings.json)
    cfg_prov = str(llm_cfg.get("provider", "auto")).lower()
    cfg_key = str(llm_cfg.get("api_key", "")).strip()
    for om in ONLINE_COMPATIBLE_MODELS:
        has_env = bool(os.environ.get(om["env_key"], "").strip())
        has_cfg = bool(cfg_prov == om["provider"] and cfg_key)
        ready = has_env or has_cfg
        env_k = om["env_key"]
        detail_msg = "chave ativa" if ready else f"defina {env_k} ou configure no Painel Admin"
        modelos.append({
            "id": om["id"],
            "provider": om["provider"],
            "model": om["model"],
            "origin": "ONLINE_API",
            "status": "READY" if ready else "COMPATIBLE_NEEDS_KEY",
            "env_key": env_k,
            "tier": om["tier"],
            "specialties": list(om["specialties"]),
            "details": f"API {om['provider'].upper()} ({detail_msg})",
            "telemetry": stats.get(om["id"], {}),
        })

    ready_count = sum(1 for m in modelos if m["status"] == "READY")
    stored_count = sum(1 for m in modelos if m["origin"] in {"OWN_LOCAL", "OWN_FORGED", "STORED_DISK", "LOCAL_SERVER"})
    online_count = sum(1 for m in modelos if m["origin"] == "ONLINE_API")

    return {
        "ok": True,
        "active_policy": cfg_prov,
        "summary": {
            "total_cataloged": len(modelos),
            "ready_now": ready_count,
            "local_and_own": stored_count,
            "online_compatible": online_count,
        },
        "distillation": store.resumo_destilacao(),
        "models": modelos,
    }


def selecionar_cadeia_modelos(
    texto: str,
    *,
    catalogo: Optional[dict[str, Any]] = None,
    preferencia_modelo: Optional[str] = None,
    telemetry_db: Path = DEFAULT_TELEMETRY_DB,
) -> dict[str, Any]:
    """
    Constrói a cadeia ordenada de failover multi-modelo para o prompt, respeitando:
      - Especialidade da tarefa (`coding`, `reasoning`, `security`, `research`, `fast`, `general`);
      - Circuit breaker (pula modelos temporariamente em cooldown por falhas consecutivas);
      - Preferência explícita do usuário/admin se informada;
      - Garantia de fallback final para `onix/neural-v6` (sempre disponível).
    """
    cat = catalogo if catalogo is not None else descobrir_todos_modelos(telemetry_db=telemetry_db)
    categoria = classificar_perfil_tarefa(texto)
    prontos = [m for m in cat["models"] if m["status"] == "READY"]

    def _score(m: dict[str, Any]) -> float:
        tel = m.get("telemetry") or {}
        if tel.get("circuit_open"):
            return -1000.0
        sc = 0.0
        if preferencia_modelo and (m["id"] == preferencia_modelo or m["model"] == preferencia_modelo or m["provider"] == preferencia_modelo):
            sc += 500.0
        if categoria in (m.get("specialties") or []):
            sc += 40.0
        # Prioriza especialistas locais rápidos (Ollama/LM Studio) e APIs online configuradas antes do fallback nativo
        if m["origin"] == "LOCAL_SERVER":
            sc += 35.0
        elif m["origin"] == "ONLINE_API":
            sc += 30.0
        elif m["id"] == "onix/neural-v6":
            sc += 15.0
        else:
            sc += 10.0
        if tel.get("calls_total", 0) > 0:
            sc += (float(tel.get("success_rate_pct", 100.0)) - 50.0) * 0.2
            sc -= min(20.0, float(tel.get("avg_latency_ms", 0.0)) / 500.0)
        return sc

    ordenados = sorted(prontos, key=_score, reverse=True)
    if not any(m["id"] == "onix/neural-v6" for m in ordenados):
        ordenados.append({
            "id": "onix/neural-v6",
            "provider": "onix_native",
            "model": "onix-neural-v6",
            "origin": "OWN_LOCAL",
            "status": "READY",
            "specialties": ["general"],
        })

    return {
        "category": categoria,
        "primary": ordenados[0]["id"],
        "failover_chain": [m["id"] for m in ordenados],
        "candidates": ordenados,
    }


def executar_com_alternancia_e_destilacao(
    texto: str,
    *,
    preferencia_modelo: Optional[str] = None,
    telemetry_db: Path = DEFAULT_TELEMETRY_DB,
    distill_jsonl: Path = DEFAULT_DISTILL_JSONL,
    executor_fn: Optional[Callable[[dict[str, Any], str], tuple[bool, str]]] = None,
    permitir_pesquisa_fallback: bool = True,
) -> dict[str, Any]:
    """
    Executa a solicitação alternando automaticamente entre os modelos da cadeia
    de failover até obter resposta válida, registrando telemetria e destilando
    respostas de professores (externos ou locais maiores) para os modelos próprios do ONIX.
    """
    store = HybridModelTelemetryStore(db_path=telemetry_db)
    plano = selecionar_cadeia_modelos(texto, preferencia_modelo=preferencia_modelo, telemetry_db=telemetry_db)
    tentativas: list[dict[str, Any]] = []

    def _exec_default(cand: dict[str, Any], prompt: str) -> tuple[bool, str]:
        prov = cand["provider"]
        mdl = cand["model"]
        if prov in {
            "ollama", "openai", "gemini", "anthropic", "groq", "deepseek",
            "xai", "perplexity", "cohere", "qwen_dashscope", "together",
            "openrouter", "mistral", "custom_openai",
        }:
            try:
                from llm_config import chamar_provedor_chat, carregar_config_llm  # type: ignore[import-not-found]
                cfg = carregar_config_llm()
                cfg["provider"] = prov
                cfg["model"] = mdl
                res = chamar_provedor_chat(
                    [{"role": "user", "content": prompt}],
                    cfg=cfg,
                    timeout_s=15.0,
                )
                if res and res.get("reply"):
                    return True, str(res["reply"])
                return False, str((res or {}).get("error", "falha_provedor"))
            except Exception as exc:
                return False, str(exc)

        # Fallback soberano garantido: Motores Próprios do ONIX (Pesquisa Cache-First + Raciocínio 10 Etapas + MLP)
        if permitir_pesquisa_fallback:
            try:
                from online_autonomous_research_engine import responder_pesquisa_online_se_aplicavel  # type: ignore[import-not-found]
                r_on = responder_pesquisa_online_se_aplicavel(prompt)
                if r_on and r_on.get("reply"):
                    return True, str(r_on["reply"])
            except Exception:
                pass
        try:
            from reasoning_engine import executar_raciocinio_estruturado_10_etapas  # type: ignore[import-not-found]
            r10 = executar_raciocinio_estruturado_10_etapas(prompt)
            resumo = "; ".join(r10["verifications"]) if r10["verifications"] else f"Análise estruturada 10 etapas ({r10['complexity']}, confiança {r10['confidence']})."
            return True, resumo
        except Exception as exc:
            return False, str(exc)

    fn = executor_fn or _exec_default
    for cand in plano["candidates"]:
        t0 = time.perf_counter()
        ok, out_txt = fn(cand, texto)
        lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        store.registrar_chamada(cand["id"], ok=ok, latency_ms=lat_ms)
        tentativas.append({"model_id": cand["id"], "ok": ok, "latency_ms": lat_ms})
        if ok and out_txt:
            distilled = False
            # Destila automaticamente respostas de modelos externos/servidores locais para ensinar os modelos próprios!
            if cand["origin"] in {"ONLINE_API", "LOCAL_SERVER"}:
                distilled = store.registrar_trace_destilacao(
                    prompt=texto,
                    category=plano["category"],
                    teacher_model=cand["id"],
                    response_text=out_txt,
                    latency_ms=lat_ms,
                    distill_jsonl=distill_jsonl,
                )
            return {
                "ok": True,
                "category": plano["category"],
                "selected_model": cand["id"],
                "provider": cand["provider"],
                "origin": cand["origin"],
                "failover_used": len(tentativas) > 1,
                "attempts": tentativas,
                "distilled_for_own_models": distilled,
                "reply": out_txt,
                "latency_ms": lat_ms,
            }

    return {
        "ok": False,
        "category": plano["category"],
        "attempts": tentativas,
        "error": "Todos os modelos da cadeia de failover falharam.",
    }


def aprimorar_modelos_proprios_com_destilacao(
    *,
    epochs: int = 16,
    telemetry_db: Path = DEFAULT_TELEMETRY_DB,
    neural_db: Optional[Path] = None,
    forjar_modelfiles: bool = True,
) -> dict[str, Any]:
    """
    Consome traces destilados dos modelos professores (online/locais) e aprimora
    os modelos próprios do ONIX:
      1. Incorpora os traces destilados na memória de longo prazo neural;
      2. Executa o Auto-Treinamento Adaptativo v6.0 (Cosine Annealing + Hard-Example Mining
         + EWC + Promotion Gate com Rollback Automático);
      3. Reconstrói os Modelfiles próprios (`onix-core`, `onix-coder`, `onix-dev`,
         `onix-scientist`, `onix-shield`) via `model_forge`.
    """
    t0 = time.perf_counter()
    store = HybridModelTelemetryStore(db_path=telemetry_db)
    pendentes = store.obter_traces_pendentes(limite=40)

    # Consolida conhecimento destilado na memória neural SQLite
    if pendentes and neural_db is None:
        try:
            from persistent_checkpoint_store import DIM_KEYS, PersistentNeuralStore  # type: ignore[import-not-found]
            pstore = PersistentNeuralStore()
            for tr in pendentes[:15]:
                dk = DIM_KEYS[int(tr["dim_index"]) % len(DIM_KEYS)]
                pstore.consolidar_memoria(
                    fact_key=f"distilled:{tr['trace_sha256'][:12]}",
                    content=f"[{tr['teacher_model']}] {tr['prompt'][:160]} -> {tr['response_excerpt'][:260]}",
                    dim_key=dk,
                )
        except Exception:
            pass

    from auto_training_orchestrator_v6 import (  # type: ignore[import-not-found]
        DEFAULT_DB_PATH as NEURAL_DEFAULT_DB,
        executar_auto_treinamento_adaptativo,
    )
    at_res = executar_auto_treinamento_adaptativo(
        epochs=epochs,
        db_path=neural_db if neural_db is not None else NEURAL_DEFAULT_DB,
        strategy=f"distillation_upgrade_{len(pendentes)}_traces",
    )

    forged_count = 0
    if forjar_modelfiles:
        try:
            from model_forge import forjar_todos  # type: ignore[import-not-found]
            fg = forjar_todos(compilar_ollama=False)
            if isinstance(fg, dict):
                forged_count = int(fg.get("forged_count", len(fg.get("models", []))))
        except Exception:
            forged_count = 0

    if pendentes:
        store.marcar_traces_consumidos([int(t["id"]) for t in pendentes])

    store.registrar_upgrade_proprio(
        traces_used=len(pendentes),
        promoted=bool(at_res.get("promoted")),
        val_acc_after=float(at_res.get("val_acc_after", 0.0)),
        test_acc_after=float(at_res.get("test_acc_after", 0.0)),
        forged_profiles_count=forged_count,
        checkpoint_id=at_res.get("checkpoint_id"),
    )

    return {
        "ok": True,
        "traces_consumed": len(pendentes),
        "auto_training": {
            "run_id": at_res["run_id"],
            "promoted": at_res["promoted"],
            "rollback_triggered": at_res["rollback_triggered"],
            "val_acc_after": at_res["val_acc_after"],
            "test_acc_after": at_res["test_acc_after"],
            "forgetting_delta_pct": at_res["forgetting_delta_pct"],
            "hard_dims": at_res["hard_dims"],
            "checkpoint_id": at_res["checkpoint_id"],
        },
        "forged_modelfiles_updated": forged_count,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def executar_pipeline_cognitivo_completo(
    texto: str,
    *,
    preferencia_modelo: Optional[str] = None,
    pesquisar_online_se_necessario: bool = True,
    aprender_automaticamente: bool = True,
    telemetry_db: Path = DEFAULT_TELEMETRY_DB,
    distill_jsonl: Path = DEFAULT_DISTILL_JSONL,
    executor_fn: Optional[Callable[[dict[str, Any], str], tuple[bool, str]]] = None,
) -> dict[str, Any]:
    """
    Executa TODOS os motores e capacidades adquiridas da ONIX v6.0 em conjunto,
    indo além de qualquer modelo padrão isolado:
      1. Escudo Zero-Trust (detecção de ameaças críticas / Prompt Injection);
      2. Memória Permanente Cache-First & Pesquisa Online Multi-Fontes + Blueprint;
      3. Classificação Neural Real (MLP 64->32->16->16) + Connectoma 512L/16D;
      4. Raciocínio Estruturado 10 Etapas + Verificação Formal AST/Sequências/Contradições;
      5. Alternância Inteligente Multi-Modelo (armazenados + online compatíveis + failover);
      6. Síntese Enriquecida + Destilação Contínua & Aprendizagem Permanente.
    """
    t0 = time.perf_counter()
    motores_ativados: list[str] = []
    evidencias_contexto: list[str] = []

    # 1. Escudo Cibernético Zero-Trust
    try:
        from cyber_shield import inspecionar_texto_ameacas  # type: ignore[import-not-found]
        ameacas = [a for a in inspecionar_texto_ameacas(texto, origem="cognitive_pipeline") if a.get("severity") == "CRITICAL"]
        motores_ativados.append("cyber_shield_zero_trust")
        if ameacas:
            return {
                "ok": False,
                "blocked": True,
                "engines_used": motores_ativados,
                "reply": f"Solicitação bloqueada pelo Escudo Cibernético ONIX ({ameacas[0].get('threat', 'CRITICAL')}).",
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
    except Exception:
        pass

    # 1.5 Gerador Universal de Sites, Sistemas & Estruturas (100% operacional local)
    try:
        from universal_project_generator import responder_criacao_projeto_se_aplicavel  # type: ignore[import-not-found]
        proj_res = responder_criacao_projeto_se_aplicavel(texto)
        if proj_res and proj_res.get("ok"):
            motores_ativados.append("universal_project_generator")
            return {
                "ok": True,
                "reply": str(proj_res["reply"]),
                "selected_model": "onix/scaffold-v6",
                "provider": "onix_native",
                "origin": "OWN_LOCAL",
                "category": "coding",
                "failover_used": False,
                "distilled_for_own_models": False,
                "project": proj_res.get("project"),
                "reasoning_steps": 10,
                "verifications": [f"Projeto gerado em disco: {proj_res['project']['project_dir']}"],
                "contradictions_count": 0,
                "engines_used": motores_ativados,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
    except Exception:
        pass

    # 2. Memória Permanente & Pesquisa Online Cache-First
    research_info: Optional[dict[str, Any]] = None
    try:
        from online_autonomous_research_engine import (  # type: ignore[import-not-found]
            AutonomousKnowledgeHub,
            responder_pesquisa_online_se_aplicavel,
        )
        local_hit = AutonomousKnowledgeHub().buscar_local(texto)
        if local_hit is not None:
            motores_ativados.append("permanent_knowledge_hub_local")
            evidencias_contexto.append(f"[Memória Permanente • {local_hit['topic']}] {local_hit['summary'][:360]}")
            research_info = {"from_cache": True, "topic": local_hit["topic"], "blueprint_dir": local_hit["blueprint_dir"]}
        elif pesquisar_online_se_necessario:
            r_on = responder_pesquisa_online_se_aplicavel(texto)
            if r_on and r_on.get("ok"):
                motores_ativados.append("online_autonomous_research")
                rd = r_on.get("research") or {}
                evidencias_contexto.append(f"[Pesquisa Online Aprendida • {rd.get('topic', '')}] {str(rd.get('summary', ''))[:360]}")
                research_info = {
                    "from_cache": bool(rd.get("from_cache")),
                    "topic": rd.get("topic"),
                    "sources": rd.get("sources_consulted", []),
                    "blueprint_dir": rd.get("blueprint_dir"),
                }
    except Exception:
        pass

    # 3. Classificação Neural Real (MLP) + Connectoma 16D
    dim_prevista = "semantica"
    conf_neural = 0.0
    try:
        from persistent_checkpoint_store import OnixRealNeuralNet, PersistentNeuralStore  # type: ignore[import-not-found]
        net = OnixRealNeuralNet(seed=42)
        PersistentNeuralStore().restaurar_checkpoint(net)
        pred = net.predict(texto)
        dim_prevista = str(pred.get("predicted_dim", "semantica"))
        conf_neural = float(pred.get("confidence", 0.0))
        motores_ativados.append("mlp_neural_real_ewc")
    except Exception:
        pass

    # 4. Raciocínio Estruturado 10 Etapas + Verificações Formais + Contradições
    r10: dict[str, Any] = {}
    try:
        from reasoning_engine import executar_raciocinio_estruturado_10_etapas  # type: ignore[import-not-found]
        r10 = executar_raciocinio_estruturado_10_etapas(texto, evidencias=evidencias_contexto)
        motores_ativados.append("reasoning_engine_10_stages")
    except Exception:
        pass

    # 5. Alternância Inteligente Multi-Modelo (com contexto enriquecido além do modelo padrão)
    prompt_enriquecido = texto
    if evidencias_contexto or r10.get("verifications"):
        ctx_parts = list(evidencias_contexto)
        if r10.get("verifications"):
            ctx_parts.append("Verificações formais ONIX: " + "; ".join(r10["verifications"]))
        prompt_enriquecido = f"{texto}\n\n[Contexto Verificado ONIX ({dim_prevista})]\n" + "\n".join(ctx_parts)

    exec_res = executar_com_alternancia_e_destilacao(
        prompt_enriquecido,
        preferencia_modelo=preferencia_modelo,
        telemetry_db=telemetry_db,
        distill_jsonl=distill_jsonl,
        executor_fn=executor_fn,
        permitir_pesquisa_fallback=False,
    )
    motores_ativados.append(f"hybrid_model:{exec_res.get('selected_model', 'onix/neural-v6')}")

    # 6. Síntese Final (indo além do modelo padrão: agrega provas formais, contradições, blueprint e aprendizagem)
    base_reply = str(exec_res.get("reply") or "")
    extras: list[str] = []
    if r10.get("verifications"):
        extras.append("Provas formais verificadas: " + "; ".join(r10["verifications"]))
    if r10.get("contradictions_detected"):
        extras.append(f"Alerta de consistência: {len(r10['contradictions_detected'])} contradição(ões) detectada(s) nas evidências.")
    if research_info and research_info.get("blueprint_dir"):
        origem_lbl = "Memória Permanente Local (0 buscas online)" if research_info.get("from_cache") else "Pesquisa Online recém-aprendida"
        extras.append(f"Conhecimento ({origem_lbl}) • Blueprint: {research_info['blueprint_dir']}")

    final_reply = base_reply
    if extras:
        final_reply = (base_reply + "\n\n" + "\n".join(extras)).strip()

    # Aprendizagem incremental contínua em memória de longo prazo
    learned_memory = False
    if aprender_automaticamente and len(texto.strip()) >= 12 and final_reply:
        try:
            from persistent_checkpoint_store import PersistentNeuralStore  # type: ignore[import-not-found]
            fkey = "interaction:" + hashlib.sha256(texto.strip().lower().encode("utf-8")).hexdigest()[:16]
            PersistentNeuralStore().consolidar_memoria(
                fact_key=fkey,
                content=f"Q: {texto[:180]} | A: {final_reply[:280]}",
                dim_key=dim_prevista,
            )
            learned_memory = True
            motores_ativados.append("continuous_long_term_learning")
        except Exception:
            pass

    return {
        "ok": bool(exec_res.get("ok")),
        "reply": final_reply,
        "selected_model": exec_res.get("selected_model"),
        "provider": exec_res.get("provider"),
        "origin": exec_res.get("origin"),
        "category": exec_res.get("category"),
        "failover_used": exec_res.get("failover_used", False),
        "distilled_for_own_models": exec_res.get("distilled_for_own_models", False),
        "neural_dimension": dim_prevista,
        "neural_confidence": conf_neural,
        "reasoning_steps": len(r10.get("plan_steps", [])),
        "verifications": r10.get("verifications", []),
        "contradictions_count": len(r10.get("contradictions_detected", [])),
        "research": research_info,
        "learned_in_memory": learned_memory,
        "engines_used": motores_ativados,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def self_test() -> bool:
    """Valida catálogo unificado, failover automático, circuit breaker, destilação e upgrade próprio."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        tdb = td_p / "tel.db"
        ndb = td_p / "neural.db"
        djsonl = td_p / "distill.jsonl"

        cat = descobrir_todos_modelos(sondar_servidores_locais=False, telemetry_db=tdb)
        assert cat["ok"] is True
        assert cat["summary"]["total_cataloged"] >= 15
        assert cat["summary"]["ready_now"] >= 2

        # Simula 2 professores prontos: 1º falha -> DEVE alternar automaticamente para o 2º e destilar!
        cat["models"].insert(0, {"id": "openai/gpt-4o", "provider": "openai", "model": "gpt-4o", "origin": "ONLINE_API", "status": "READY", "specialties": ["coding"], "telemetry": {}})
        cat["models"].insert(1, {"id": "gemini/gemini-2.5-flash", "provider": "gemini", "model": "gemini-2.5-flash", "origin": "ONLINE_API", "status": "READY", "specialties": ["coding"], "telemetry": {}})

        # Patch temporário via executor_fn com catálogo simulado
        store = HybridModelTelemetryStore(db_path=tdb)
        plano = selecionar_cadeia_modelos("Refatore esta funcao Python com teste unitario", catalogo=cat, telemetry_db=tdb)
        assert plano["category"] == "coding"
        assert len(plano["failover_chain"]) >= 3

        def _sim_exec(cand: dict[str, Any], prompt: str) -> tuple[bool, str]:
            if cand["id"] == "openai/gpt-4o":
                return False, "HTTP 429 rate limit"
            return True, f"Resposta especialista de {cand['id']} para: {prompt}"

        # Testa failover com chave simulada no ambiente para que descobrir_todos_modelos marque READY
        prev_o = os.environ.get("OPENAI_API_KEY")
        prev_g = os.environ.get("GEMINI_API_KEY")
        os.environ["OPENAI_API_KEY"] = "test-key-simulated-only"
        os.environ["GEMINI_API_KEY"] = "test-key-simulated-only"
        try:
            res = executar_com_alternancia_e_destilacao(
                "Refatore esta funcao Python com teste unitario",
                preferencia_modelo="openai/gpt-4o",
                telemetry_db=tdb,
                distill_jsonl=djsonl,
                executor_fn=_sim_exec,
            )
            assert res["ok"] is True
            assert res["failover_used"] is True
            assert res["selected_model"] != "openai/gpt-4o"
            assert res["distilled_for_own_models"] is True
            assert djsonl.is_file()
        finally:
            if prev_o is None:
                os.environ.pop("OPENAI_API_KEY", None)
            else:
                os.environ["OPENAI_API_KEY"] = prev_o
            if prev_g is None:
                os.environ.pop("GEMINI_API_KEY", None)
            else:
                os.environ["GEMINI_API_KEY"] = prev_g

        # Testa upgrade dos modelos próprios consumindo o trace destilado
        upg = aprimorar_modelos_proprios_com_destilacao(
            epochs=14,
            telemetry_db=tdb,
            neural_db=ndb,
            forjar_modelfiles=False,
        )
        assert upg["ok"] is True
        assert upg["traces_consumed"] == 1
        assert upg["auto_training"]["promoted"] is True
        assert store.resumo_destilacao()["upgrades_completed"] == 1

        # Testa pipeline cognitivo completo multi-motor
        full = executar_pipeline_cognitivo_completo(
            "Calcule 25 * 4 + 10 e explique arquitetura modular segura",
            pesquisar_online_se_necessario=False,
            aprender_automaticamente=False,
            telemetry_db=tdb,
            distill_jsonl=djsonl,
        )
        assert full["ok"] is True
        assert full["reasoning_steps"] == 10
        assert any("110" in v for v in full["verifications"])
        assert len(full["engines_used"]) >= 3
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="ONIX v6.0 — Orquestrador Híbrido Multi-Modelo & Destilação.")
    parser.add_argument("--catalog", action="store_true", help="Lista todos os modelos locais e online compatíveis.")
    parser.add_argument("--route", type=str, default="", help="Executa roteamento inteligente + failover para um prompt.")
    parser.add_argument("--distill", action="store_true", help="Aprimora os modelos próprios com traces destilados.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("hybrid_model_orchestrator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.catalog:
        print(json.dumps(descobrir_todos_modelos(), ensure_ascii=False, indent=2))
        return 0
    if args.distill:
        print(json.dumps(aprimorar_modelos_proprios_com_destilacao(), ensure_ascii=False, indent=2))
        return 0
    if args.route:
        print(json.dumps(executar_com_alternancia_e_destilacao(args.route), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
