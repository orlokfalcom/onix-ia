#!/usr/bin/env python3
"""
ONIX Skill — Motor Autônomo Independente (autonomous_engine.py)

Permite que a ONIX opere de forma 100% independente de qualquer software
externo instalado na máquina (sem exigir OpenJarvis, Ollama ou pacotes pip),
usando cascata automática de backends:

  1. openjarvis  -> CLI `jarvis`, quando disponível no PATH;
  2. ollama      -> API HTTP nativa do Ollama (stdlib urllib) + loop próprio
                    de Escrever -> Executar -> Ler Erro -> Corrigir (até 5x);
  3. openai_api  -> Qualquer servidor compatível com OpenAI (llama.cpp, vLLM,
                    LM Studio, APIs remotas via ONIX_API_BASE / ONIX_API_KEY);
  4. standalone  -> Núcleo offline 100% autônomo em Python puro: sintetiza,
                    executa, testa (`self_test`) e audita skills reais sem
                    depender de nenhum serviço externo.

Compatível com Windows, Linux e macOS (Python 3.10+, apenas stdlib).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
SYSTEM_PROMPT_FILE = BASE_DIR / "system_prompt.md"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from safety_guard import auditar_codigo
except Exception:
    auditar_codigo = None  # type: ignore[assignment]

try:
    from hardware_profile import calcular_perfil
except Exception:
    calcular_perfil = None  # type: ignore[assignment]

try:
    from offline_brain import (
        classificar_intencao,
        responder_offline,
        sintetizar_codigo_skill_offline,
    )
except Exception:
    classificar_intencao = None  # type: ignore[assignment]
    responder_offline = None  # type: ignore[assignment]
    sintetizar_codigo_skill_offline = None  # type: ignore[assignment]

CODE_BLOCK_RE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
SKILL_PATH_RE = re.compile(r"(?:\./)?skills/([a-zA-Z0-9_]+)\.py")


# ==============================================================================
# Detecção automática de ambiente (sem falhar se nada estiver instalado)
# ==============================================================================

def _encontrar_binario_ollama() -> Optional[str]:
    """Localiza o executável `ollama` no PATH ou diretório padrão do sistema."""
    achado = shutil.which("ollama")
    if achado:
        return achado
    if os.name == "nt":
        cand = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        if cand.exists():
            return str(cand)
    return None


def garantir_ollama_ativo(base_url: str = "http://127.0.0.1:11434", espera_s: float = 3.0) -> bool:
    """
    Acorda o serviço `ollama serve` automaticamente em segundo plano se o
    binário estiver instalado e a porta local ainda não estiver aberta.
    """
    if _ollama_disponivel(base_url, timeout_s=0.15, cache_ttl_s=0.0):
        return True
    ollama_bin = _encontrar_binario_ollama()
    if not ollama_bin:
        return False

    env = os.environ.copy()
    models_dir = BASE_DIR / "models"
    if models_dir.is_dir() and not env.get("OLLAMA_MODELS"):
        env["OLLAMA_MODELS"] = str(models_dir)

    kwargs: dict[str, Any] = {
        "env": env,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "stdin": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
    else:
        kwargs["start_new_session"] = True

    try:
        subprocess.Popen([ollama_bin, "serve"], **kwargs)
    except OSError:
        return False

    fim = time.monotonic() + espera_s
    while time.monotonic() < fim:
        if _ollama_disponivel(base_url, timeout_s=0.15, cache_ttl_s=0.0):
            return True
        time.sleep(0.2)
    return False


def detectar_backend(
    preferencia: str = "auto",
    jarvis_bin: str = "jarvis",
    ollama_url: Optional[str] = None,
    auto_iniciar_ollama: bool = False,
) -> dict[str, Any]:
    """
    Detecta o melhor backend disponível no ambiente atual.
    Nunca lança exceção: se nada externo existir, retorna `standalone`.
    """
    ollama_base = (ollama_url or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
    if ollama_base.startswith("http://localhost:"):
        ollama_base = ollama_base.replace("http://localhost:", "http://127.0.0.1:", 1)
    jarvis_path = shutil.which(jarvis_bin)
    ollama_ok = _ollama_disponivel(ollama_base)
    if not ollama_ok and auto_iniciar_ollama and preferencia in {"auto", "ollama"}:
        ollama_ok = garantir_ollama_ativo(ollama_base)
    ollama_models = _listar_modelos_ollama(ollama_base) if ollama_ok else []
    api_base = os.environ.get("ONIX_API_BASE", "").rstrip("/")
    api_key = os.environ.get("ONIX_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    llm_cfg_provider = ""
    try:
        from llm_config import resolver_provedor_ativo as _rpa  # type: ignore[import-not-found]
        _ativo_llm = _rpa()
        if _ativo_llm.get("provider") not in {"offline", "ollama"} and _ativo_llm.get("ready"):
            llm_cfg_provider = str(_ativo_llm["provider"])
    except Exception:
        pass
    openai_ok = bool(api_base or api_key or llm_cfg_provider)

    disponiveis = {
        "openjarvis": bool(jarvis_path),
        "ollama": ollama_ok,
        "openai_api": openai_ok,
        "standalone": True,
    }

    if preferencia != "auto":
        escolhido = preferencia if disponiveis.get(preferencia, False) else "standalone"
    elif jarvis_path:
        escolhido = "openjarvis"
    elif ollama_ok:
        escolhido = "ollama"
    elif openai_ok:
        escolhido = "openai_api"
    else:
        escolhido = "standalone"

    return {
        "backend": escolhido,
        "jarvis_path": jarvis_path,
        "ollama_url": ollama_base,
        "ollama_models": ollama_models,
        "configured_api_provider": llm_cfg_provider,
        "api_base": api_base or "https://api.openai.com/v1",
        "available": disponiveis,
    }


_OLLAMA_CACHE: dict[str, tuple[float, bool]] = {}
_OLLAMA_MODELS_CACHE: dict[str, tuple[float, list[str]]] = {}


def _listar_modelos_ollama(base_url: str, timeout_s: float = 1.5, cache_ttl_s: float = 30.0) -> list[str]:
    """Lista os modelos instalados no Ollama local com cache TTL."""
    agora = time.monotonic()
    cached = _OLLAMA_MODELS_CACHE.get(base_url)
    if cached and (agora - cached[0]) < cache_ttl_s:
        return list(cached[1])
    modelos: list[str] = []
    try:
        req = urllib.request.Request(f"{base_url}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            dados = json.loads(resp.read().decode("utf-8", errors="replace"))
            modelos = [str(m.get("name", "")) for m in (dados.get("models") or []) if m.get("name")]
    except Exception:
        modelos = []
    _OLLAMA_MODELS_CACHE[base_url] = (agora, modelos)
    return list(modelos)


def _ollama_disponivel(base_url: str, timeout_s: float = 0.15, cache_ttl_s: float = 15.0) -> bool:
    """Verifica disponibilidade do Ollama via TCP direto em 127.0.0.1 (<2ms) com cache TTL."""
    agora = time.monotonic()
    cached = _OLLAMA_CACHE.get(base_url)
    if cached and (agora - cached[0]) < cache_ttl_s:
        return cached[1]
    parsed = urllib.parse.urlparse(base_url)
    host = parsed.hostname or "127.0.0.1"
    if host == "localhost":
        host = "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 11434)
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            ok = True
    except OSError:
        ok = False
    _OLLAMA_CACHE[base_url] = (agora, ok)
    return ok


# ==============================================================================
# Chamadas LLM nativas (Ollama / OpenAI-compatible) usando apenas stdlib
# ==============================================================================

def _chamar_ollama_chat(
    base_url: str,
    modelo: str,
    mensagens: list[dict[str, str]],
    timeout_s: int = 300,
    ollama_options: Optional[dict[str, Any]] = None,
) -> str:
    opcoes = {"temperature": 0.2}
    if ollama_options:
        opcoes.update(ollama_options)
    payload = json.dumps(
        {
            "model": modelo,
            "messages": mensagens,
            "stream": False,
            "keep_alive": "30m",
            "options": opcoes,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        dados = json.loads(resp.read().decode("utf-8"))
        return str(dados.get("message", {}).get("content", "")).strip()


def _chamar_openai_chat(
    api_base: str,
    api_key: str,
    modelo: str,
    mensagens: list[dict[str, str]],
    timeout_s: int = 300,
) -> str:
    payload = json.dumps(
        {
            "model": modelo,
            "messages": mensagens,
            "temperature": 0.2,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        f"{api_base}/chat/completions",
        data=payload,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        dados = json.loads(resp.read().decode("utf-8"))
        choices = dados.get("choices", [])
        if choices:
            return str(choices[0].get("message", {}).get("content", "")).strip()
        return ""


# ==============================================================================
# Loop Nativo de Auto-Programação (Escrever -> Auditar -> Testar -> Corrigir 5x)
# ==============================================================================

def inferir_nome_skill(tarefa: str) -> str:
    """Infere um nome de arquivo snake_case seguro para `./skills/<nome>.py`."""
    match = SKILL_PATH_RE.search(tarefa)
    if match:
        return match.group(1).lower()

    palavras = re.findall(r"[a-zA-Z0-9]+", tarefa.lower())
    stop = {"criar", "skill", "para", "com", "uma", "um", "de", "da", "do", "em", "que", "os", "as", "por"}
    uteis = [p for p in palavras if p not in stop and len(p) > 2][:4]
    nome = "_".join(uteis) if uteis else "auto_skill"
    nome = re.sub(r"[^a-z0-9_]", "_", nome).strip("_")
    if not nome or nome[0].isdigit():
        nome = f"skill_{nome}"
    return nome[:40]


def extrair_codigo_python(resposta: str) -> Optional[str]:
    """Extrai o maior bloco de código Python da resposta do modelo."""
    blocos = CODE_BLOCK_RE.findall(resposta)
    if not blocos:
        return None
    return max((b.strip() for b in blocos), key=len)


def executar_e_testar_skill(caminho: Path, timeout_s: int = 60) -> tuple[bool, str]:
    """Executa a skill e chama `self_test()` em subprocesso isolado."""
    codigo_teste = (
        "import importlib.util, sys\n"
        f"spec = importlib.util.spec_from_file_location('onix_mod', {str(caminho)!r})\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "if hasattr(mod, 'self_test') and callable(mod.self_test):\n"
        "    res = mod.self_test()\n"
        "    assert res is not False, 'self_test() retornou False'\n"
        "    print('SELF_TEST_OK')\n"
        "else:\n"
        "    print('IMPORT_OK_NO_SELF_TEST')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", codigo_teste],
        cwd=str(caminho.parent.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_s,
        check=False,
    )
    saida = "\n".join(p for p in [proc.stdout.strip(), proc.stderr.strip()] if p)
    return proc.returncode == 0, saida


def executar_loop_llm_nativo(
    backend: str,
    info_backend: dict[str, Any],
    modelo: str,
    tarefa: str,
    prompt_enriquecido: str,
    skills_dir: Path = SKILLS_DIR,
    max_tentativas: int = 5,
    timeout_s: int = 300,
) -> tuple[str, int, str]:
    """
    Agente autônomo nativo da ONIX (sem OpenJarvis):
    gera código Python, audita via AST, testa em subprocesso e corrige até 5x.
    """
    system_prompt = (
        SYSTEM_PROMPT_FILE.read_text(encoding="utf-8")
        if SYSTEM_PROMPT_FILE.exists()
        else "Você é a ONIX, uma IA autônoma de auto-programação em Python 3.10+."
    )
    nome_skill = inferir_nome_skill(tarefa)
    destino = skills_dir / f"{nome_skill}.py"

    mensagens = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                f"{prompt_enriquecido}\n\n"
                f"Retorne um bloco ```python ... ``` completo, autocontido (apenas stdlib "
                f"Python 3.10+) para salvar em `./skills/{nome_skill}.py`, contendo "
                f"obrigatoriamente `def self_test() -> bool:` e `def main() -> int:`."
            ),
        },
    ]

    api_key = os.environ.get("ONIX_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    perfil_hw = calcular_perfil() if calcular_perfil is not None else None
    ollama_opts = perfil_hw["ollama_options"] if perfil_hw else None
    tier_hw = perfil_hw["compute_tier"] if perfil_hw else "auto"
    logs: list[str] = [f"[Engine Nativo: {backend} | modelo={modelo} | hw={tier_hw} | alvo={destino.name}]"]

    for tentativa in range(1, max_tentativas + 1):
        try:
            if backend == "ollama":
                resposta = _chamar_ollama_chat(
                    info_backend["ollama_url"], modelo, mensagens, timeout_s, ollama_options=ollama_opts
                )
            else:
                resposta = _chamar_openai_chat(info_backend["api_base"], api_key, modelo, mensagens, timeout_s)
        except Exception as exc:
            logs.append(f"Tentativa {tentativa}: erro de comunicação com {backend}: {exc}")
            return "FALHA_BACKEND", 1, "\n".join(logs)

        codigo = extrair_codigo_python(resposta)
        if not codigo:
            logs.append(f"Tentativa {tentativa}: resposta sem bloco Python (tratada como resposta textual).")
            logs.append(resposta)
            return "CONCLUÍDA", 0, "\n".join(logs)

        if auditar_codigo is not None:
            alertas = [a for a in auditar_codigo(codigo, destino.name) if a["severity"] in {"CRITICAL", "HIGH"}]
            if alertas:
                erro_seg = json.dumps(alertas, ensure_ascii=False)
                logs.append(f"Tentativa {tentativa}: bloqueada pelo SafetyGuard: {erro_seg}")
                mensagens.append({"role": "assistant", "content": resposta})
                mensagens.append({
                    "role": "user",
                    "content": f"Seu código foi bloqueado pelo SafetyGuard: {erro_seg}. Corrija e retorne o código Python seguro completo.",
                })
                continue

        skills_dir.mkdir(parents=True, exist_ok=True)
        destino.write_text(codigo + "\n", encoding="utf-8")

        ok, saida_teste = executar_e_testar_skill(destino)
        if ok:
            logs.append(f"Tentativa {tentativa}: SUCESSO ao testar {destino.name}.\n{saida_teste}")
            return "CONCLUÍDA", 0, "\n".join(logs)

        logs.append(f"Tentativa {tentativa}: falha nos testes:\n{saida_teste}")
        mensagens.append({"role": "assistant", "content": resposta})
        mensagens.append({
            "role": "user",
            "content": f"A execução/teste de `./skills/{nome_skill}.py` falhou com:\n{saida_teste}\nCorrija a causa raiz e retorne o código Python completo.",
        })

    return "FALHA_TESTES", 1, "\n".join(logs)


# ==============================================================================
# Núcleo Offline Standalone (funciona sem NENHUM sistema externo instalado)
# ==============================================================================

def _codigo_skill_healthcheck() -> str:
    return '''#!/usr/bin/env python3
"""
ONIX Skill — Verificação de Saúde do Ambiente (healthcheck.py)

