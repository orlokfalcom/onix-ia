#!/usr/bin/env python3
"""
ONIX v6.0 — Motor de Curadoria, Refinamento & Enriquecimento de Todo o Conhecimento Armazenado
(knowledge_refinement_engine.py)

Audita, higieniza, deduplica, reclassifica, reindexa (FTS5) e enriquece TODAS as
bases de conhecimento persistentes em `onix/memory/` (100% Python stdlib):
  1. Inventário e diagnóstico de integridade (`PRAGMA integrity_check`) em todos os `.db`;
  2. Reclassificação inteligente e reconstrução do Grafo Conceitual + FTS5 em
     `autonomous_knowledge_hub.db` (atualizando também `blueprint.json` e `ARCHITECTURE.md`);
  3. Deduplicação segura de `semantic_memory.db`, `fast_learning_sm2.db` e corpora `*.jsonl`;
  4. Enriquecimento multidisciplinar permanente (consolidando pilares de Engenharia Full Stack,
     Segurança Zero-Trust/OWASP, Ciência de Dados/Antifraude, DevOps/SRE, IA/MLOps e Educação DUA
     nas camadas Hub FTS5 + Memória Neural SQLite + SM-2 + Memória Semântica);
  5. Otimização SQLite (`PRAGMA optimize`) + ciclo de consolidação neural com Promotion Gate.

Uso CLI:
  py -3 onix/skills/knowledge_refinement_engine.py --audit
  py -3 onix/skills/knowledge_refinement_engine.py --refine
  py -3 onix/skills/knowledge_refinement_engine.py --test
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
REPORT_FILE = MEMORY_DIR / "knowledge_refinement_report.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Núcleo de Conhecimento Fundamental de Alta Densidade (100% verificado, sem dados fabricados)
CORE_ENRICHMENT_TOPICS: list[dict[str, Any]] = [
    {
        "topic": "Engenharia de Software Clean Architecture e SOLID",
        "summary": (
            "Arquitetura limpa separa domínio puro, casos de uso, adaptadores de infraestrutura e interfaces de entrega. "
            "Os 5 princípios SOLID (Responsabilidade Única, Aberto-Fechado, Substituição de Liskov, Segregação de Interfaces "
            "e Inversão de Dependência) reduzem acoplamento, facilitam testes unitários determinísticos e garantem evolução segura."
        ),
        "items": [
            {"source": "ONIX Core Engineering", "title": "Clean Architecture & SOLID", "snippet": "Separação de camadas com inversão de dependência usando Python, TypeScript, PostgreSQL e testes automatizados.", "url": ""},
        ],
    },
    {
        "topic": "Seguranca OWASP Top 10 e DevSecOps",
        "summary": (
            "Segurança por concepção aplica controle de acesso RBAC/ABAC, hash forte (Argon2id/PBKDF2), proteção contra "
            "SQL Injection (consultas parametrizadas), XSS (escape rigoroso), CSRF, SSRF (bloqueio de IPs privados), "
            "gestão de segredos sem credenciais hardcoded, auditoria AST e conformidade com LGPD."
        ),
        "items": [
            {"source": "ONIX Security Engineering", "title": "OWASP Top 10 & Zero Trust", "snippet": "Controles defensivos de API, criptografia TLS 1.3, WAF, FIM SHA-256 e auditoria contínua.", "url": ""},
        ],
    },
    {
        "topic": "Ciencia de Dados Estatistica e Prevencao a Fraudes",
        "summary": (
            "Ciência de dados confiável combina limpeza de dados, estatística descritiva e inferencial, detecção de anomalias "
            "(Z-Score, IQR, isolamento), validação estrita em 3 splits (treino, validação, teste independente) e motores "
            "antifraude explicáveis combinando regras determinísticas com scoring comportamental."
        ),
        "items": [
            {"source": "ONIX Data & Risk Lab", "title": "Analytics, ETL e Antifraude Explicável", "snippet": "Pipelines ETL/ELT com Python, SQL, PostgreSQL, SQLite e explicabilidade de risco transacional.", "url": ""},
        ],
    },
    {
        "topic": "DevOps SRE Observabilidade e Producao",
        "summary": (
            "Operação confiável em produção exige probes /live e /ready, métricas Prometheus, logs estruturados com "
            "X-Request-ID, containers não-root read-only, backups online atômicos com verificação SHA-256, CI/CD "
            "automatizado, preflight gates e planos de rollback testados."
        ),
        "items": [
            {"source": "ONIX SRE Operations", "title": "Observabilidade e Alta Disponibilidade", "snippet": "Docker, Kubernetes, Nginx, Prometheus, GitHub Actions, backup online SQLite/PostgreSQL e encerramento gracioso.", "url": ""},
        ],
    },
    {
        "topic": "Engenharia de IA Treinamento Neural e MLOps",
        "summary": (
            "Sistemas de IA verificáveis exigem gradientes validados numericamente, regularização contra esquecimento "
            "catastrófico (EWC + Replay), Cosine Annealing, Early Stopping, Promotion Gate com rollback automático, "
            "roteamento híbrido multi-modelo com circuit breaker e destilação sanitizada de conhecimento."
        ),
        "items": [
            {"source": "ONIX AI Research", "title": "Backpropagation, EWC, MLOps e Destilação", "snippet": "Python, PyTorch, SQLite, pgvector, embeddings, RAG e avaliação reproduzível sem data leakage.", "url": ""},
        ],
    },
    {
        "topic": "Pedagogia DUA Avaliacao e Alinhamento Curricular",
        "summary": (
            "Engenharia pedagógica de qualidade combina Desenho Universal para a Aprendizagem (DUA), acessibilidade WCAG "
            "para leitores de tela, alinhamento verificável a LDB/BNCC/CNCT/DCNs sem inventar códigos, avaliações com "
            "gabarito comentado sem padrões textuais e exportação interoperável em HTML, DOCX, CSV e SCORM 1.2."
        ),
        "items": [
            {"source": "ONIX Educa", "title": "DUA, Acessibilidade e Padrões LMS", "snippet": "Design instrucional, metodologias ativas (PBL, sala invertida), rubricas e pacotes SCORM 1.2.", "url": ""},
        ],
    },
]


@contextmanager
def _sqlite_conn(db_path: Path):
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def auditar_conhecimento_armazenado(memory_dir: Path = MEMORY_DIR) -> dict[str, Any]:
    """Inventaria todos os bancos SQLite e arquivos JSONL de conhecimento em `memory_dir`."""
    dbs: list[dict[str, Any]] = []
    total_records = 0
    all_healthy = True

    if memory_dir.is_dir():
        for db in sorted(memory_dir.glob("*.db")):
            info: dict[str, Any] = {
                "name": db.name,
                "size_kb": round(db.stat().st_size / 1024.0, 2),
                "integrity_ok": False,
                "tables": {},
            }
            try:
                with _sqlite_conn(db) as conn:
                    ic = conn.execute("PRAGMA integrity_check").fetchone()
                    info["integrity_ok"] = bool(ic and str(ic[0]).lower() == "ok")
                    if not info["integrity_ok"]:
                        all_healthy = False
                    tbls = [
                        str(r[0])
                        for r in conn.execute(
                            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts%'"
                        ).fetchall()
                    ]
                    for t in tbls:
                        try:
                            cnt = int(conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0])
                            info["tables"][t] = cnt
                            total_records += cnt
                        except Exception:
                            info["tables"][t] = -1
            except Exception as exc:
                info["error"] = str(exc)
                all_healthy = False
            dbs.append(info)

    jsonls: list[dict[str, Any]] = []
    if memory_dir.is_dir():
        for jf in sorted(memory_dir.glob("*.jsonl")):
            lines = [ln for ln in jf.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
            jsonls.append({"name": jf.name, "size_kb": round(jf.stat().st_size / 1024.0, 2), "lines": len(lines)})

    return {
        "ok": all_healthy,
        "databases_count": len(dbs),
        "total_sqlite_records": total_records,
        "jsonl_files_count": len(jsonls),
        "databases": dbs,
        "jsonl_files": jsonls,
    }


def _deduplicar_jsonl(path: Path) -> dict[str, int]:
    """Remove linhas vazias, JSON corrompido e duplicatas exatas em arquivo JSONL."""
    if not path.is_file():
        return {"before": 0, "after": 0, "removed": 0}
    raw_lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    seen: set[str] = set()
    clean: list[str] = []
    for ln in raw_lines:
        try:
            obj = json.loads(ln)
            canon = json.dumps(obj, ensure_ascii=False, sort_keys=True)
        except Exception:
            continue
        h = hashlib.sha256(canon.encode("utf-8")).hexdigest()
        if h not in seen:
            seen.add(h)
            clean.append(ln)
    if len(clean) != len(raw_lines):
        path.write_text("\n".join(clean) + ("\n" if clean else ""), encoding="utf-8")
    return {"before": len(raw_lines), "after": len(clean), "removed": len(raw_lines) - len(clean)}


def _deduplicar_semantic_memory(db_path: Path) -> dict[str, int]:
    """Remove registros duplicados ou vazios em `semantic_memory.db` mantendo o mais recente."""
    if not db_path.is_file():
        return {"before": 0, "after": 0, "removed": 0}
    with _sqlite_conn(db_path) as conn:
        tbls = {str(r[0]) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "memories" not in tbls:
            return {"before": 0, "after": 0, "removed": 0}
        cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(memories)").fetchall()}
        text_col = "text" if "text" in cols else ("content" if "content" in cols else "")
        if not text_col or "id" not in cols:
            return {"before": 0, "after": 0, "removed": 0}
        rows = conn.execute(f'SELECT id, "{text_col}" FROM memories ORDER BY id DESC').fetchall()
        before = len(rows)
        seen: set[str] = set()
        to_delete: list[int] = []
        for r in rows:
            txt = " ".join(str(r[text_col] or "").split()).strip()
            if len(txt) < 8:
                to_delete.append(int(r["id"]))
                continue
            key = hashlib.sha256(txt.lower().encode("utf-8")).hexdigest()
            if key in seen:
                to_delete.append(int(r["id"]))
            else:
                seen.add(key)
        if to_delete:
            conn.executemany("DELETE FROM memories WHERE id = ?", [(i,) for i in to_delete])
        conn.execute("PRAGMA optimize")
    return {"before": before, "after": before - len(to_delete), "removed": len(to_delete)}


def _refinar_e_enriquecer_knowledge_hub(
    hub_db: Path,
    blueprints_dir: Path,
    corpus_path: Path,
    persistir_subsistemas: bool = True,
) -> dict[str, Any]:
    """Reclassifica tópicos existentes, sanitiza, reconstrói FTS5/grafo e enriquece com pilares fundamentais."""
    from online_autonomous_research_engine import (  # type: ignore[import-not-found]
        AutonomousKnowledgeHub,
        classificar_dominio,
        construir_estrutura_desenvolvimento,
        pesquisar_aprender_e_estruturar,
        sanitizar_texto_externo,
    )

    hub = AutonomousKnowledgeHub(db_path=hub_db, blueprints_dir=blueprints_dir)
    reclassified = 0

    # 1. Reclassifica e reconstrói blueprints/FTS5 de todos os tópicos já salvos
    existing = hub.listar_topicos(limite=200)
    for item in existing:
        local = hub.buscar_local(item["topic"])
        if not local:
            continue
        itens_fmt = [
            {
                "source": str(c.get("source_name", "local")),
                "title": sanitizar_texto_externo(str(c.get("title", "")))[0],
                "snippet": sanitizar_texto_externo(str(c.get("content", "")))[0],
                "url": str(c.get("source_url", "")),
            }
            for c in local.get("chunks", [])
        ]
        summary_clean, inj_cnt = sanitizar_texto_externo(str(local.get("summary", "")))
        new_dom, _ = classificar_dominio(local["topic"], " ".join(c["snippet"] for c in itens_fmt))
        if new_dom != local["domain"]:
            reclassified += 1
        bp = construir_estrutura_desenvolvimento(local["topic"], itens_fmt, summary_clean)
        hub.salvar_assunto_aprendido(
            assunto=local["topic"],
            summary=summary_clean,
            itens=itens_fmt,
            blueprint=bp,
            sanitized_injections=inj_cnt,
        )

    # 2. Enriquecimento permanente com os 6 pilares técnicos fundamentais (sem sobrescrever tópicos mais ricos)
    enriched_now = 0
    for core_t in CORE_ENRICHMENT_TOPICS:
        ja_existe = hub.buscar_local(core_t["topic"])
        if ja_existe is not None:
            continue

        def _local_seed_fetcher(_tema: str, _timeout: float, _seed: dict[str, Any] = core_t) -> dict[str, Any]:
            return {"ok": True, "items": _seed["items"], "summary": _seed["summary"]}

        res = pesquisar_aprender_e_estruturar(
            core_t["topic"],
            hub_db=hub_db,
            blueprints_dir=blueprints_dir,
            corpus_path=corpus_path,
            persistir_subsistemas=persistir_subsistemas,
            fetcher_fn=_local_seed_fetcher,
        )
        if res.get("ok"):
            enriched_now += 1

    final_topics = hub.listar_topicos(limite=200)
    return {
        "topics_before": len(existing),
        "topics_reclassified": reclassified,
        "core_topics_enriched": enriched_now,
        "topics_after": len(final_topics),
    }


def aprimorar_todo_conhecimento(
    *,
    memory_dir: Path = MEMORY_DIR,
    executar_consolidacao_neural: bool = True,
    persistir_relatorio: bool = True,
) -> dict[str, Any]:
    """Executa o pipeline completo de curadoria, deduplicação, reclassificação, enriquecimento e otimização."""
    t0 = time.perf_counter()
    before_audit = auditar_conhecimento_armazenado(memory_dir)

    # 1. Deduplicação de todos os arquivos JSONL
    jsonl_stats: dict[str, dict[str, int]] = {}
    jsonl_removed_total = 0
    for jf in sorted(memory_dir.glob("*.jsonl")):
        st = _deduplicar_jsonl(jf)
        jsonl_stats[jf.name] = st
        jsonl_removed_total += st["removed"]

    # 2. Deduplicação da Memória Semântica
    sem_stats = _deduplicar_semantic_memory(memory_dir / "semantic_memory.db")

    # 3. Reclassificação, Reindexação FTS5, Grafo Conceitual e Enriquecimento do Knowledge Hub
    eh_prod = memory_dir.resolve() == MEMORY_DIR.resolve()
    hub_stats = _refinar_e_enriquecer_knowledge_hub(
        hub_db=memory_dir / "autonomous_knowledge_hub.db",
        blueprints_dir=memory_dir / "knowledge_blueprints",
        corpus_path=memory_dir / "online_learned_corpus.jsonl",
        persistir_subsistemas=eh_prod,
    )

    # 4. Otimização de todos os bancos SQLite (PRAGMA optimize)
    dbs_optimized = 0
    for db in sorted(memory_dir.glob("*.db")):
        try:
            with _sqlite_conn(db) as conn:
                conn.execute("PRAGMA optimize")
            dbs_optimized += 1
        except Exception:
            pass

    # 5. Consolidação Neural com Promotion Gate (sem degradação silenciosa)
    neural_consolidation: dict[str, Any] = {"executed": False}
    if executar_consolidacao_neural:
        try:
            from auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo  # type: ignore[import-not-found]
            at = executar_auto_treinamento_adaptativo(
                epochs=12,
                patience=4,
                db_path=memory_dir / "onix_neural_state.db",
                strategy="knowledge_refinement_consolidation",
            )
            neural_consolidation = {
                "executed": True,
                "run_id": at["run_id"],
                "promoted": at["promoted"],
                "val_acc_after": at["val_acc_after"],
                "test_acc_after": at["test_acc_after"],
                "forgetting_delta_pct": at["forgetting_delta_pct"],
                "checkpoint_id": at["checkpoint_id"],
            }
        except Exception as exc:
            neural_consolidation = {"executed": False, "error": str(exc)}

    after_audit = auditar_conhecimento_armazenado(memory_dir)

    report = {
        "ok": bool(after_audit["ok"]),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "before_summary": {
            "databases_count": before_audit["databases_count"],
            "total_sqlite_records": before_audit["total_sqlite_records"],
        },
        "after_summary": {
            "databases_count": after_audit["databases_count"],
            "total_sqlite_records": after_audit["total_sqlite_records"],
            "all_sqlite_integrity_ok": after_audit["ok"],
        },
        "knowledge_hub_refinement": hub_stats,
        "semantic_memory_dedup": sem_stats,
        "jsonl_dedup_removed_total": jsonl_removed_total,
        "dbs_optimized": dbs_optimized,
        "neural_consolidation": neural_consolidation,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }

    if persistir_relatorio:
        try:
            (memory_dir / "knowledge_refinement_report.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    return report


def self_test() -> bool:
    """Valida deduplicação JSONL/SQLite, reclassificação de domínio e enriquecimento em diretório isolado."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        # Cria JSONL com duplicata + linha corrompida
        jf = td_p / "sample.jsonl"
        jf.write_text('{"a":1}\n{"a": 1}\nINVALID_JSON\n{"a":2}\n', encoding="utf-8")

        # Cria semantic_memory.db com duplicatas e entrada vazia
        sdb = td_p / "semantic_memory.db"
        with _sqlite_conn(sdb) as conn:
            conn.execute("CREATE TABLE memories (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT)")
            conn.executemany("INSERT INTO memories (text) VALUES (?)", [
                ("Conhecimento válido sobre segurança Zero Trust",),
                ("Conhecimento válido sobre segurança Zero Trust",),
                ("curto",),
                ("Arquitetura limpa e modular em Python",),
            ])

        rep = aprimorar_todo_conhecimento(
            memory_dir=td_p,
            executar_consolidacao_neural=True,
            persistir_relatorio=True,
        )
        assert rep["ok"] is True
        assert rep["jsonl_dedup_removed_total"] == 2
        assert rep["semantic_memory_dedup"]["removed"] == 2
        assert rep["semantic_memory_dedup"]["after"] == 2
        assert rep["knowledge_hub_refinement"]["core_topics_enriched"] == len(CORE_ENRICHMENT_TOPICS)
        assert rep["neural_consolidation"]["executed"] is True
        assert (td_p / "knowledge_refinement_report.json").is_file()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="ONIX v6.0 — Curadoria e Enriquecimento de Todo o Conhecimento.")
    parser.add_argument("--audit", action="store_true", help="Audita todas as bases em onix/memory.")
    parser.add_argument("--refine", action="store_true", help="Executa curadoria, deduplicação, reclassificação e enriquecimento.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("knowledge_refinement_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.audit:
        print(json.dumps(auditar_conhecimento_armazenado(), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(aprimorar_todo_conhecimento(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
