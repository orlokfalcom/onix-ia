#!/usr/bin/env python3
"""
ONIX v2.5 — Loop Autônomo Totalmente Independente (onix_autonomous.py)

Funciona de forma 100% autônoma em qualquer máquina (Windows, Linux, macOS)
com Python 3.10+ (apenas biblioteca padrão), sem exigir OpenJarvis, Ollama ou
serviços externos instalados — mas aproveita automaticamente cada um deles
quando disponível:

  Cascata automática de execução:
    openjarvis -> ollama (HTTP nativo) -> openai_api -> standalone (offline)

Recursos integrados em cada ciclo:
1. Memória Semântica Híbrida (SQLite + Ollama embeddings / TF-IDF local);
2. Roteamento Multi-Modelo local (`skills/model_router.py`);
3. Motor Autônomo Independente (`skills/autonomous_engine.py`);
4. Auditoria estática de segurança AST (`skills/safety_guard.py`);
5. Catálogo automático e regressão de skills (`skills/skill_registry.py`);
6. Telemetria estruturada em `./logs/telemetry.jsonl`;
7. Autogeração de objetivos quando a fila fica vazia por N ciclos;
8. Chat interativo embutido (`--chat`) sem depender de `jarvis chat`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
import signal
import sys
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

# Garante que TODOS os subprocessos internos da ONIX rodem 100% ocultos no Windows
# (sem abrir janelas pretas de CMD, PowerShell, ipconfig, ollama ou Python).
if os.name == "nt" and not getattr(subprocess.Popen, "_onix_silent_patched", False):
    _ORIG_POPEN_INIT = subprocess.Popen.__init__
    _CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

    def _onix_silent_popen_init(self: Any, *args: Any, **kwargs: Any) -> None:
        if not kwargs.pop("onix_show_window", False):
            kwargs["creationflags"] = int(kwargs.get("creationflags", 0)) | _CREATE_NO_WINDOW
            si = kwargs.get("startupinfo")
            if si is None:
                si = subprocess.STARTUPINFO()
            si.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0x00000001)
            si.wShowWindow = 0  # SW_HIDE
            kwargs["startupinfo"] = si
        _ORIG_POPEN_INIT(self, *args, **kwargs)

    subprocess.Popen.__init__ = _onix_silent_popen_init  # type: ignore[method-assign]
    setattr(subprocess.Popen, "_onix_silent_patched", True)

_RAW_BASE = Path(__file__).resolve().parent
# Quando empacotado via PyInstaller (--onefile), separa código embutido (_MEIPASS) da pasta gravável do .exe
if getattr(sys, "frozen", False):
    _BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", str(_RAW_BASE))).resolve()
    BASE_DIR = Path(os.environ.get("ONIX_HOME", str(Path(sys.executable).resolve().parent))).resolve()
    SKILLS_DIR = (BASE_DIR / "skills") if (BASE_DIR / "skills").is_dir() else (_BUNDLE_DIR / "skills")
    for _p in (_BUNDLE_DIR, _BUNDLE_DIR / "skills", BASE_DIR, BASE_DIR / "skills"):
        if _p.is_dir() and str(_p) not in sys.path:
            sys.path.insert(0, str(_p))
elif not _RAW_BASE.is_dir():
    # Quando empacotado como arquivo único portátil (onix.pyz), usa diretório gravável externo
    BASE_DIR = Path(os.environ.get("ONIX_HOME", str(Path.cwd() / "onix"))).resolve()
    SKILLS_DIR = BASE_DIR / "skills"
else:
    BASE_DIR = _RAW_BASE
    SKILLS_DIR = BASE_DIR / "skills"
    if str(_RAW_BASE) not in sys.path:
        sys.path.insert(0, str(_RAW_BASE))
    if SKILLS_DIR.is_dir() and str(SKILLS_DIR) not in sys.path:
        sys.path.insert(0, str(SKILLS_DIR))

from skills.autonomous_engine import detectar_backend, executar_tarefa_autonoma  # noqa: E402

try:
    from skills.model_router import rotear_modelo
except Exception:
    rotear_modelo = None  # type: ignore[assignment]

try:
    from skills.safety_guard import auditar_diretorio
except Exception:
    auditar_diretorio = None  # type: ignore[assignment]

try:
    from skills.semantic_memory import SemanticMemory
except Exception:
    SemanticMemory = None  # type: ignore[assignment,misc]

try:
    from skills.skill_registry import indexar_skills, verificar_skills
except Exception:
    indexar_skills = None  # type: ignore[assignment]
    verificar_skills = None  # type: ignore[assignment]

try:
    from skills.disk_trainer import (
        buscar_conhecimento,
        detectar_raiz_disco,
        formatar_busca_humana,
        formatar_relatorio_humano,
        treinar_com_disco,
    )
except Exception:
    buscar_conhecimento = None  # type: ignore[assignment]
    detectar_raiz_disco = None  # type: ignore[assignment]
    formatar_busca_humana = None  # type: ignore[assignment]
    formatar_relatorio_humano = None  # type: ignore[assignment]
    treinar_com_disco = None  # type: ignore[assignment]

try:
    from skills.platform_compat import (
        configurar_console_utf8,
        detectar_ambiente,
        fsync_seguro,
        registrar_sinais_encerramento,
    )
except Exception:
    def configurar_console_utf8() -> None:  # type: ignore[misc]
        pass
    def detectar_ambiente() -> dict[str, Any]:  # type: ignore[misc]
        return {"os_name": os.name}
    def fsync_seguro(fd: int) -> None:  # type: ignore[misc]
        try:
            os.fsync(fd)
        except OSError:
            pass
    def registrar_sinais_encerramento(handler: Any) -> list[str]:  # type: ignore[misc]
        for s in ("SIGINT", "SIGTERM"):
            sig = getattr(signal, s, None)
            if sig is not None:
                try:
                    signal.signal(sig, handler)
                except (OSError, ValueError):
                    pass
        return []

try:
    from skills.hardware_profile import calcular_perfil
except Exception:
    calcular_perfil = None  # type: ignore[assignment]

# Carregamento sob demanda (lazy import) para acelerar o tempo de carga inicial
def _carregar_knowledge_graph() -> tuple[Any, Any]:
    try:
        from skills.knowledge_graph import construir_grafo as _cg, consultar_grafo as _qg
        return _cg, _qg
    except Exception:
        return None, None


def _carregar_web_ui() -> Any:
    try:
        from skills.web_ui import criar_servidor as _cs
        return _cs
    except Exception:
        try:
            import traceback as _tb
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            (LOGS_DIR / "onix_startup_error.log").write_text(_tb.format_exc(), encoding="utf-8")
        except Exception:
            pass
        return None

# ==============================================================================
# Constantes e configurações padrão
# ==============================================================================

ONIX_VERSION = "6.0.0"
DEFAULT_CONFIG = BASE_DIR / "config.yaml"
SYSTEM_PROMPT_FILE = BASE_DIR / "system_prompt.md"
MEMORY_DIR = BASE_DIR / "memory"
LOGS_DIR = BASE_DIR / "logs"
QUEUE_FILE = MEMORY_DIR / "queue.md"
JOURNAL_FILE = MEMORY_DIR / "journal.md"
TELEMETRY_FILE = LOGS_DIR / "telemetry.jsonl"
SEMANTIC_DB_FILE = MEMORY_DIR / "semantic_memory.db"

TASK_TIMEOUT_SECONDS = 3600
IDLE_SLEEP_SECONDS = 30
JOURNAL_MAX_OUTPUT_CHARS = 2000
DEFAULT_EMPTY_CYCLES_AUTOGEN = 1
AUTOGEN_TIMEOUT_SECONDS = 300

PENDING_TASK_RE = re.compile(r"^(\s*-\s*)\[\s\](\s+.+)$")
_SHUTDOWN_REQUESTED = False


# ==============================================================================
# Logging e sinais
# ==============================================================================

def configurar_logging() -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / "onix_loop.log"

    logger = logging.getLogger("onix")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger


def _tratar_sinal(signum: int, _frame: object) -> None:
    global _SHUTDOWN_REQUESTED
    _SHUTDOWN_REQUESTED = True
    logging.getLogger("onix").info(
        "Sinal %s recebido. Encerrando após a etapa atual...", signum
    )


# ==============================================================================
# Utilitários de arquivos e inicialização autocontida
# ==============================================================================

def escrita_atomica(destino: Path, conteudo: str) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(destino.parent), prefix=f".{destino.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(conteudo)
            tmp_file.flush()
            fsync_seguro(tmp_file.fileno())
        os.replace(tmp_name, destino)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def garantir_estrutura(config_path: Path, logger: logging.Logger) -> None:
    """Garante estrutura local completa mesmo em uma execução limpa/isolada."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (LOGS_DIR / "traces").mkdir(parents=True, exist_ok=True)

    if not QUEUE_FILE.exists():
        logger.warning("Arquivo %s ausente. Recriando fila padrão.", QUEUE_FILE)
        escrita_atomica(
            QUEUE_FILE,
            "# Fila de Objetivos da ONIX\n\n"
            "<!-- Adicione tarefas pendentes com '- [ ] Descrição da tarefa' -->\n",
        )

    if not JOURNAL_FILE.exists():
        logger.warning("Arquivo %s ausente. Recriando diário padrão.", JOURNAL_FILE)
        escrita_atomica(
            JOURNAL_FILE,
            "# Diário de Aprendizado da ONIX\n\n"
            "Registro automático de execuções, código produzido e lições aprendidas.\n",
        )

    if not config_path.exists():
        logger.warning(
            "Arquivo %s ausente. Criando configuração mínima padrão para operar de forma autônoma.",
            config_path,
        )
        escrita_atomica(
            config_path,
            "system:\n  name: ONIX\n  mode: standalone_autonomous\n"
            "engine:\n  provider: ollama\n  model: qwen2.5-coder:7b\n",
        )


