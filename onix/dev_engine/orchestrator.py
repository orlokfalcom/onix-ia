"""Orquestrador Central do ONIX DEV ENGINE — Ciclo Autônomo de 7 Etapas com 12 Agentes."""

from __future__ import annotations

import re
import time
import unicodedata
import uuid
from pathlib import Path
from typing import Any, Optional

from .agents import ALL_AGENT_CLASSES
from .contracts import AgentContext, ProjectSpec
from .technical_memory import DEFAULT_DEV_MEMORY_DB, TechnicalMemoryStore
from .toolchain_runner import detectar_ferramentas_ambiente

DEFAULT_DEV_WORKSPACES = Path(__file__).resolve().parent.parent / "generated_projects" / "fullstack_apps"


def _slugify(texto: str) -> str:
    nfkd = unicodedata.normalize("NFD", (texto or "").lower())
    clean = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    slug = re.sub(r"[^a-z0-9]+", "_", clean).strip("_")
    return slug[:40] or "onix_fullstack_app"


class OnixDevOrchestrator:
    """Coordena os 12 agentes especializados nas 7 etapas do ciclo de desenvolvimento."""

    def __init__(
        self,
        *,
        workspaces_root: Path = DEFAULT_DEV_WORKSPACES,
        memory_db: Path = DEFAULT_DEV_MEMORY_DB,
    ) -> None:
        self.workspaces_root = Path(workspaces_root)
        self.memory = TechnicalMemoryStore(db_path=memory_db)

    def status(self) -> dict[str, Any]:
        return {
            "ok": True,
            "engine": "ONIX DEV ENGINE v6.0",
            "agents_count": len(ALL_AGENT_CLASSES),
            "agents": [cls.name for cls in ALL_AGENT_CLASSES],
            "toolchain": detectar_ferramentas_ambiente(),
            "projects_in_memory": len(self.memory.listar_projetos(limite=100)),
        }

    def construir_aplicacao_fullstack(
        self,
        prompt: str,
        *,
        project_name: Optional[str] = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        name = (project_name or "").strip() or prompt.strip()[:48] or "ONIX Full Stack App"
        slug = _slugify(name)
        project_id = f"proj_{slug}_{uuid.uuid4().hex[:6]}"
        workspace_dir = (self.workspaces_root / slug).resolve()
        workspace_dir.mkdir(parents=True, exist_ok=True)

        spec = ProjectSpec(project_id=project_id, name=name, slug=slug, prompt=prompt)
        toolchain = detectar_ferramentas_ambiente()
        ctx = AgentContext(spec=spec, workspace_dir=workspace_dir, toolchain=toolchain)

        for agent_cls in ALL_AGENT_CLASSES:
            agent = agent_cls()
            rep = agent.run(ctx)
            ctx.add_report(rep)

        all_ok = all(r.ok for r in ctx.reports)
        git_info = ctx.shared_state.get("git") or {}
        zip_info = ctx.shared_state.get("release_zip") or {}

        # Persiste na Memória Técnica (isolada por project_id)
        self.memory.registrar_projeto(
            project_id=project_id,
            name=name,
            slug=slug,
            stack={
                "frontend": spec.frontend_stack,
                "backend": spec.backend_stack,
                "database": spec.database_stack,
                "mobile": spec.mobile_stack,
                "devops": spec.devops_stack,
            },
            architecture=spec.architecture_style,
            workspace_dir=str(workspace_dir),
            git_branch=str(git_info.get("branch", "dev")),
            latest_version="1.0.0",
            status="VERIFIED" if all_ok else "NEEDS_ATTENTION",
        )
        self.memory.registrar_arquitetura(
            project_id=project_id,
            pattern=spec.architecture_style,
            justification="Separação Clean Architecture validada por QA e Reviewer.",
            adr_md=str(ctx.shared_state.get("adr_md", "")),
        )
        for fx in ctx.shared_state.get("debugger_fixes") or []:
            self.memory.registrar_solucao_erro(
                project_id=project_id,
                error_signature=fx.get("file", "runtime_error"),
                root_cause=fx.get("root_cause", ""),
                fix_applied=fx.get("fix_applied", ""),
                verified=all_ok,
            )
        self.memory.registrar_padrao(
            category="security_auth",
            name="PBKDF2_HMAC_Token",
            language="python",
            snippet="hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 120_000)",
        )
        self.memory.registrar_versao(
            project_id=project_id,
            version_tag="1.0.0",
            commit_hash=str(git_info.get("commit_hash", "local")),
            tests_passed=1 if all_ok else 0,
            tests_total=1,
            release_zip=str(zip_info.get("zip_path", "")),
        )

        files_all = sorted(
            p.relative_to(workspace_dir).as_posix()
            for p in workspace_dir.rglob("*")
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
        )

        return {
            "ok": all_ok,
            "project_id": project_id,
            "name": name,
            "slug": slug,
            "workspace_dir": str(workspace_dir),
            "spec": spec.to_dict(),
            "agents_executed": len(ctx.reports),
            "reports": [r.to_dict() for r in ctx.reports],
            "files_created": files_all,
            "git": git_info,
            "release_zip": zip_info,
            "toolchain": toolchain,
            "delivery_standard": {
                "install": "Python 3.10+ (zero dependências externas obrigatórias)",
                "run": f"python {workspace_dir / 'backend' / 'server.py'}",
                "test": f"python -m unittest discover -s {workspace_dir / 'tests'} -v",
                "evolution_recommendations": [
                    "Migrar SQLite para PostgreSQL 16 quando houver concorrência multi-instância.",
                    "Ativar HTTPS via Nginx/Caddy com TLS 1.3 em ambiente de produção.",
                ],
            },
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }


def executar_dev_engine(prompt: str, *, project_name: Optional[str] = None) -> dict[str, Any]:
    return OnixDevOrchestrator().construir_aplicacao_fullstack(prompt, project_name=project_name)