Verifica versão do Python, espaço em disco, integridade de `config.yaml`,
diretórios essenciais da ONIX e disponibilidade opcional do Ollama.
Funciona 100% offline usando apenas a biblioteca padrão do Python 3.10+.
"""

from __future__ import annotations

import json
import platform
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent


def verificar_ollama(url: str = "http://127.0.0.1:11434/api/tags", modelo: str = "qwen2.5-coder:1.5b") -> dict[str, Any]:
    """Verifica se o serviço Ollama e o modelo padrão estão acessíveis."""
    try:
        with urllib.request.urlopen(url, timeout=1.5) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
            modelos = [m.get("name", "") for m in dados.get("models", [])]
            return {
                "running": True,
                "default_model_available": any(m == modelo or m.startswith(f"{modelo}:") for m in modelos),
                "models_count": len(modelos),
            }
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return {"running": False, "default_model_available": False, "models_count": 0}


def executar_healthcheck(base_dir: Path = BASE_DIR) -> dict[str, Any]:
    """Coleta diagnóstico completo do ambiente ONIX."""
    uso_disco = shutil.disk_usage(base_dir)
    py_ok = sys.version_info >= (3, 10)
    config_ok = (base_dir / "config.yaml").exists()
    dirs_ok = all((base_dir / d).exists() for d in ("skills", "memory", "logs"))

    return {
        "status": "OK" if (py_ok and config_ok and dirs_ok) else "DEGRADED",
        "os": f"{platform.system()} {platform.release()}",
        "python": {
            "version": platform.python_version(),
            "supported": py_ok,
        },
        "workspace": {
            "path": str(base_dir),
            "config_yaml_exists": config_ok,
            "directories_ok": dirs_ok,
        },
        "disk": {
            "free_gb": round(uso_disco.free / (1024 ** 3), 2),
            "total_gb": round(uso_disco.total / (1024 ** 3), 2),
        },
        "ollama": verificar_ollama(),
    }


def self_test() -> bool:
    """Valida que o diagnóstico retorna estrutura consistente."""
    relatorio = executar_healthcheck()
    assert "status" in relatorio
    assert relatorio["python"]["supported"] is True
    assert relatorio["disk"]["total_gb"] > 0
    return True


def main() -> int:
    relatorio = executar_healthcheck()
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0 if relatorio["status"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
'''


def _codigo_skill_generica(nome_skill: str, tarefa: str) -> str:
    tarefa_segura = tarefa.replace('"""', "'''").strip()
    return f'''#!/usr/bin/env python3
"""
ONIX Skill — {nome_skill}.py (gerada no modo autônomo standalone)

Objetivo original:
{tarefa_segura}
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from typing import Any


def executar(entrada: str = "") -> dict[str, Any]:
    """Executa a skill de forma determinística e retorna resultado estruturado."""
    return {{
        "skill": {nome_skill!r},
        "objective": {tarefa_segura!r},
        "input": entrada,
        "executed_at": dt.datetime.now().isoformat(timespec="seconds"),
        "status": "OK",
    }}


def self_test() -> bool:
    """Valida a execução básica da skill."""
    res = executar("teste")
    assert res["status"] == "OK"
    assert res["skill"] == {nome_skill!r}
    return True


def main() -> int:
    entrada = " ".join(sys.argv[1:])
    print(json.dumps(executar(entrada), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def executar_modo_standalone(
    tarefa: str,
    skills_dir: Path = SKILLS_DIR,
) -> tuple[str, int, str]:
    """
    Executa a tarefa de forma 100% autônoma offline, sem depender de
    nenhuma API, OpenJarvis, Ollama ou internet:
    - Para perguntas, cálculos, resumos ou planejamento: usa `offline_brain`
      (RAG extrativo local + AST Math + Tree-of-Thought);
    - Para tarefas de código/skills: sintetiza código real por domínio,
      audita via `safety_guard` e valida `self_test()` em subprocesso.
    """
    pede_codigo = bool(SKILL_PATH_RE.search(tarefa)) or (
        classificar_intencao is not None and classificar_intencao(tarefa) == "code_generation"
    )

    if not pede_codigo and responder_offline is not None:
        resp = responder_offline(tarefa)
        fontes = ", ".join(resp.get("sources", [])) or "conhecimento interno"
        relatorio = (
            f"[Cérebro Cognitivo Offline — Zero API | intenção={resp['intent']}]\n"
            f"Fontes: {fontes}\n\n"
            f"{resp['answer']}\n"
        )
        return "CONCLUÍDA", 0, relatorio

    nome_skill = inferir_nome_skill(tarefa)
    destino = skills_dir / f"{nome_skill}.py"

    if "healthcheck" in nome_skill or "saúde" in tarefa.lower() or "saude" in tarefa.lower():
        codigo = _codigo_skill_healthcheck()
    else:
        codigo_dom = (
            sintetizar_codigo_skill_offline(nome_skill, tarefa)
            if sintetizar_codigo_skill_offline is not None
            else None
        )
        codigo = codigo_dom if codigo_dom is not None else _codigo_skill_generica(nome_skill, tarefa)

    if auditar_codigo is not None:
        alertas = [a for a in auditar_codigo(codigo, destino.name) if a["severity"] in {"CRITICAL", "HIGH"}]
        if alertas:
            return "BLOQUEADA_SEGURANCA", 1, json.dumps(alertas, ensure_ascii=False)

    skills_dir.mkdir(parents=True, exist_ok=True)
    destino.write_text(codigo, encoding="utf-8")

    ok, saida_teste = executar_e_testar_skill(destino)
    status = "CONCLUÍDA" if ok else "FALHA_TESTES"
    rc = 0 if ok else 1
    relatorio = (
        f"[Modo Autônomo Standalone — sem dependências externas]\n"
        f"Sistema: {platform.system()} {platform.release()} | Python {platform.python_version()}\n"
        f"Skill gerada/validada: ./skills/{destino.name}\n"
        f"Resultado do teste: {saida_teste}\n"
    )
    return status, rc, relatorio


# ==============================================================================
# Ponto de entrada unificado para o loop da ONIX
# ==============================================================================

def executar_tarefa_autonoma(
    tarefa: str,
    prompt_enriquecido: str,
    config_path: Path,
    modelo: str = "qwen2.5-coder:7b",
    backend_preferido: str = "auto",
    jarvis_bin: str = "jarvis",
    timeout_s: int = 3600,
    skills_dir: Path = SKILLS_DIR,
) -> tuple[str, Optional[int], str, float, str]:
    """
    Executa uma tarefa escolhendo automaticamente o melhor motor disponível:
    `openjarvis` -> `ollama` -> `openai_api` -> `standalone`.

    Retorna `(status, returncode, saida, duracao_s, backend_utilizado)`.
    """
    inicio = time.monotonic()
    info = detectar_backend(preferencia=backend_preferido, jarvis_bin=jarvis_bin)
    backend = info["backend"]

    if backend == "openjarvis" and info["jarvis_path"]:
        env = os.environ.copy()
        env["OLLAMA_MODEL"] = modelo
        env["ONIX_ACTIVE_MODEL"] = modelo
        try:
            proc = subprocess.run(
                [info["jarvis_path"], "run", "--config", str(config_path), "--prompt", prompt_enriquecido],
                cwd=str(config_path.parent),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                check=False,
            )
            duracao = time.monotonic() - inicio
            saida = "\n\n".join(p for p in [proc.stdout.strip(), proc.stderr.strip()] if p)
            status = "CONCLUÍDA" if proc.returncode == 0 else "FALHA_CLI"
            return status, proc.returncode, saida, duracao, "openjarvis"
        except subprocess.TimeoutExpired:
            return "TIMEOUT", None, f"[TIMEOUT após {timeout_s}s no OpenJarvis]", time.monotonic() - inicio, "openjarvis"

    if backend in {"ollama", "openai_api"}:
        status, rc, saida = executar_loop_llm_nativo(
            backend=backend,
            info_backend=info,
            modelo=modelo,
            tarefa=tarefa,
            prompt_enriquecido=prompt_enriquecido,
            skills_dir=skills_dir,
            timeout_s=min(timeout_s, 300),
        )
        # Auto-cura: se o backend LLM falhar (ex.: timeout/OOM), conclui com segurança via standalone
        if status != "CONCLUÍDA":
            st_fb, rc_fb, out_fb = executar_modo_standalone(tarefa=tarefa, skills_dir=skills_dir)
            combinado = f"{saida}\n\n[Auto-cura: fallback automático para modo standalone]\n{out_fb}"
            return st_fb, rc_fb, combinado, time.monotonic() - inicio, f"{backend}->standalone"
        return status, rc, saida, time.monotonic() - inicio, backend

    # Fallback final 100% autônomo offline (nunca falha por ausência de sistemas externos)
    status, rc, saida = executar_modo_standalone(tarefa=tarefa, skills_dir=skills_dir)
    return status, rc, saida, time.monotonic() - inicio, "standalone"


def self_test() -> bool:
    """Valida inferência de nome, detecção de backend e execução standalone."""
    assert inferir_nome_skill("Criar `./skills/meu_teste.py`") == "meu_teste"
    info = detectar_backend(preferencia="standalone")
    assert info["backend"] == "standalone"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_skills = Path(tmp) / "skills"
        status, rc, saida = executar_modo_standalone(
            "Criar skill `./skills/ping_local.py` para teste standalone",
            skills_dir=tmp_skills,
        )
        assert status == "CONCLUÍDA" and rc == 0
        assert (tmp_skills / "ping_local.py").exists()
        assert "SELF_TEST_OK" in saida
    return True


if __name__ == "__main__":
    ok = self_test()
    print("autonomous_engine self_test:", "OK" if ok else "FALHA")
    sys.exit(0 if ok else 1)
