#!/usr/bin/env python3
"""
ONIX Skill — Sincronização Unificada de Habilidades Cross-Platform (skill_sync_mesh.py)

Sincroniza habilidades entre Windows, Web (Painel/GitHub Pages) e Android
através de um manifesto assinado com HMAC-SHA256:
- 45+ skills Python catalogadas com hash SHA-256;
- 39 skills atômicas (15 Engenharia + 12 Raciocínio + 12 Interação Humana);
- Exportação automática de `docs/skills_manifest.json` para o cliente Web;
- Sincronização P2P entre células (`sincronizar_com_peer`).

100% Python stdlib, zero dependências externas.

Uso CLI:
  python3 skills/skill_sync_mesh.py manifest
  python3 skills/skill_sync_mesh.py export-web
  python3 skills/skill_sync_mesh.py test
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import platform
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
DOCS_DIR = BASE_DIR.parent / "docs"
SYNC_CACHE_FILE = MEMORY_DIR / "synced_skills_state.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


def _sha256_curto(arq: Path) -> str:
    h = hashlib.sha256()
    with arq.open("rb") as fh:
        for bloco in iter(lambda: fh.read(32768), b""):
            h.update(bloco)
    return h.hexdigest()[:16]


def gerar_manifesto_skills(assinar: bool = True) -> dict[str, Any]:
    """Gera o manifesto unificado de todas as habilidades da ONIX (Windows/Web/Android)."""
    py_skills: list[dict[str, Any]] = []
    if SKILLS_DIR.is_dir():
        for arq in sorted(SKILLS_DIR.glob("*.py")):
            if arq.name == "__init__.py":
                continue
            py_skills.append({"name": arq.stem, "file": arq.name, "sha256": _sha256_curto(arq)})

    atomic_skills: list[dict[str, Any]] = []
    try:
        from human_interaction_skills import HUMAN_SKILLS  # type: ignore[import-not-found]
        for s in HUMAN_SKILLS:
            atomic_skills.append({"id": s["id"], "name": s["name"], "pack": "interacao_humana", "priority": s["priority"]})
    except Exception:
        pass
    try:
        from reasoning_engine import REASONING_SKILLS  # type: ignore[import-not-found]
        for s in REASONING_SKILLS:
            atomic_skills.append({"id": s["id"], "name": s["name"], "pack": "raciocinio", "priority": s["priority"]})
    except Exception:
        pass
    try:
        from dev_engineering_skills import DEV_SKILLS  # type: ignore[import-not-found]
        for s in DEV_SKILLS:
            atomic_skills.append({"id": s["id"], "name": s["name"], "pack": "engenharia_dev", "priority": s["priority"]})
    except Exception:
        pass

    manifesto: dict[str, Any] = {
        "system": "ONIX",
        "version": "2.5",
        "platform": f"{platform.system()}/{platform.machine()}",
        "host": platform.node(),
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "python_skills_count": len(py_skills),
        "atomic_skills_count": len(atomic_skills),
        "total_capabilities": len(py_skills) + len(atomic_skills),
        "python_skills": py_skills,
        "atomic_skills": atomic_skills,
    }
    if assinar:
        try:
            from mesh_cluster import assinar_pacote_p2p  # type: ignore[import-not-found]
            manifesto = assinar_pacote_p2p(manifesto)
        except Exception:
            pass
    return manifesto


def mesclar_manifesto_remoto(remoto: dict[str, Any], cache_path: Path = SYNC_CACHE_FILE) -> dict[str, Any]:
    """Registra e mescla habilidades recebidas de outra célula (Windows, Web ou Android)."""
    atual = {}
    if cache_path.exists():
        try:
            atual = json.loads(cache_path.read_text(encoding="utf-8"))
        except ValueError:
            atual = {}

    peers: dict[str, Any] = atual.get("peers", {})
    origem = str(remoto.get("host") or remoto.get("platform") or "peer_remoto")
    peers[origem] = {
        "platform": str(remoto.get("platform", "unknown")),
        "python_skills_count": int(remoto.get("python_skills_count", 0)),
        "atomic_skills_count": int(remoto.get("atomic_skills_count", 0)),
        "synced_at": dt.datetime.now().isoformat(timespec="seconds"),
    }

    local_man = gerar_manifesto_skills(assinar=False)
    ids_locais = {s["id"] for s in local_man["atomic_skills"]}
    novas_remotas = [s for s in remoto.get("atomic_skills", []) if isinstance(s, dict) and s.get("id") and s["id"] not in ids_locais]

    estado = {
        "last_sync": dt.datetime.now().isoformat(timespec="seconds"),
        "local_total": local_man["total_capabilities"],
        "peers": peers,
        "remote_extra_skills": novas_remotas[:50],
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(estado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "peer": origem,
        "local_capabilities": local_man["total_capabilities"],
        "remote_capabilities": int(remoto.get("total_capabilities", 0)),
        "new_skills_discovered": len(novas_remotas),
        "connected_platforms": list(peers.keys()),
    }


def exportar_manifesto_web(destino: Path = DOCS_DIR / "skills_manifest.json") -> Path:
    """Exporta manifesto limpo para o GitHub Pages / clientes Web e Android."""
    man = gerar_manifesto_skills(assinar=False)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destino


def sincronizar_com_peer(peer_url: str, timeout_s: float = 4.0) -> dict[str, Any]:
    """Busca o manifesto de habilidades de outra célula ONIX e mescla localmente."""
    url = peer_url.strip().rstrip("/") + "/api/skills/manifest"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ONIX-SkillSync/2.5"})
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            remoto = json.loads(resp.read().decode("utf-8"))
        return mesclar_manifesto_remoto(remoto)
    except Exception as exc:
        return {"ok": False, "error": str(exc), "peer_url": peer_url}


def self_test() -> bool:
    """Valida geração de manifesto assinado, mesclagem cross-platform e exportação Web."""
    man = gerar_manifesto_skills(assinar=True)
    assert man["python_skills_count"] >= 40
    assert man["atomic_skills_count"] >= 39
    assert "sig" in man

    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        remoto_sim = {
            "host": "android-cell-01",
            "platform": "Android/arm64",
            "python_skills_count": 0,
            "atomic_skills_count": 1,
            "total_capabilities": 1,
            "atomic_skills": [{"id": "skill_mobile_gesto_v1", "name": "Gesto Mobile", "pack": "mobile", "priority": "média"}],
        }
        res = mesclar_manifesto_remoto(remoto_sim, cache_path=tdp / "sync.json")
        assert res["ok"] is True and res["new_skills_discovered"] == 1
        exp = exportar_manifesto_web(tdp / "web_manifest.json")
        assert exp.exists()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincronizador cross-platform de habilidades da ONIX.")
    parser.add_argument("action", choices=["manifest", "export-web", "sync", "test"])
    parser.add_argument("--peer", default="")
    args = parser.parse_args()

    if args.action == "test":
        ok = self_test()
        print("skill_sync_mesh self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.action == "export-web":
        p = exportar_manifesto_web()
        print("Manifesto Web exportado:", p)
        return 0
    if args.action == "sync" and args.peer:
        print(json.dumps(sincronizar_com_peer(args.peer), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(gerar_manifesto_skills(assinar=True), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
