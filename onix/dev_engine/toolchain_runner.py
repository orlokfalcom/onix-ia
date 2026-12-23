"""Executor real de ferramentas do SO, arquivos seguros, Git, testes e empacotamento ZIP."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

from .contracts import verificar_politica_autonomia


def detectar_ferramentas_ambiente() -> dict[str, dict[str, Any]]:
    """Verifica quais ferramentas de engenharia estão efetivamente instaladas no host."""
    probes = (
        ("python", [sys.executable, "--version"]),
        ("git", ["git", "--version"]),
        ("node", ["node", "--version"]),
        ("docker", ["docker", "--version"]),
        ("go", ["go", "version"]),
        ("rustc", ["rustc", "--version"]),
        ("dotnet", ["dotnet", "--version"]),
        ("php", ["php", "--version"]),
        ("flutter", ["flutter", "--version"]),
    )
    inv: dict[str, dict[str, Any]] = {}
    for name, cmd in probes:
        exe = cmd[0] if name == "python" else shutil.which(cmd[0])
        if not exe:
            inv[name] = {"available": False, "path": None, "version": None}
            continue
        try:
            proc = subprocess.run([exe] + cmd[1:], capture_output=True, text=True, timeout=4, check=False)
            ver = (proc.stdout or proc.stderr or "").strip().splitlines()[0] if (proc.stdout or proc.stderr) else ""
            inv[name] = {"available": proc.returncode == 0, "path": exe, "version": ver[:120]}
        except Exception:
            inv[name] = {"available": False, "path": exe, "version": None}
    return inv


def escrever_arquivo_seguro(workspace_dir: Path, rel_path: str, content: str) -> Path:
    """Grava arquivo estritamente dentro do workspace (anti-Path-Traversal)."""
    root = workspace_dir.resolve()
    dest = (root / rel_path).resolve()
    if not str(dest).startswith(str(root)):
        raise ValueError(f"Tentativa de escrita fora do workspace bloqueada: {rel_path}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    return dest


def executar_comando_isolado(
    cmd: list[str],
    *,
    cwd: Path,
    timeout_s: int = 30,
    action_type: str = "isolated_testing",
) -> dict[str, Any]:
    """Executa comando real sem shell (`shell=False`) respeitando a política de autonomia."""
    pol = verificar_politica_autonomia(action_type)
    if not pol["allowed"]:
        return {"ok": False, "returncode": -1, "stdout": "", "stderr": pol["reason"], "blocked_by_policy": True}
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
            "blocked_by_policy": False,
        }
    except Exception as exc:
        return {"ok": False, "returncode": -1, "stdout": "", "stderr": str(exc), "blocked_by_policy": False}


def inicializar_git_e_commitar(workspace_dir: Path, branch: str = "dev", message: str = "feat: initial ONIX DEV ENGINE full-stack release") -> dict[str, Any]:
    """Inicializa repositório Git real, cria branch de desenvolvimento e faz commit versionado."""
    git_exe = shutil.which("git")
    if not git_exe:
        return {"ok": False, "available": False, "error": "git não instalado no ambiente."}

    steps = [
        [git_exe, "init"],
        [git_exe, "config", "user.name", "ONIX DEV ENGINE"],
        [git_exe, "config", "user.email", "dev-engine@onix.local"],
        [git_exe, "checkout", "-B", branch],
        [git_exe, "add", "-A"],
        [git_exe, "commit", "-m", message],
    ]
    for cmd in steps:
        res = executar_comando_isolado(cmd, cwd=workspace_dir, timeout_s=20, action_type="dev_branch_refactor")
        if not res["ok"] and "nothing to commit" not in (res["stdout"] + res["stderr"]).lower():
            return {"ok": False, "available": True, "failed_cmd": " ".join(cmd), "stderr": res["stderr"], "stdout": res["stdout"]}

    rev = executar_comando_isolado([git_exe, "rev-parse", "--short", "HEAD"], cwd=workspace_dir, timeout_s=10, action_type="code_analysis")
    st = executar_comando_isolado([git_exe, "status", "--short"], cwd=workspace_dir, timeout_s=10, action_type="code_analysis")
    return {
        "ok": rev["ok"],
        "available": True,
        "branch": branch,
        "commit_hash": rev["stdout"].strip(),
        "clean_working_tree": st["stdout"].strip() == "",
    }


def empacotar_release_zip(workspace_dir: Path, slug: str, version: str = "1.0.0") -> dict[str, Any]:
    """Gera pacote ZIP de release com manifesto SHA-256 dos artefatos."""
    dist_dir = workspace_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dist_dir / f"{slug}_v{version}.zip"

    hashes: dict[str, str] = {}
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(workspace_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(workspace_dir).as_posix()
            if rel.startswith(".git/") or rel.startswith("dist/") or "__pycache__" in rel:
                continue
            data = p.read_bytes()
            hashes[rel] = hashlib.sha256(data).hexdigest()
            zf.writestr(rel, data)
        manifest = json.dumps({"slug": slug, "version": version, "files_count": len(hashes), "sha256": hashes}, indent=2)
        zf.writestr("RELEASE_MANIFEST.json", manifest)

    zip_sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    return {
        "ok": zip_path.is_file(),
        "zip_path": str(zip_path),
        "zip_size_kb": round(zip_path.stat().st_size / 1024.0, 2),
        "zip_sha256": zip_sha,
        "files_packaged": len(hashes),
    }
