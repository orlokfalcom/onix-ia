"""Contratos compartilhados entre os 12 agentes do ONIX DEV ENGINE e Política de Autonomia."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUTONOMY_ALLOWED: frozenset[str] = frozenset({
    "code_analysis",
    "architecture_planning",
    "dev_file_generation",
    "isolated_testing",
    "reversible_bugfix",
    "documentation_generation",
    "dev_branch_refactor",
    "local_release_zip",
})

REQUIRES_AUTHORIZATION: frozenset[str] = frozenset({
    "data_deletion",
    "production_mutation",
    "external_publication",
    "irreversible_migration",
    "critical_infra_change",
    "credential_usage",
    "cost_generating_operation",
})


def verificar_politica_autonomia(action: str, explicitly_authorized: bool = False) -> dict[str, Any]:
    """Aplica autonomia progressiva: bloqueia operações críticas sem aprovação explícita."""
    act = (action or "").strip().lower()
    if act in AUTONOMY_ALLOWED:
        return {"allowed": True, "action": act, "tier": "AUTONOMY_ALLOWED", "reason": "Operação segura em ambiente de desenvolvimento."}
    if act in REQUIRES_AUTHORIZATION:
        if explicitly_authorized:
            return {"allowed": True, "action": act, "tier": "AUTHORIZED_CRITICAL", "reason": "Autorização explícita confirmada."}
        return {
            "allowed": False,
            "action": act,
            "tier": "REQUIRES_AUTHORIZATION",
            "reason": f"Operação crítica '{act}' exige autorização explícita prévia com análise de impacto.",
        }
    return {
        "allowed": False,
        "action": act,
        "tier": "UNKNOWN_ACTION",
        "reason": f"Ação '{act}' não consta na política de autonomia liberada.",
    }


@dataclass
class ProjectSpec:
    project_id: str
    name: str
    slug: str
    prompt: str
    architecture_style: str = "Clean Modular Monolith (Full Stack)"
    frontend_stack: str = "HTML5 + CSS3 + Vanilla JS + PWA"
    backend_stack: str = "Python 3 stdlib HTTP REST API + PBKDF2/HMAC Auth"
    database_stack: str = "SQLite 3 (WAL + FK + Índices + Migrações SQL)"
    mobile_stack: str = "PWA Offline-First + Flutter Cross-Platform Scaffold"
    devops_stack: str = "Docker + Docker Compose + GitHub Actions CI/CD + Nginx"
    functional_requirements: list[str] = field(default_factory=list)
    non_functional_requirements: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    risks: list[dict[str, str]] = field(default_factory=list)
    decisions: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "slug": self.slug,
            "prompt": self.prompt,
            "architecture_style": self.architecture_style,
            "frontend_stack": self.frontend_stack,
            "backend_stack": self.backend_stack,
            "database_stack": self.database_stack,
            "mobile_stack": self.mobile_stack,
            "devops_stack": self.devops_stack,
            "functional_requirements": list(self.functional_requirements),
            "non_functional_requirements": list(self.non_functional_requirements),
            "constraints": list(self.constraints),
            "risks": list(self.risks),
            "decisions": list(self.decisions),
        }


@dataclass
class AgentReport:
    agent_name: str
    stage: str
    ok: bool
    summary: str
    files_created: list[str] = field(default_factory=list)
    files_modified: list[str] = field(default_factory=list)
    checks_run: list[dict[str, Any]] = field(default_factory=list)
    issues_found: list[dict[str, Any]] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    latency_ms: float = 0.0
    timestamp_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "stage": self.stage,
            "ok": self.ok,
            "summary": self.summary,
            "files_created": list(self.files_created),
            "files_modified": list(self.files_modified),
            "checks_run": list(self.checks_run),
            "issues_found": list(self.issues_found),
            "metrics": dict(self.metrics),
            "latency_ms": round(self.latency_ms, 2),
            "timestamp_utc": self.timestamp_utc,
        }


@dataclass
class AgentContext:
    spec: ProjectSpec
    workspace_dir: Path
    toolchain: dict[str, Any]
    reports: list[AgentReport] = field(default_factory=list)
    shared_state: dict[str, Any] = field(default_factory=dict)

    def add_report(self, report: AgentReport) -> None:
        self.reports.append(report)
