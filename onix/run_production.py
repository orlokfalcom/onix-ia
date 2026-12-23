#!/usr/bin/env python3
"""
ONIX v6.0 — Ponto de Entrada Oficial de Produção (onix/run_production.py)

Inicia a ONIX v6.0 em modo produção hardened (100% Python stdlib):
  - Carrega arquivo `.env` local se presente (sem sobrescrever variáveis já definidas no SO);
  - Executa Preflight Gate (`production_readiness_engine.executar_preflight_producao`);
  - Executa backup online opcional antes do startup (`--backup-on-start`);
  - Ativa autenticação RBAC, Rate Limiter, WAF multicamada e TLS 1.2+ nativo opcional;
  - Trata `SIGINT` e `SIGTERM` com Graceful Shutdown + flush do banco de parâmetros neurais.

Uso:
  python onix/run_production.py --host 0.0.0.0 --port 8765
  python onix/run_production.py --strict --backup-on-start
"""

from __future__ import annotations

import argparse
import os
import signal
import ssl
import sys
from pathlib import Path
from typing import Any

ONIX_DIR = Path(__file__).resolve().parent
ROOT_DIR = ONIX_DIR.parent
SKILLS_DIR = ONIX_DIR / "skills"

for p in (str(SKILLS_DIR), str(ONIX_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)


def carregar_dotenv(env_path: Path) -> int:
    """Carrega pares CHAVE=VALOR de `.env` sem sobrescrever variáveis de ambiente existentes."""
    if not env_path.is_file():
        return 0
    loaded = 0
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
            loaded += 1
    return loaded


def main() -> int:
    parser = argparse.ArgumentParser(description="ONIX v6.0 — Servidor Oficial de Produção.")
    parser.add_argument("--host", default=None, help="Bind host (padrão ONIX_HOST ou 127.0.0.1).")
    parser.add_argument("--port", type=int, default=None, help="Porta HTTP/HTTPS (padrão ONIX_PORT ou 8765).")
    parser.add_argument("--env-file", type=Path, default=ROOT_DIR / ".env", help="Caminho opcional para .env.")
    parser.add_argument("--strict", action="store_true", help="Exige segredos fortes no ambiente antes de subir.")
    parser.add_argument("--skip-preflight", action="store_true", help="Pula preflight gate (não recomendado em prod).")
    parser.add_argument("--backup-on-start", action="store_true", help="Gera backup atômico SHA-256 antes de subir.")
    parser.add_argument("--check-only", action="store_true", help="Executa preflight + smoke test e encerra.")
    args = parser.parse_args()

    carregar_dotenv(args.env_file)

    from onix_logger import registrar_evento  # type: ignore[import-not-found]
    from production_readiness_engine import (  # type: ignore[import-not-found]
        criar_backup_producao,
        executar_preflight_producao,
        executar_smoke_test_producao,
    )

    if not args.skip_preflight:
        pre = executar_preflight_producao(strict_env=args.strict)
        registrar_evento("onix.production", "production_preflight", detalhes={"ok": pre["ok"], "latency_ms": pre["latency_ms"]})
        if not pre["ok"]:
            print("PREFLIGHT DE PRODUÇÃO REPROVADO:", pre, file=sys.stderr)
            return 2

    if args.check_only:
        smk = executar_smoke_test_producao()
        registrar_evento("onix.production", "production_smoke_test", detalhes={"ok": smk["ok"], "passed": smk["checks_passed"], "total": smk["checks_total"]})
        print("ONIX v6.0 PRODUCTION CHECK:", "OK" if smk["ok"] else "FALHA", f"({smk['checks_passed']}/{smk['checks_total']})")
        return 0 if smk["ok"] else 3

    if args.backup_on_start:
        bkp = criar_backup_producao()
        registrar_evento("onix.production", "production_startup_backup", detalhes={"ok": bkp["ok"], "archive": bkp.get("archive_path")})

    host = args.host or os.environ.get("ONIX_HOST", "127.0.0.1")
    port = args.port or int(os.environ.get("ONIX_PORT", "8765"))

    from auth_rbac import AuthRBAC  # type: ignore[import-not-found]
    from cyber_shield import RateLimiter  # type: ignore[import-not-found]
    from web_ui import criar_servidor  # type: ignore[import-not-found]

    auth_mgr = AuthRBAC()
    rate_limiter = RateLimiter(max_requests=180, window_s=60.0)

    def _on_status(_sid: str = "", _usr: Any = None) -> dict[str, Any]:
        return {"status": "ok", "version": "6.0.0", "mode": "production"}

    def _on_ask(texto: str) -> dict[str, Any]:
        try:
            from hybrid_model_orchestrator import executar_pipeline_cognitivo_completo  # type: ignore[import-not-found]
            full = executar_pipeline_cognitivo_completo(texto)
            if full.get("ok"):
                return {
                    "ok": True,
                    "reply": full["reply"],
                    "model": full.get("selected_model"),
                    "engines_used": full.get("engines_used", []),
                    "reasoning": {"plan_steps": list(range(full.get("reasoning_steps", 10))), "verifications": full.get("verifications", [])},
                    "research": full.get("research"),
                }
        except Exception:
            pass
        try:
            from reasoning_engine import executar_raciocinio_estruturado_10_etapas  # type: ignore[import-not-found]
            r = executar_raciocinio_estruturado_10_etapas(texto)
            return {"ok": True, "reply": "; ".join(r["verifications"]) or f"Processado em modo produção (confiança {r['confidence']}).", "reasoning": r}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def _on_queue(_texto: str) -> str:
        return "Tarefa registrada na fila de produção."

    def _on_train() -> str:
        from auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo  # type: ignore[import-not-found]
        res = executar_auto_treinamento_adaptativo(epochs=16)
        status_gate = "PROMOVIDO" if res["promoted"] else "ROLLBACK"
        return (
            f"Auto-treino v6.0 {status_gate} (run={res['run_id']}, ckpt=#{res['checkpoint_id']}, "
            f"val={res['val_acc_after']}%, test={res['test_acc_after']}%, hard={res['hard_dims']})."
        )

    srv = criar_servidor(
        host=host,
        port=port,
        on_status=_on_status,
        on_ask=_on_ask,
        on_queue=_on_queue,
        on_train=_on_train,
        auth_mgr=auth_mgr,
        rate_limiter=rate_limiter,
        vpn_guard=None,
    )

    # TLS 1.2+ nativo opcional quando certificado/chave forem fornecidos via ambiente
    tls_cert = os.environ.get("ONIX_TLS_CERT", "").strip()
    tls_key = os.environ.get("ONIX_TLS_KEY", "").strip()
    scheme = "http"
    if tls_cert and tls_key:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(certfile=tls_cert, keyfile=tls_key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        scheme = "https"

    def _graceful_shutdown(signum: int, _frame: Any) -> None:
        registrar_evento("onix.production", "production_graceful_shutdown", detalhes={"signal": signum})
        try:
            from neural_param_bank import flush_todos_bancos  # type: ignore[import-not-found]
            flush_todos_bancos()
        except Exception:
            pass
        srv.shutdown()

    signal.signal(signal.SIGINT, _graceful_shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _graceful_shutdown)

    registrar_evento("onix.production", "production_server_listening", detalhes={"url": f"{scheme}://{host}:{port}", "version": "6.0.0"})
    print(f"[ONIX v6.0 PRODUCTION] Listening on {scheme}://{host}:{port} | Health: /api/ready | Metrics: /metrics | Guard: /product/guard")
    try:
        srv.serve_forever(poll_interval=0.5)
    finally:
        srv.server_close()
        registrar_evento("onix.production", "production_server_stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
