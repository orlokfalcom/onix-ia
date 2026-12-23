"""Memória Técnica Persistente do ONIX DEV ENGINE (SQLite WAL, isolada por projeto)."""

from __future__ import annotations

from contextlib import contextmanager
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

DEFAULT_DEV_MEMORY_DB = Path(__file__).resolve().parent.parent / "memory" / "dev_engine_memory.db"


class TechnicalMemoryStore:
    """Armazena projetos, arquiteturas aprovadas, erros->soluções, padrões e histórico de versões."""

    def __init__(self, db_path: Path = DEFAULT_DEV_MEMORY_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA journal_mode = WAL")
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS dev_projects (
                    project_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    slug TEXT NOT NULL,
                    stack_json TEXT NOT NULL,
                    architecture TEXT NOT NULL,
                    workspace_dir TEXT NOT NULL,
                    git_branch TEXT NOT NULL DEFAULT 'dev',
                    latest_version TEXT NOT NULL DEFAULT '0.1.0',
                    status TEXT NOT NULL DEFAULT 'IN_PROGRESS',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS dev_architectures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL REFERENCES dev_projects(project_id) ON DELETE CASCADE,
                    pattern TEXT NOT NULL,
                    justification TEXT NOT NULL,
                    adr_md TEXT NOT NULL,
                    approved INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS dev_error_solutions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL REFERENCES dev_projects(project_id) ON DELETE CASCADE,
                    error_signature TEXT NOT NULL,
                    root_cause TEXT NOT NULL,
                    fix_applied TEXT NOT NULL,
                    verified INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS dev_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    name TEXT NOT NULL,
                    language TEXT NOT NULL,
                    snippet TEXT NOT NULL,
                    reuse_count INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE(category, name, language)
                );
                CREATE TABLE IF NOT EXISTS dev_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL REFERENCES dev_projects(project_id) ON DELETE CASCADE,
                    version_tag TEXT NOT NULL,
                    commit_hash TEXT NOT NULL,
                    tests_passed INTEGER NOT NULL,
                    tests_total INTEGER NOT NULL,
                    release_zip TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def registrar_projeto(
        self,
        *,
        project_id: str,
        name: str,
        slug: str,
        stack: dict[str, str],
        architecture: str,
        workspace_dir: str,
        git_branch: str = "dev",
        latest_version: str = "1.0.0",
        status: str = "VERIFIED",
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO dev_projects (project_id, name, slug, stack_json, architecture, workspace_dir, git_branch, latest_version, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    stack_json = excluded.stack_json,
                    architecture = excluded.architecture,
                    workspace_dir = excluded.workspace_dir,
                    git_branch = excluded.git_branch,
                    latest_version = excluded.latest_version,
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (project_id, name, slug, json.dumps(stack, ensure_ascii=False), architecture, workspace_dir, git_branch, latest_version, status, now, now),
            )

    def registrar_arquitetura(self, project_id: str, pattern: str, justification: str, adr_md: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO dev_architectures (project_id, pattern, justification, adr_md, approved, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                (project_id, pattern, justification, adr_md, datetime.now(timezone.utc).isoformat()),
            )

    def registrar_solucao_erro(self, project_id: str, error_signature: str, root_cause: str, fix_applied: str, verified: bool = True) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO dev_error_solutions (project_id, error_signature, root_cause, fix_applied, verified, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (project_id, error_signature[:240], root_cause[:400], fix_applied[:400], 1 if verified else 0, datetime.now(timezone.utc).isoformat()),
            )

    def registrar_padrao(self, category: str, name: str, language: str, snippet: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO dev_patterns (category, name, language, snippet, reuse_count, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                ON CONFLICT(category, name, language) DO UPDATE SET
                    reuse_count = reuse_count + 1,
                    snippet = excluded.snippet
                """,
                (category, name, language, snippet[:1200], now),
            )

    def registrar_versao(self, project_id: str, version_tag: str, commit_hash: str, tests_passed: int, tests_total: int, release_zip: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO dev_versions (project_id, version_tag, commit_hash, tests_passed, tests_total, release_zip, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (project_id, version_tag, commit_hash, int(tests_passed), int(tests_total), release_zip, datetime.now(timezone.utc).isoformat()),
            )

    def listar_projetos(self, limite: int = 30) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM dev_projects ORDER BY updated_at DESC LIMIT ?", (max(1, min(100, limite)),)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["stack"] = json.loads(d.pop("stack_json", "{}"))
            out.append(d)
        return out

    def obter_historico_projeto(self, project_id: str) -> dict[str, Any]:
        """Recupera memória técnica estritamente isolada para um único `project_id`."""
        with self._conn() as conn:
            proj = conn.execute("SELECT * FROM dev_projects WHERE project_id = ?", (project_id,)).fetchone()
            archs = [dict(r) for r in conn.execute("SELECT * FROM dev_architectures WHERE project_id = ?", (project_id,)).fetchall()]
            fixes = [dict(r) for r in conn.execute("SELECT * FROM dev_error_solutions WHERE project_id = ?", (project_id,)).fetchall()]
            vers = [dict(r) for r in conn.execute("SELECT * FROM dev_versions WHERE project_id = ?", (project_id,)).fetchall()]
        return {
            "project": dict(proj) if proj else None,
            "architectures": archs,
            "error_solutions": fixes,
            "versions": vers,
        }

    def buscar_solucoes_reutilizaveis(self, error_text: str, limite: int = 5) -> list[dict[str, Any]]:
        """Reutiliza lições técnicas anteriores sem misturar dados privados de projetos."""
        tok = (error_text or "").strip().split()[0][:40] if (error_text or "").strip() else ""
        with self._conn() as conn:
            if tok:
                rows = conn.execute(
                    "SELECT error_signature, root_cause, fix_applied, verified FROM dev_error_solutions WHERE verified = 1 AND error_signature LIKE ? ORDER BY id DESC LIMIT ?",
                    (f"%{tok}%", limite),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT error_signature, root_cause, fix_applied, verified FROM dev_error_solutions WHERE verified = 1 ORDER BY id DESC LIMIT ?",
                    (limite,),
                ).fetchall()
        return [dict(r) for r in rows]