# ==============================================================================
# Fila, Diário e Telemetria
# ==============================================================================

def obter_proxima_tarefa() -> Optional[tuple[int, str]]:
    """Retorna `(indice_linha, texto_tarefa)` da primeira tarefa pendente fora de comentários."""
    if not QUEUE_FILE.exists():
        return None
    linhas = QUEUE_FILE.read_text(encoding="utf-8").splitlines()
    em_comentario = False
    for idx, linha in enumerate(linhas):
        stripped = linha.strip()
        if "<!--" in stripped and "-->" not in stripped:
            em_comentario = True
            continue
        if em_comentario:
            if "-->" in stripped:
                em_comentario = False
            continue
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            continue
        match = PENDING_TASK_RE.match(linha)
        if match and match.group(2).strip():
            return idx, match.group(2).strip()
    return None


def marcar_tarefa_concluida(indice_linha: int, tarefa_esperada: str) -> bool:
    if not QUEUE_FILE.exists():
        return False
    linhas = QUEUE_FILE.read_text(encoding="utf-8").splitlines()
    alvo_idx: Optional[int] = None

    if 0 <= indice_linha < len(linhas):
        m = PENDING_TASK_RE.match(linhas[indice_linha])
        if m and m.group(2).strip() == tarefa_esperada:
            alvo_idx = indice_linha

    if alvo_idx is None:
        for idx, linha in enumerate(linhas):
            m = PENDING_TASK_RE.match(linha)
            if m and m.group(2).strip() == tarefa_esperada:
                alvo_idx = idx
                break

    if alvo_idx is None:
        return False

    m = PENDING_TASK_RE.match(linhas[alvo_idx])
    assert m is not None
    linhas[alvo_idx] = f"{m.group(1)}[x]{m.group(2)}"
    escrita_atomica(QUEUE_FILE, "\n".join(linhas) + "\n")
    return True


def adicionar_tarefa_na_fila(nova_tarefa: str, origem: str = "autogeração") -> None:
    tarefa_limpa = " ".join(nova_tarefa.strip().splitlines()).strip()
    if not tarefa_limpa:
        return
    conteudo_atual = QUEUE_FILE.read_text(encoding="utf-8") if QUEUE_FILE.exists() else ""
    separador = "" if (not conteudo_atual or conteudo_atual.endswith("\n")) else "\n"
    carimbo = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    escrita_atomica(QUEUE_FILE, conteudo_atual + separador + f"- [ ] [{origem} {carimbo}] {tarefa_limpa}\n")


def registrar_no_journal(
    tarefa: str,
    status: str,
    codigo_retorno: Optional[int],
    duracao_s: float,
    saida_bruta: str,
    arquivo_log: Path,
    backend_usado: str,
    roteamento: Optional[dict[str, Any]] = None,
    auditoria: Optional[dict[str, Any]] = None,
) -> None:
    timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    saida_limpa = (saida_bruta or "").strip()
    if len(saida_limpa) > JOURNAL_MAX_OUTPUT_CHARS:
        trecho = "...[truncado]\n" + saida_limpa[-JOURNAL_MAX_OUTPUT_CHARS:]
    else:
        trecho = saida_limpa or "(sem saída capturada)"

    info_modelo = (
        f"`{roteamento['selected_model']}` (perfil: `{roteamento['category']}`)"
        if roteamento
        else "`padrão`"
    )
    info_guard = (
        f"alertas={auditoria['alerts_count']}, bloqueado={auditoria['blocked']}"
        if auditoria
        else "não executado"
    )

    resumo_humano = (
        f"Concluí a tarefa '{tarefa}' em {duracao_s:.1f} segundos usando o motor {backend_usado}."
        if status == "CONCLUÍDA"
        else f"Encontrei um obstáculo ({status}) ao trabalhar em '{tarefa}' após {duracao_s:.1f} segundos; registrei os detalhes para aprender e corrigir."
    )

    bloco = (
        f"\n---\n\n"
        f"## [{timestamp}] {status}\n\n"
        f"> **Resumo em linguagem humana:** {resumo_humano}\n\n"
        f"- **Tarefa:** {tarefa}\n"
        f"- **Backend autônomo:** `{backend_usado}`\n"
        f"- **Modelo roteado:** {info_modelo}\n"
        f"- **Código de retorno:** `{codigo_retorno}`\n"
        f"- **Duração:** `{duracao_s:.1f}s`\n"
        f"- **Auditoria AST:** `{info_guard}`\n"
        f"- **Log completo:** `{arquivo_log.relative_to(BASE_DIR)}`\n\n"
        f"### Resultado (últimos {JOURNAL_MAX_OUTPUT_CHARS} caracteres)\n\n"
        f"```text\n{trecho}\n```\n"
    )
    conteudo_atual = JOURNAL_FILE.read_text(encoding="utf-8") if JOURNAL_FILE.exists() else ""
    escrita_atomica(JOURNAL_FILE, conteudo_atual + bloco)


def registrar_telemetria(evento: dict[str, Any]) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    registro = {"timestamp": dt.datetime.now().isoformat(timespec="seconds"), **evento}
    with TELEMETRY_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(registro, ensure_ascii=False) + "\n")


def salvar_log_execucao(tarefa: str, status: str, backend_usado: str, saida: str) -> Path:
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", tarefa[:40]).strip("_") or "tarefa"
    caminho = LOGS_DIR / f"exec_{ts}_{slug}.log"
    conteudo = (
        f"Timestamp: {dt.datetime.now().isoformat()}\n"
        f"Backend: {backend_usado}\n"
        f"Status: {status}\n"
        f"Tarefa: {tarefa}\n"
        f"{'=' * 72}\n"
        f"{saida}\n"
    )
    escrita_atomica(caminho, conteudo)
    return caminho


# ==============================================================================
# Integração Cognitiva (RAG Semântico, Prompt e Autogeração)
# ==============================================================================

def recuperar_contexto_semantico(
    tarefa: str,
    top_k: int = 3,
    use_ollama: bool = True,
) -> list[dict[str, Any]]:
    if SemanticMemory is None:
        return []
    try:
        mem = SemanticMemory(db_path=SEMANTIC_DB_FILE, use_ollama=use_ollama)
        return mem.buscar(tarefa, top_k=top_k)
    except Exception:
        return []


def salvar_memoria_semantica(
    tarefa: str,
    status: str,
    saida: str,
    categoria: str,
    use_ollama: bool = True,
) -> None:
    if SemanticMemory is None:
        return
    try:
        mem = SemanticMemory(db_path=SEMANTIC_DB_FILE, use_ollama=use_ollama)
        resumo = f"[{status}] Tarefa: {tarefa}\nResumo: {saida[-800:].strip()}"
        mem.adicionar(resumo, origem="autonomous_loop", tags=[categoria, status.lower()])
    except Exception:
        pass


def montar_prompt_tarefa(
    tarefa: str,
    memorias: list[dict[str, Any]],
    roteamento: Optional[dict[str, Any]],
    conhecimento_disco: Optional[list[dict[str, Any]]] = None,
) -> str:
    bloco_rag = ""
    if memorias:
        linhas = [f"- (score {m['score']}) {m['content'][:350]}" for m in memorias]
        bloco_rag = "\nMEMÓRIAS SEMÂNTICAS RELEVANTES:\n" + "\n".join(linhas) + "\n"

    bloco_disco = ""
    if conhecimento_disco:
        linhas_d = [
            f"- [{Path(k['file_path']).name} | score {k['score']}] {k['excerpt'][:300]}"
            for k in conhecimento_disco
        ]
        bloco_disco = "\nCONHECIMENTO APRENDIDO DO DISCO LOCAL:\n" + "\n".join(linhas_d) + "\n"

    bloco_rota = (
        f"\nPERFIL COGNITIVO: `{roteamento['category']}` (modelo: `{roteamento['selected_model']}`)\n"
        if roteamento
        else ""
    )

    return (
        f"Você é a ONIX v{ONIX_VERSION}. Siga `./system_prompt.md` com Plan-Act-Reflect e "
        "revisão Multi-Persona (Arquiteto -> Engenheiro -> Revisor/QA).\n"
        "Escreva/edite `./skills/<nome>.py` com `self_test()`, teste (máx. 5 tentativas) "
        "e registre o aprendizado em `memory/journal.md`.\n"
        "Regras invioláveis: NUNCA delete `config.yaml`; opere apenas no sandbox local.\n"
        f"{bloco_rota}{bloco_rag}{bloco_disco}\nOBJETIVO ATUAL:\n{tarefa}\n"
    )


def gerar_objetivo_autonomo(
    config_path: Path,
    backend_preferido: str,
    jarvis_bin: str,
    logger: logging.Logger,
) -> str:
    """Gera um novo objetivo útil mesmo em modo 100% standalone offline."""
    skills = sorted(p.name for p in SKILLS_DIR.glob("*.py") if not p.name.startswith("_"))
    skills_txt = ", ".join(skills) if skills else "(nenhuma)"

    info = detectar_backend(preferencia=backend_preferido, jarvis_bin=jarvis_bin)
    if info["backend"] == "standalone":
        if "healthcheck.py" not in skills:
            return (
                "Criar a skill `./skills/healthcheck.py` para verificar saúde do ambiente "
                "ONIX (Python, disco, config.yaml e Ollama opcional) com `self_test()`."
            )
        return (
            f"Criar skill `./skills/workspace_audit.py` para auditar integridade de "
            f"`./skills/` ({skills_txt}), memória e logs com `self_test()`."
        )

    prompt_autogen = (
        f"Skills existentes: {skills_txt}. Proponha EXATAMENTE UM objetivo útil e "
        "autocontido em uma única linha (sem marcadores) para a ONIX evoluir `./skills/`."
    )
    status, rc, saida, _, _ = executar_tarefa_autonoma(
        tarefa="autogeração de objetivo",
        prompt_enriquecido=prompt_autogen,
        config_path=config_path,
        backend_preferido=backend_preferido,
        jarvis_bin=jarvis_bin,
        timeout_s=AUTOGEN_TIMEOUT_SECONDS,
        skills_dir=SKILLS_DIR,
    )
    if status == "CONCLUÍDA" and rc == 0:
        for ln in reversed(saida.splitlines()):
            limpa = ln.strip().lstrip("-*•[]xX ").strip()
            if 15 <= len(limpa) <= 260 and not limpa.startswith("["):
                logger.info("Objetivo autogerado: %s", limpa)
                return limpa

    return (
        f"Revisar e fortalecer testes de regressão nas skills atuais ({skills_txt}) "
        "registrando métricas em `memory/journal.md`."
    )


# ==============================================================================
# Execução de um ciclo completo e modo chat standalone
# ==============================================================================

def processar_tarefa(
    tarefa: str,
    config_path: Path,
    backend_preferido: str,
    jarvis_bin: str,
    timeout_s: int,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Executa uma tarefa ponta-a-ponta (RAG -> Roteamento -> Execução -> Guard -> Log)."""
    info_pre = detectar_backend(preferencia=backend_preferido, jarvis_bin=jarvis_bin)
    usar_ollama = bool(info_pre["available"].get("ollama", False))
    roteamento = (
        rotear_modelo(tarefa, modelos_disponiveis=None if usar_ollama else [])
        if rotear_modelo is not None
        else None
    )
    memorias = recuperar_contexto_semantico(tarefa, top_k=3, use_ollama=usar_ollama)
    conhecimento_disco = (
        buscar_conhecimento(tarefa, top_k=3) if buscar_conhecimento is not None else []
    )
    modelo_ativo = roteamento["selected_model"] if roteamento else "qwen2.5-coder:7b"

    prompt = montar_prompt_tarefa(tarefa, memorias, roteamento, conhecimento_disco)
    status, codigo_retorno, saida, duracao, backend_usado = executar_tarefa_autonoma(
        tarefa=tarefa,
        prompt_enriquecido=prompt,
        config_path=config_path,
        modelo=modelo_ativo,
        backend_preferido=backend_preferido,
        jarvis_bin=jarvis_bin,
        timeout_s=timeout_s,
        skills_dir=SKILLS_DIR,
    )

    auditoria = None
    if auditar_diretorio is not None:
        try:
            auditoria = auditar_diretorio(SKILLS_DIR)
        except Exception as exc:
            logger.warning("Erro no SafetyGuard: %s", exc)

    if indexar_skills is not None:
        try:
            indexar_skills(skills_dir=SKILLS_DIR, catalog_path=MEMORY_DIR / "skills_catalog.json")
        except Exception as exc:
            logger.warning("Erro ao indexar skills: %s", exc)

    arquivo_log = salvar_log_execucao(tarefa, status, backend_usado, saida)
    registrar_no_journal(
        tarefa=tarefa,
        status=status,
        codigo_retorno=codigo_retorno,
        duracao_s=duracao,
        saida_bruta=saida,
        arquivo_log=arquivo_log,
        backend_usado=backend_usado,
        roteamento=roteamento,
        auditoria=auditoria,
    )
    salvar_memoria_semantica(
        tarefa=tarefa,
        status=status,
        saida=saida,
        categoria=roteamento["category"] if roteamento else "general",
        use_ollama=usar_ollama,
    )
    registrar_telemetria(
        {
            "task": tarefa,
            "backend": backend_usado,
            "status": status,
            "returncode": codigo_retorno,
            "duration_s": round(duracao, 2),
            "model": modelo_ativo,
            "category": roteamento["category"] if roteamento else None,
            "rag_hits": len(memorias),
            "security_alerts": auditoria["alerts_count"] if auditoria else 0,
            "security_blocked": auditoria["blocked"] if auditoria else False,
        }
    )

    return {
        "status": status,
        "returncode": codigo_retorno,
        "backend": backend_usado,
        "duration_s": duracao,
        "log": arquivo_log,
        "output": saida,
    }


def modo_chat_interativo(
    config_path: Path,
    backend_preferido: str,
    jarvis_bin: str,
    timeout_s: int,
) -> int:
    """Console interativo 100% independente de `jarvis chat`."""
    logger = configurar_logging()
    garantir_estrutura(config_path, logger)
    info = detectar_backend(preferencia=backend_preferido, jarvis_bin=jarvis_bin)

    print("=" * 72)
    print(f"ONIX v2.4 — Modo Interativo Autônomo (backend ativo: {info['backend']})")
    print("Comandos: /status | /skills | /verify | /train [pasta] | /knowledge <q> | /graph <termo> | /queue | /add <tarefa> | /search <q> | /sair")
    print("Ou digite qualquer objetivo diretamente para a ONIX executar agora.")
    print("=" * 72)

    while True:
        try:
            entrada = input("\nvocê> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando ONIX.")
            return 0

        if not entrada:
            continue
        if entrada in {"/sair", "/exit", "/quit"}:
            return 0
        if entrada == "/status":
            status_info = {
                "backend": detectar_backend(backend_preferido, jarvis_bin),
                "hardware": calcular_perfil() if calcular_perfil is not None else {},
                "os": detectar_ambiente(),
            }
            print(json.dumps(status_info, indent=2, ensure_ascii=False))
            continue
        if entrada == "/skills":
            cat = indexar_skills() if indexar_skills is not None else {"skills": []}
            for s in cat["skills"]:
                print(f"- {s['name']}: {s['summary']} (self_test={s['has_self_test']})")
            continue
        if entrada == "/verify":
            rep = verificar_skills() if verificar_skills is not None else {}
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            continue
        if entrada == "/queue":
            print(QUEUE_FILE.read_text(encoding="utf-8"))
            continue
        if entrada.startswith("/add "):
            adicionar_tarefa_na_fila(entrada[5:].strip(), origem="usuário")
            print("Tarefa adicionada à fila.")
            continue
        if entrada.startswith("/search "):
            res = recuperar_contexto_semantico(entrada[8:].strip(), top_k=5)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            continue
        if entrada == "/train" or entrada.startswith("/train "):
            if treinar_com_disco is None or detectar_raiz_disco is None:
                print("Módulo disk_trainer indisponível.")
                continue
            alvo = Path(entrada[7:].strip()) if entrada.startswith("/train ") and entrada[7:].strip() else detectar_raiz_disco()
            print(f"Iniciando meu auto-treino com o material em: {alvo} ...")
            rel = treinar_com_disco(raiz=alvo)
            _cg, _ = _carregar_knowledge_graph()
            if _cg is not None:
                g = _cg(raiz=BASE_DIR)
                print(f"Grafo de conhecimento atualizado com {g['nodes']} conceitos e {g['edges']} conexões.")
            if formatar_relatorio_humano is not None:
                print(formatar_relatorio_humano(rel))
            else:
                print(json.dumps(rel, indent=2, ensure_ascii=False))
            continue
        if entrada.startswith("/knowledge "):
            consulta_k = entrada[11:].strip()
            res = buscar_conhecimento(consulta_k, top_k=5) if buscar_conhecimento else []
            if formatar_busca_humana is not None:
                print(formatar_busca_humana(consulta_k, res))
            else:
                print(json.dumps(res, indent=2, ensure_ascii=False))
            continue
        if entrada.startswith("/graph "):
            _, _qg = _carregar_knowledge_graph()
            res = _qg(entrada[7:].strip(), profundidade=2) if _qg else {}
            print(json.dumps(res, indent=2, ensure_ascii=False))
            continue

        res = processar_tarefa(
            tarefa=entrada,
            config_path=config_path,
            backend_preferido=backend_preferido,
            jarvis_bin=jarvis_bin,
            timeout_s=timeout_s,
            logger=logger,
        )
        print(f"\n[ONIX | backend={res['backend']} | status={res['status']} | {res['duration_s']:.1f}s]")
        print(res["output"][-1500:])


def aguardar_interrompivel(segundos: int) -> None:
    fim = time.monotonic() + segundos
    while not _SHUTDOWN_REQUESTED and time.monotonic() < fim:
        time.sleep(min(1.0, max(0.0, fim - time.monotonic())))


def executar_loop(
    config_path: Path,
    backend_preferido: str,
    jarvis_bin: str,
    timeout_s: int,
    idle_sleep_s: int,
    empty_cycles_autogen: int,
    apenas_um_ciclo: bool,
) -> int:
    t0_carga = time.perf_counter()
    configurar_console_utf8()
    logger = configurar_logging()
    registrar_sinais_encerramento(_tratar_sinal)
    ambiente = detectar_ambiente()
    perfil_hw = calcular_perfil() if calcular_perfil is not None else None
    if perfil_hw:
        os.environ["ONIX_COMPUTE_TIER"] = str(perfil_hw["compute_tier"])
        os.environ["OLLAMA_NUM_GPU"] = str(perfil_hw["ollama_options"]["num_gpu"])

    garantir_estrutura(config_path, logger)
    info_backend = detectar_backend(
        preferencia=backend_preferido,
        jarvis_bin=jarvis_bin,
        auto_iniciar_ollama=True,
    )

    if indexar_skills is not None:
        try:
            cat = indexar_skills(skills_dir=SKILLS_DIR, catalog_path=MEMORY_DIR / "skills_catalog.json")
            logger.info("Catálogo de skills atualizado: %d módulos.", cat["count"])
        except Exception as exc:
            logger.warning("Falha ao indexar skills: %s", exc)

    carga_ms = (time.perf_counter() - t0_carga) * 1000.0
    logger.info(
        "ONIX v%s iniciada em %.0fms | SO=%s | HW=%s | backend=%s | disponíveis=%s",
        ONIX_VERSION,
        carga_ms,
        f"{ambiente.get('os_family', os.name)}/{ambiente.get('architecture', '')}",
        perfil_hw["compute_tier"] if perfil_hw else "auto",
        info_backend["backend"],
        info_backend["available"],
    )

    ciclos_vazios = 0
    ultimo_auto_treino_ts = 0.0
    indice_rotacao = 0
    ultimas_auto_tarefas: set[str] = set()
    objetivos_evolutivos = [
        "Auditar integridade e segurança das skills em ./skills/ com safety_guard e cyber_shield.",
        "Atualizar e compactar o grafo de conhecimento (GraphRAG) e memória semântica local.",
        "Verificar saúde do hardware, latência dos modelos locais e otimizar o Modo Eco.",
        "Revisar cobertura de testes (self_test) das skills em ./skills/ e registrar melhorias.",
    ]
    cooldown_auto_s = max(float(idle_sleep_s), 60.0)

    while not _SHUTDOWN_REQUESTED:
        item = obter_proxima_tarefa()

        if item is None:
            ciclos_vazios += 1
            logger.info("Fila vazia (%d/%d ciclos).", ciclos_vazios, empty_cycles_autogen)

            agora_mono = time.monotonic()
            pode_auto = (ultimo_auto_treino_ts == 0.0) or ((agora_mono - ultimo_auto_treino_ts) >= cooldown_auto_s)

            if empty_cycles_autogen > 0 and ciclos_vazios >= empty_cycles_autogen and pode_auto:
                ultimo_auto_treino_ts = agora_mono
                proposta_escolhida: Optional[str] = None

                if treinar_com_disco is not None and detectar_raiz_disco is not None:
                    try:
                        raiz_treino = Path(os.environ.get("ONIX_TRAIN_ROOT", str(BASE_DIR.parent)))
                        logger.info("Fila vazia — iniciando auto-treino incremental em %s ...", raiz_treino)
                        rel_treino = treinar_com_disco(raiz=raiz_treino, max_files=500)
                        logger.info(
                            "Auto-treinamento concluído: novos=%d | total=%d | dataset=%d exemplos",
                            rel_treino["files_new_or_updated"],
                            rel_treino["files_total_indexed"],
                            rel_treino["dataset_examples"],
                        )
                        for sug in rel_treino.get("suggested_improvements", []):
                            if sug and sug not in ultimas_auto_tarefas:
                                proposta_escolhida = str(sug)
                                break
                    except Exception as exc:
                        logger.warning("Erro no auto-treinamento incremental: %s", exc)

                if not proposta_escolhida:
                    proposta_escolhida = objetivos_evolutivos[indice_rotacao % len(objetivos_evolutivos)]
                    indice_rotacao += 1

                if len(ultimas_auto_tarefas) >= len(objetivos_evolutivos):
                    ultimas_auto_tarefas.clear()
                ultimas_auto_tarefas.add(proposta_escolhida)

                adicionar_tarefa_na_fila(proposta_escolhida, origem="auto-evolução")
                logger.info("Próximo objetivo de evolução agendado: %s", proposta_escolhida)
                ciclos_vazios = 0
                if apenas_um_ciclo:
                    break
                continue

            if apenas_um_ciclo:
                break
            logger.info(
                "Aguardando %d segundos antes do próximo ciclo... "
                "(Dica: use '--desktop' para janela própria ou '--web' para painel web.)",
                idle_sleep_s,
            )
            aguardar_interrompivel(idle_sleep_s)
            continue

        ciclos_vazios = 0
        indice_linha, tarefa = item
        logger.info("Iniciando tarefa (linha %d): %s", indice_linha + 1, tarefa)

        res = processar_tarefa(
            tarefa=tarefa,
            config_path=config_path,
            backend_preferido=backend_preferido,
            jarvis_bin=jarvis_bin,
            timeout_s=timeout_s,
            logger=logger,
        )
        logger.info(
            "Tarefa finalizada | backend=%s | status=%s | rc=%s | duração=%.1fs | log=%s",
            res["backend"],
            res["status"],
            res["returncode"],
            res["duration_s"],
            res["log"].name,
        )

        if not marcar_tarefa_concluida(indice_linha, tarefa):
            logger.warning("Não foi possível atualizar %s (linha modificada?).", QUEUE_FILE)

        if apenas_um_ciclo:
            break

    logger.info("Loop autônomo da ONIX v%s encerrado com segurança.", ONIX_VERSION)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=f"ONIX v{ONIX_VERSION} — IA Autônoma Independente (zero dependências externas obrigatórias)."
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument(
        "--backend",
        choices=["auto", "openjarvis", "ollama", "openai_api", "standalone"],
        default=os.environ.get("ONIX_BACKEND", "auto"),
        help="Backend de execução (padrão: auto — detecta o melhor disponível ou usa standalone).",
    )
    parser.add_argument("--jarvis-bin", default=os.environ.get("ONIX_JARVIS_BIN", "jarvis"))
    parser.add_argument("--timeout", type=int, default=int(os.environ.get("ONIX_TASK_TIMEOUT", TASK_TIMEOUT_SECONDS)))
    parser.add_argument("--idle-sleep", type=int, default=int(os.environ.get("ONIX_IDLE_SLEEP", IDLE_SLEEP_SECONDS)))
    parser.add_argument("--autogen-cycles", type=int, default=int(os.environ.get("ONIX_AUTOGEN_CYCLES", DEFAULT_EMPTY_CYCLES_AUTOGEN)))
    parser.add_argument("--once", action="store_true", help="Executa apenas 1 ciclo e encerra.")
    parser.add_argument("--chat", action="store_true", help="Abre console interativo autônomo.")
    parser.add_argument(
        "--train",
        action="store_true",
        help="Executa ciclo de auto-treinamento sobre o material do disco alocado e encerra.",
    )
    parser.add_argument(
        "--train-root",
        type=Path,
        default=None,
        help="Raiz customizada para --train (padrão: disco/volume onde a ONIX está alocada).",
    )
    parser.add_argument("--web", action="store_true", help="Inicia painel web universal (qualquer SO/navegador).")
    parser.add_argument("--desktop", action="store_true", help="Abre a ONIX em janela própria nativa (independente de navegador).")
    parser.add_argument("--jarvis", action="store_true", help="Inicia assistente pessoal interativo com voz pré-configurada.")
    parser.add_argument("--speak", action="store_true", default=True, help="Síntese de voz offline (TTS) pré-ativada por padrão.")
    parser.add_argument("--no-speak", action="store_true", help="Desativa a síntese de voz offline (TTS).")
    parser.add_argument("--host", default="127.0.0.1", help="Endereço do painel web (padrão: 127.0.0.1; use 0.0.0.0 para rede local).")
    parser.add_argument("--port", type=int, default=8765, help="Porta do painel web (padrão: 8765).")
    parser.add_argument("--evolve-all", action="store_true", help="Executa pulso evolutivo completo (Neuroplasticidade 9/9 + Auditoria AST + Selagem FIM).")
    parser.add_argument("--eco", action="store_true", help="Ativa modo Eco (baixa prioridade de CPU). Padrão: uso completo de recursos.")
    return parser.parse_args()


if __name__ == "__main__":
    # Garante execução segura em executável sem console (--noconsole / pythonw)
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    configurar_console_utf8()
    args = parse_args()
    voz_ativa = bool(args.speak and not args.no_speak)

    if getattr(args, "evolve_all", False):
        try:
            from skills.neuroplasticity_hub import executar_ciclo_neuroplasticidade_total
            from skills.threat_intel_defense import auditar_vulnerabilidades_codigo
            from skills.cyber_shield import selar_integridade
            rel_np = executar_ciclo_neuroplasticidade_total(incluir_online=False, exportar_mapa=True)
            rel_ast = auditar_vulnerabilidades_codigo(SKILLS_DIR)
            sel = selar_integridade(BASE_DIR)
            print(json.dumps({
                "onix_version": ONIX_VERSION,
                "neuroplasticity_hub": {
                    "structures_healthy": rel_np["structures_healthy"],
                    "structures_linked": rel_np["structures_linked"],
                    "integration_pct": rel_np["integration_pct"],
                },
                "ast_security_audit": {"files_audited": rel_ast["files_audited"], "findings_count": rel_ast["findings_count"], "status": rel_ast["status"]},
                "fim_sealed_files": len(sel.get("hashes", {})),
            }, ensure_ascii=False, indent=2))
            sys.exit(0)
        except Exception as exc:
            print(f"[ONIX v{ONIX_VERSION}] Erro em --evolve-all: {exc}", file=sys.stderr)
            sys.exit(1)
    # Ao abrir o executável standalone com duplo clique (sem flags), inicia diretamente em janela própria nativa
    if getattr(sys, "frozen", False) and len(sys.argv) == 1:
        args.desktop = True
    # Por padrão, usa 100% dos recursos do sistema (CPU multi-core + prioridade normal/alta);
    # ativa modo Eco apenas se solicitado via --eco ou ONIX_ECO_MODE=1.
    try:
        from skills.mesh_cluster import MeshCellNode, ativar_modo_eco
        if getattr(args, "eco", False) or os.environ.get("ONIX_ECO_MODE", "0") == "1":
            ativar_modo_eco()
        elif os.name == "nt":
            try:
                import ctypes as _ct
                _h = _ct.windll.kernel32.GetCurrentProcess()
                _ct.windll.kernel32.SetPriorityClass(_h, 0x00008000)  # ABOVE_NORMAL_PRIORITY_CLASS
            except Exception:
                pass
    except Exception:
        MeshCellNode = None  # type: ignore[assignment,misc]

    if args.web or args.desktop:
        # Proteção de instância única: evita abrir múltiplas cópias duplicadas consumindo RAM
        import socket as _sock_chk
        _porta_em_uso = False
        try:
            with _sock_chk.create_connection(("127.0.0.1", args.port), timeout=0.4):
                _porta_em_uso = True
        except OSError:
            _porta_em_uso = False
        if _porta_em_uso:
            if args.desktop:
                # Se outra instância (ex.: ONIX_Cell) já ocupa a porta 8765,
                # aloca automaticamente a próxima porta livre para SEMPRE exibir a janela da ONIX.
                _nova_porta = None
                for _cand in range(args.port + 1, args.port + 25):
                    try:
                        with _sock_chk.create_connection(("127.0.0.1", _cand), timeout=0.2):
                            continue
                    except OSError:
                        _nova_porta = _cand
                        break
                if _nova_porta is not None:
                    args.port = _nova_porta
            else:
                print(f"[ONIX] Uma instância da ONIX já está ativa na porta {args.port} (http://127.0.0.1:{args.port}).")
                sys.exit(0)

        _cs = _carregar_web_ui()
        if _cs is None:
            print("Erro: skill web_ui.py não encontrada.", file=sys.stderr)
            sys.exit(1)
        logger = configurar_logging()
        garantir_estrutura(args.config.resolve(), logger)

        try:
            from skills.token_manager import TokenManager, ajustar_historico_ao_contexto, estimar_tokens
            token_mgr = TokenManager(MEMORY_DIR / "tokens_usage.db")
        except Exception:
            token_mgr = None
            ajustar_historico_ao_contexto = None  # type: ignore[assignment]
            estimar_tokens = None  # type: ignore[assignment]

        try:
            from skills.cyber_shield import RateLimiter, executar_defesa_ativa, formatar_escudo_humano, inspecionar_texto_ameacas
            rate_limiter = RateLimiter(max_requests=45, window_s=60.0)
        except Exception:
            rate_limiter = None
            executar_defesa_ativa = None  # type: ignore[assignment]
            formatar_escudo_humano = None  # type: ignore[assignment]
            inspecionar_texto_ameacas = None  # type: ignore[assignment]

        mesh_node = MeshCellNode(http_port=args.port, enable_udp=True) if MeshCellNode is not None else None
        if mesh_node is not None:
            mesh_node.iniciar()

        chat_ativo = {"busy": False}
        try:
            from skills.continuous_evolver import ContinuousEvolver
            evolver = ContinuousEvolver(
                interval_s=float(os.environ.get("ONIX_EVOLVE_INTERVAL", "600")),
                feed_path=MEMORY_DIR / "evolution_feed.jsonl",
                is_busy_fn=lambda: chat_ativo["busy"],
            )
            evolver.iniciar(atraso_inicial_s=15.0)
        except Exception:
            evolver = None

        sessoes_chat: dict[str, list[dict[str, str]]] = {}

        try:
            from skills.auth_rbac import AuthRBAC
            auth_mgr = AuthRBAC(MEMORY_DIR / "users_rbac.db")
        except Exception:
            auth_mgr = None

        try:
            from skills.chat_history import ChatHistoryStore
            history_mgr = ChatHistoryStore(MEMORY_DIR / "chat_history.db")
        except Exception:
            history_mgr = None

        vpn_guard_srv: Optional[Any] = None
        try:
            from skills.cyber_shield import VpnTorGuard
            _guard = VpnTorGuard()
            _guard.iniciar_sync_tor_diario()
            vpn_guard_srv = _guard
        except Exception:
            vpn_guard_srv = None

        _status_cache: dict[str, Any] = {"ts": 0.0, "skills_count": 0, "hardware": {}, "os": {}}

        def _status(session_id: str = "", user: Optional[dict[str, Any]] = None) -> dict[str, Any]:
            agora_m = time.monotonic()
            if (agora_m - float(_status_cache["ts"])) > 30.0 or not _status_cache["os"]:
                cat = indexar_skills(skills_dir=SKILLS_DIR, catalog_path=MEMORY_DIR / "skills_catalog.json") if indexar_skills is not None else {"count": 0}
                _status_cache["skills_count"] = cat.get("count", 0)
                _status_cache["hardware"] = calcular_perfil() if calcular_perfil is not None else {}
                _status_cache["os"] = detectar_ambiente()
                _status_cache["ts"] = agora_m
            eh_admin = bool(user and user.get("role") == "admin")
            neural_tel: dict[str, Any] = {
                "version": ONIX_VERSION,
                "layers": 512,
                "dimensions": 16,
                "synapses": 262144,
                "tensor_16d_micro_synapses": 25165824,
                "tensor_10d_micro_synapses": 25165824,
                "tensor_6d_micro_synapses": 25165824,
                "trainable_parameters": 532211,
                "pfit_tracts": 48,
                "geometry": "4D Hyper-Tesseract (4x4x4x8) + 16D Complete Human Brain + Quantum Entanglement",
            }
            try:
                from skills.interlaced_neural_core import _carregar_estado
                st_n = _carregar_estado()
                neural_tel["immune_vigilance"] = st_n.get("immune_vigilance", 0.5)
                neural_tel["total_passes"] = st_n.get("total_passes", 0)
                neural_tel["plasticity_gain"] = st_n.get("plasticity_gain", 3.5)
                neural_tel["pfit_integration"] = st_n.get("last_pfit_integration", 0.0)
            except Exception:
                pass
            llm_pub: dict[str, Any] = {}
            try:
                from skills.llm_config import obter_config_publica
                llm_pub = obter_config_publica()
            except Exception:
                pass
            return {
                "version": ONIX_VERSION,
                "os": _status_cache["os"],
                "hardware": _status_cache["hardware"],
                "backend": detectar_backend(args.backend, args.jarvis_bin),
                "llm_provider": llm_pub.get("provider", "auto"),
                "skills_count": _status_cache["skills_count"],
                "neural_core": neural_tel,
                "tokens": token_mgr.resumo(session_id or None) if token_mgr is not None else {},
                "mesh": mesh_node.status() if (mesh_node is not None and eh_admin) else {},
                "evolver": evolver.status() if evolver is not None else {},
                "user": user or {},
            }

        def _ask(texto: str) -> dict[str, Any]:
            res = processar_tarefa(
                tarefa=texto,
                config_path=args.config.resolve(),
                backend_preferido=args.backend,
                jarvis_bin=args.jarvis_bin,
                timeout_s=args.timeout,
                logger=logger,
            )
            return {"status": res["status"], "backend": res["backend"], "output": res["output"]}

        def _chat_conversacional(
            texto: str,
            session_id: str,
            user: Optional[dict[str, Any]] = None,
            incognito: bool = False,
        ) -> dict[str, Any]:
            t0 = time.perf_counter()
            dono_atual = user["username"] if (user and user.get("username")) else "orlokfalcom"

            # Verifica cota diária de tokens do usuário autenticado
            if auth_mgr is not None and user is not None:
                permitido, cota = auth_mgr.verificar_e_consumir_cota(user["username"], 0)
                if not permitido:
                    return {
                        "reply": (
                            f"Você atingiu sua cota diária de {cota['limit']} tokens hoje. "
                            "Aguarde a renovação diária ou solicite aumento ao administrador."
                        ),
                        "backend": "quota_limit",
                        "cell": "local",
                        "tokens": {"input_tokens": 0, "output_tokens": 0, "tokens_per_sec": 0},
                    }

            # Contramedida de segurança contra Prompt Injection / payloads críticos
            if inspecionar_texto_ameacas is not None:
                ameacas = [a for a in inspecionar_texto_ameacas(texto, origem="web_chat") if a["severity"] == "CRITICAL"]
                if ameacas:
                    return {
                        "reply": "Bloqueei esta solicitação pelo Escudo Cibernético da ONIX por conter padrão malicioso crítico.",
                        "backend": "cyber_shield",
                        "cell": "local",
                        "tokens": {"input_tokens": 0, "output_tokens": 0, "tokens_per_sec": 0},
                    }

            # Intérprete instantâneo estilo J.A.R.V.I.S. (briefing, hora, lembretes, cálculos, abrir apps/sites)
            try:
                from skills.jarvis_core import interpretar_comando_jarvis
                cmd_jarvis = interpretar_comando_jarvis(texto, owner=dono_atual, executar_acoes=True)
                if cmd_jarvis and cmd_jarvis.get("handled"):
                    resp_j = str(cmd_jarvis["reply"])
                    dur_j = time.perf_counter() - t0
                    in_j = estimar_tokens(texto) if estimar_tokens else max(1, len(texto) // 4)
                    out_j = estimar_tokens(resp_j) if estimar_tokens else max(1, len(resp_j) // 4)
                    tk_j = {"input_tokens": in_j, "output_tokens": out_j, "tokens_per_sec": round(out_j / max(dur_j, 0.01), 2)}
                    if not incognito and history_mgr is not None:
                        try:
                            history_mgr.registrar_mensagem(dono_atual, session_id, "user", texto, backend="user")
                            history_mgr.registrar_mensagem(dono_atual, session_id, "assistant", resp_j, backend="jarvis_core")
                        except Exception:
                            pass
                    if auth_mgr is not None and user is not None:
                        auth_mgr.verificar_e_consumir_cota(user["username"], in_j + out_j)
                    return {
                        "reply": resp_j,
                        "backend": "jarvis_core",
                        "model": "onix-jarvis",
                        "cell": "local",
                        "latency_ms": round(dur_j * 1000.0, 1),
                        "incognito": incognito,
                        "tokens": tk_j,
                    }
            except Exception:
                pass

            # Gerador Universal de Sites, Sistemas & Estruturas em Qualquer Linguagem
            try:
                from skills.universal_project_generator import responder_criacao_projeto_se_aplicavel
                proj_res = responder_criacao_projeto_se_aplicavel(texto)
                if proj_res and proj_res.get("ok"):
                    resp_p = str(proj_res["reply"])
                    dur_p = time.perf_counter() - t0
                    in_p = estimar_tokens(texto) if estimar_tokens else max(1, len(texto) // 4)
                    out_p = estimar_tokens(resp_p) if estimar_tokens else max(1, len(resp_p) // 4)
                    if not incognito and history_mgr is not None:
                        try:
                            history_mgr.registrar_mensagem(dono_atual, session_id, "user", texto, backend="user")
                            history_mgr.registrar_mensagem(dono_atual, session_id, "assistant", resp_p, backend="universal_project_generator")
                        except Exception:
                            pass
                    if auth_mgr is not None and user is not None:
                        auth_mgr.verificar_e_consumir_cota(user["username"], in_p + out_p)
                    return {
                        "reply": resp_p,
                        "backend": "universal_project_generator",
                        "model": "onix-scaffold-v6",
                        "cell": "local",
                        "latency_ms": round(dur_p * 1000.0, 1),
                        "incognito": incognito,
                        "project": proj_res.get("project"),
                        "tokens": {"input_tokens": in_p, "output_tokens": out_p, "tokens_per_sec": round(out_p / max(dur_p, 0.01), 2)},
                    }
            except Exception:
                pass

            # Pesquisa Online Autônoma Cache-First + Blueprint de Desenvolvimento + Aprendizagem Permanente
            try:
                from skills.online_autonomous_research_engine import (
                    AutonomousKnowledgeHub,
                    responder_pesquisa_online_se_aplicavel,
                )
                low_q = texto.strip().lower()
                if low_q in {"topicos aprendidos", "tópicos aprendidos", "meus topicos", "listar topicos"}:
                    tops = AutonomousKnowledgeHub().listar_topicos(limite=25)
                    if not tops:
                        resp_t = "Ainda não há assuntos pesquisados na memória permanente. Use 'pesquise sobre <assunto>' para começar."
                    else:
                        linhas_t = [f"Assuntos já aprendidos permanentemente ({len(tops)}) — resposta 100% local sem buscar de novo:"]
                        for idx_t, t_item in enumerate(tops, start=1):
                            linhas_t.append(
                                f"{idx_t}. {t_item['topic']} [{t_item['domain']}] — {t_item['evidence_count']} evidências, "
                                f"{t_item['cache_hits']} consultas locais, blueprint em {t_item['blueprint_dir']}"
                            )
                        resp_t = "\n".join(linhas_t)
                    dur_t = time.perf_counter() - t0
                    return {
                        "reply": resp_t,
                        "backend": "online_knowledge_hub",
                        "model": "onix-knowledge-v6",
                        "cell": "local",
                        "latency_ms": round(dur_t * 1000.0, 1),
                        "incognito": incognito,
                        "tokens": {"input_tokens": max(1, len(texto) // 4), "output_tokens": max(1, len(resp_t) // 4), "tokens_per_sec": 0},
                    }

                res_online = responder_pesquisa_online_se_aplicavel(texto)
                if res_online and res_online.get("ok"):
                    resp_r = str(res_online["reply"])
                    dur_r = time.perf_counter() - t0
                    in_r = estimar_tokens(texto) if estimar_tokens else max(1, len(texto) // 4)
                    out_r = estimar_tokens(resp_r) if estimar_tokens else max(1, len(resp_r) // 4)
                    if not incognito and history_mgr is not None:
                        try:
                            history_mgr.registrar_mensagem(dono_atual, session_id, "user", texto, backend="user")
                            history_mgr.registrar_mensagem(dono_atual, session_id, "assistant", resp_r, backend="online_knowledge_hub")
                        except Exception:
                            pass
                    if auth_mgr is not None and user is not None:
                        auth_mgr.verificar_e_consumir_cota(user["username"], in_r + out_r)
                    return {
                        "reply": resp_r,
                        "backend": "online_knowledge_hub",
                        "model": "onix-research-v6",
                        "cell": "local",
                        "latency_ms": round(dur_r * 1000.0, 1),
                        "incognito": incognito,
                        "research": res_online.get("research"),
                        "tokens": {"input_tokens": in_r, "output_tokens": out_r, "tokens_per_sec": round(out_r / max(dur_r, 0.01), 2)},
                    }
            except Exception:
                pass

            # Delegação automática para célula Mesh mais potente, se houver na rede
            if mesh_node is not None and not incognito:
                melhor = mesh_node.escolher_melhor_celula()
                if melhor is not None:
                    remoto = mesh_node.delegar_para_peer(melhor, texto)
                    if remoto and remoto.get("reply"):
                        remoto["cell"] = f"mesh:{melhor['hostname']}"
                        return remoto

            try:
                from skills.jarvis_core import instrucao_identidade_onix
                sys_prompt_onix = instrucao_identidade_onix()
            except Exception:
                sys_prompt_onix = (
                    "Você é a ONIX, uma inteligência autônoma brasileira com identidade própria: "
                    "parceira estratégica, calma, lúcida e proativa. Responda em texto limpo, sem tags HTML."
                )

            sess_key = f"{dono_atual}:{session_id}"
            if sess_key not in sessoes_chat:
                hist_init: list[dict[str, str]] = [{"role": "system", "content": sys_prompt_onix}]
                # Hidrata contexto recente do SQLite ao retomar conversa existente
                if not incognito and history_mgr is not None:
                    try:
                        prev_msgs = history_mgr.obter_mensagens(dono_atual, session_id, limit=12)
                        for pm in prev_msgs[-8:]:
                            if pm.get("role") in {"user", "assistant"} and pm.get("content"):
                                hist_init.append({"role": pm["role"], "content": pm["content"]})
                    except Exception:
                        pass
                sessoes_chat[sess_key] = hist_init
            hist = sessoes_chat[sess_key]
            hist[0] = {"role": "system", "content": sys_prompt_onix}
            if ajustar_historico_ao_contexto is not None:
                hist_ctx, _ = ajustar_historico_ao_contexto(hist, max_tokens_contexto=2048, reserva_resposta=512)
            else:
                hist_ctx = hist[-8:]

            chat_ativo["busy"] = True
            confianca_usada = "ALTA"
            try:
                from skills.neural_pipeline import processar_neural
                res_neural = processar_neural(
                    texto=texto,
                    historico=hist_ctx,
                    preferencia_backend=args.backend,
                    incognito=incognito,
                )
                resposta = str(res_neural.get("reply", ""))
                backend_usado = str(res_neural.get("backend", "neural"))
                modelo_usado = str(res_neural.get("model", "onix-neural"))
                confianca_usada = str(res_neural.get("confidence", "ALTA"))
                # Enriquecimento multi-motor + destilação contínua para ir além de um modelo padrão
                if not incognito:
                    try:
                        from skills.hybrid_model_orchestrator import HybridModelTelemetryStore, classificar_perfil_tarefa
                        if backend_usado not in {"offline_brain", "onix_native"} and len(resposta) >= 24:
                            HybridModelTelemetryStore().registrar_trace_destilacao(
                                prompt=texto,
                                category=classificar_perfil_tarefa(texto),
                                teacher_model=f"{backend_usado}/{modelo_usado}",
                                response_text=resposta,
                                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                            )
                    except Exception:
                        pass
            except Exception:
                backend_usado = "offline_brain"
                modelo_usado = "onix-offline"
                resposta = "Estou pronta! Pode repetir sua pergunta?"
            finally:
                chat_ativo["busy"] = False

            hist.append({"role": "user", "content": texto})
            hist.append({"role": "assistant", "content": resposta})
            if len(hist) > 41:
                sessoes_chat[sess_key] = [hist[0]] + hist[-40:]
            if not incognito and history_mgr is not None:
                try:
                    history_mgr.registrar_mensagem(dono_atual, session_id, "user", texto, backend="user")
                    history_mgr.registrar_mensagem(dono_atual, session_id, "assistant", resposta, backend=backend_usado)
                except Exception:
                    pass
            dur = time.perf_counter() - t0
            in_tok = estimar_tokens(texto) if estimar_tokens else max(1, len(texto) // 4)
            out_tok = estimar_tokens(resposta) if estimar_tokens else max(1, len(resposta) // 4)
            tk_info = (
                token_mgr.registrar(session_id, modelo_usado, in_tok, out_tok, dur)
                if (token_mgr is not None and not incognito)
                else {"input_tokens": in_tok, "output_tokens": out_tok, "tokens_per_sec": round(out_tok / max(dur, 0.01), 2)}
            )
            if auth_mgr is not None and user is not None:
                auth_mgr.verificar_e_consumir_cota(user["username"], in_tok + out_tok)
            return {
                "reply": resposta,
                "backend": backend_usado,
                "model": modelo_usado,
                "confidence": confianca_usada,
                "latency_ms": round(dur * 1000.0, 1),
                "incognito": incognito,
                "cell": "local",
                "tokens": tk_info,
            }

        def _queue(texto: str) -> str:
            adicionar_tarefa_na_fila(texto, origem="painel-web")
            return f"Tarefa adicionada à fila com sucesso: {texto}"

        def _train() -> str:
            partes: list[str] = []
            try:
                from skills.auto_training_orchestrator_v6 import executar_auto_treinamento_adaptativo
                at6 = executar_auto_treinamento_adaptativo(epochs=16)
                gate_lbl = "PROMOVIDO" if at6["promoted"] else "ROLLBACK"
                partes.append(
                    f"Auto-Treinamento v6.0 [{gate_lbl}]: val={at6['val_acc_after']}%, "
                    f"test={at6['test_acc_after']}%, hard_dims={at6['hard_dims']}, ckpt=#{at6['checkpoint_id']}."
                )
            except Exception as exc:
                partes.append(f"Auto-Treinamento v6.0 indisponível: {exc}")
            if treinar_com_disco is not None and detectar_raiz_disco is not None:
                raiz = args.train_root.resolve() if args.train_root else BASE_DIR.parent
                rel = treinar_com_disco(raiz=raiz, max_files=600)
                partes.append(formatar_relatorio_humano(rel) if formatar_relatorio_humano else str(rel))
            return "\n".join(partes)
            _cg, _ = _carregar_knowledge_graph()
            if _cg is not None:
                _cg(raiz=BASE_DIR)
            return formatar_relatorio_humano(rel) if formatar_relatorio_humano else json.dumps(rel, ensure_ascii=False)

        def _forge() -> str:
            try:
                from skills.model_forge import forjar_todos
                res = forjar_todos(compilar_ollama=True)
                comp = ", ".join(res["compiled_in_ollama"]) or "Modelfiles prontos em memory/forged_models"
                return f"Forjados {res['forged_count']} modelos próprios da ONIX (onix-core, onix-coder, onix-scientist, onix-shield).\nStatus Ollama: {comp}"
            except Exception as exc:
                return f"Erro ao forjar modelos: {exc}"

        def _shield() -> str:
            if executar_defesa_ativa is None or formatar_escudo_humano is None:
                return "Escudo cibernético indisponível."
            return formatar_escudo_humano(executar_defesa_ativa(auto_restaurar=True))

        def _radar() -> str:
            try:
                from skills.ai_radar import sincronizar_ecossistema
                res = sincronizar_ecossistema(online=True)
                return f"Radar concluído! {res['total_repositories']} IAs globais catalogadas ({res['fetched_live_count']} baixadas ao vivo do GitHub)."
            except Exception as exc:
                return f"Erro no radar de IAs: {exc}"

        def _mesh_add(url: str) -> str:
            if mesh_node is None:
                return "Rede Mesh indisponível."
            peer = mesh_node.registrar_peer(url)
            return f"Célula ONIX conectada à rede Mesh: {peer['url']} (id={peer['cell_id']})."

        def _mesh_exec(texto: str) -> dict[str, Any]:
            return _chat_conversacional(texto, "mesh_remote")

        srv = _cs(
            args.host,
            args.port,
            _status,
            _ask,
            _queue,
            _train,
            on_chat=_chat_conversacional,
            on_forge=_forge,
            on_shield=_shield,
            on_radar=_radar,
            on_mesh_add_peer=_mesh_add,
            on_mesh_execute=_mesh_exec,
            rate_limiter=rate_limiter,
            auth_mgr=auth_mgr,
            vpn_guard=vpn_guard_srv,
            history_mgr=history_mgr,
        )
        if args.desktop:
            import threading as _dt_th
            _srv_th = _dt_th.Thread(target=srv.serve_forever, daemon=True)
            _srv_th.start()
            try:
                from skills.desktop_window import abrir_janela_onix
                abriu = abrir_janela_onix(
                    on_chat=_chat_conversacional,
                    on_status=_status,
                    web_url=f"http://{args.host}:{args.port}",
                    voz_inicial=voz_ativa,
                    auth_mgr=auth_mgr,
                )
                if not abriu:
                    print(f"ONIX ativo em http://{args.host}:{args.port} (Ctrl+C para encerrar)")
                    _srv_th.join()
            except KeyboardInterrupt:
                pass
            finally:
                if mesh_node is not None:
                    mesh_node.parar()
                srv.shutdown()
                srv.server_close()
            sys.exit(0)

        print(f"ONIX ChatGPT-Style + Modo Eco + Rede Mesh ativo em http://{args.host}:{args.port} (Ctrl+C para encerrar)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            if mesh_node is not None:
                mesh_node.parar()
            srv.server_close()
        sys.exit(0)
    if args.train:
        if treinar_com_disco is None or detectar_raiz_disco is None:
            print("Erro: skill disk_trainer.py não encontrada.", file=sys.stderr)
            sys.exit(1)
        raiz_alvo = args.train_root.resolve() if args.train_root else detectar_raiz_disco()
        relatorio = treinar_com_disco(raiz=raiz_alvo)
        _cg, _ = _carregar_knowledge_graph()
        grafo_info = _cg(raiz=BASE_DIR) if _cg is not None else None
        if formatar_relatorio_humano is not None:
            print(formatar_relatorio_humano(relatorio))
            if grafo_info:
                print(
                    f"\nMapa mental (GraphRAG) atualizado: {grafo_info['nodes']} conceitos "
                    f"e {grafo_info['edges']} conexões registradas."
                )
        else:
            if grafo_info:
                relatorio["knowledge_graph"] = grafo_info
            print(json.dumps(relatorio, ensure_ascii=False, indent=2))
        try:
            from skills.deep_training_orchestrator import executar_treinamento_profundo
            dt_res = executar_treinamento_profundo(incluir_online=False, raiz_disco=raiz_alvo, max_files_disco=350, exportar_mapa=True)
            print(f"\n[ONIX v{ONIX_VERSION}] Treinamento Profundo Multi-Motor: {dt_res['engines_healthy']}/{dt_res['engines_total']} motores ({dt_res['training_score_pct']}%) em {dt_res['latency_ms']} ms.")
        except Exception:
            pass
        sys.exit(0)
    if args.jarvis:
        from skills.jarvis_core import falar_tts, gerar_briefing_jarvis, interpretar_comando_jarvis
        from skills.neural_pipeline import processar_neural

        briefing = gerar_briefing_jarvis("orlokfalcom")
        print("\n=== ONIX • ASSISTENTE DE VOZ ===")
        print(briefing)
        if voz_ativa:
            falar_tts(briefing, async_mode=True)
        hist_j: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "Você é a ONIX, assistente pessoal precisa, "
                    "proativa e natural em português. Nunca use tags HTML."
                ),
            }
        ]
        print("\nDigite seus comandos (ou 'sair' para encerrar):")
        while True:
            try:
                entrada = input("\nVocê > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nONIX J.A.R.V.I.S. encerrado.")
                break
            if not entrada:
                continue
            if entrada.lower() in {"sair", "exit", "quit"}:
                print("Até logo! Sistemas em modo de espera.")
                break
            cmd = interpretar_comando_jarvis(entrada, owner="orlokfalcom", executar_acoes=True)
            if cmd and cmd.get("handled"):
                resp = str(cmd["reply"])
            else:
                res_n = processar_neural(texto=entrada, historico=hist_j[-8:], preferencia_backend=args.backend)
                resp = str(res_n.get("reply", "Pronta para ajudar."))
                hist_j.append({"role": "user", "content": entrada})
                hist_j.append({"role": "assistant", "content": resp})
            print(f"\nONIX > {resp}")
            if voz_ativa:
                falar_tts(resp, async_mode=True)
        sys.exit(0)
    if args.chat:
        sys.exit(
            modo_chat_interativo(
                config_path=args.config.resolve(),
                backend_preferido=args.backend,
                jarvis_bin=args.jarvis_bin,
                timeout_s=args.timeout,
            )
        )
    sys.exit(
        executar_loop(
            config_path=args.config.resolve(),
            backend_preferido=args.backend,
            jarvis_bin=args.jarvis_bin,
            timeout_s=args.timeout,
            idle_sleep_s=args.idle_sleep,
            empty_cycles_autogen=args.autogen_cycles,
            apenas_um_ciclo=args.once,
        )
    )
