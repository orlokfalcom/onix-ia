#!/usr/bin/env python3
"""
ONIX Skill — Configuração Dinâmica de Provedores LLM & Motor de IA (llm_config.py)

Permite ao administrador ou usuário final configurar, testar e alternar o motor
de IA da ONIX em tempo real (100% Python stdlib, persistido em `memory/llm_settings.json`):
- Modo `auto`: cascata inteligente (Ollama local -> provedor configurado -> offline);
- Provedores suportados nativamente:
  `ollama`, `openai`, `gemini`, `anthropic`, `groq`, `deepseek`, `openrouter`,
  `mistral`, `custom_openai`, `offline`.
- Nunca expõe chaves de API completas para a interface (sempre mascaradas).

Uso CLI:
  python onix/skills/llm_config.py status
  python onix/skills/llm_config.py test
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
SETTINGS_FILE = MEMORY_DIR / "llm_settings.json"

PROVIDERS_CATALOG: dict[str, dict[str, str]] = {
    "auto": {
        "label": "Automático (Local-First)",
        "default_model": "",
        "base_url": "",
        "env_key": "",
    },
    "ollama": {
        "label": "Ollama Local (100% Privado)",
        "default_model": "qwen2.5-coder:1.5b",
        "base_url": "http://127.0.0.1:11434",
        "env_key": "",
    },
    "openai": {
        "label": "OpenAI (GPT)",
        "default_model": "gpt-4o-mini",
        "base_url": "https://api.openai.com/v1",
        "env_key": "OPENAI_API_KEY",
    },
    "gemini": {
        "label": "Google Gemini",
        "default_model": "gemini-2.0-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "env_key": "GEMINI_API_KEY",
    },
    "anthropic": {
        "label": "Anthropic Claude",
        "default_model": "claude-3-5-haiku-latest",
        "base_url": "https://api.anthropic.com/v1",
        "env_key": "ANTHROPIC_API_KEY",
    },
    "groq": {
        "label": "Groq (Llama ultra-rápido)",
        "default_model": "llama-3.3-70b-versatile",
        "base_url": "https://api.groq.com/openai/v1",
        "env_key": "GROQ_API_KEY",
    },
    "deepseek": {
        "label": "DeepSeek",
        "default_model": "deepseek-chat",
        "base_url": "https://api.deepseek.com/v1",
        "env_key": "DEEPSEEK_API_KEY",
    },
    "openrouter": {
        "label": "OpenRouter (Multi-Modelos)",
        "default_model": "openai/gpt-4o-mini",
        "base_url": "https://openrouter.ai/api/v1",
        "env_key": "OPENROUTER_API_KEY",
    },
    "mistral": {
        "label": "Mistral AI",
        "default_model": "mistral-small-latest",
        "base_url": "https://api.mistral.com/v1",
        "env_key": "MISTRAL_API_KEY",
    },
    "xai": {
        "label": "xAI (Grok)",
        "default_model": "grok-3-mini",
        "base_url": "https://api.x.ai/v1",
        "env_key": "XAI_API_KEY",
    },
    "perplexity": {
        "label": "Perplexity (Sonar Search AI)",
        "default_model": "sonar",
        "base_url": "https://api.perplexity.ai",
        "env_key": "PERPLEXITY_API_KEY",
    },
    "cohere": {
        "label": "Cohere (Command / Rerank)",
        "default_model": "command-a-03-2025",
        "base_url": "https://api.cohere.ai/compatibility/v1",
        "env_key": "COHERE_API_KEY",
    },
    "qwen_dashscope": {
        "label": "Alibaba Qwen (DashScope)",
        "default_model": "qwen-plus",
        "base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "env_key": "DASHSCOPE_API_KEY",
    },
    "together": {
        "label": "Together AI (Llama 4 / Open-Weights)",
        "default_model": "meta-llama/Llama-4-Scout-17B-16E-Instruct",
        "base_url": "https://api.together.xyz/v1",
        "env_key": "TOGETHER_API_KEY",
    },
    "custom_openai": {
        "label": "Servidor OpenAI-Compatível (LM Studio / vLLM / llama.cpp)",
        "default_model": "local-model",
        "base_url": "http://127.0.0.1:1234/v1",
        "env_key": "ONIX_API_KEY",
    },
    "offline": {
        "label": "Modo Offline ONIX (Zero API)",
        "default_model": "onix-offline",
        "base_url": "",
        "env_key": "",
    },
}

DEFAULT_SETTINGS: dict[str, Any] = {
    "provider": "auto",
    "model": "",
    "base_url": "",
    "api_key": "",
    "temperature": 0.35,
    "max_tokens": 900,
    "web_fallback": True,
}


def mascarar_chave(chave: str) -> str:
    """Retorna representação mascarada de uma chave de API para exibição segura."""
    limpa = (chave or "").strip()
    if not limpa:
        return ""
    if len(limpa) <= 8:
        return "*" * len(limpa)
    return f"{limpa[:4]}...{limpa[-4:]}"


def carregar_config_llm(path: Path = SETTINGS_FILE) -> dict[str, Any]:
    """Carrega a configuração atual do motor LLM (mesclando com padrões)."""
    cfg = dict(DEFAULT_SETTINGS)
    try:
        if path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                cfg.update(raw)
    except Exception:
        pass
    prov = str(cfg.get("provider", "auto")).strip().lower()
    if prov not in PROVIDERS_CATALOG:
        prov = "auto"
    cfg["provider"] = prov
    try:
        cfg["temperature"] = max(0.0, min(1.5, float(cfg.get("temperature", 0.35))))
    except (TypeError, ValueError):
        cfg["temperature"] = 0.35
    try:
        cfg["max_tokens"] = max(128, min(4096, int(cfg.get("max_tokens", 900))))
    except (TypeError, ValueError):
        cfg["max_tokens"] = 900
    cfg["web_fallback"] = bool(cfg.get("web_fallback", True))
    return cfg


def salvar_config_llm(novos: dict[str, Any], path: Path = SETTINGS_FILE) -> dict[str, Any]:
    """Salva configurações do motor LLM preservando a chave anterior se o campo vier vazio ou mascarado."""
    atual = carregar_config_llm(path)
    prov = str(novos.get("provider", atual["provider"])).strip().lower()
    if prov not in PROVIDERS_CATALOG:
        raise ValueError(f"Provedor inválido: {prov}")

    atual["provider"] = prov
    if "model" in novos:
        atual["model"] = str(novos.get("model") or "").strip()[:120]
    if "base_url" in novos:
        url = str(novos.get("base_url") or "").strip()[:300]
        if url and not (url.startswith("http://") or url.startswith("https://")):
            raise ValueError("base_url deve começar com http:// ou https://")
        atual["base_url"] = url.rstrip("/")
    if "api_key" in novos:
        k = str(novos.get("api_key") or "").strip()
        if k == "__CLEAR__":
            atual["api_key"] = ""
        elif k and "..." not in k and not set(k).issubset({"*"}):
            atual["api_key"] = k[:300]
    if "temperature" in novos:
        atual["temperature"] = max(0.0, min(1.5, float(novos["temperature"])))
    if "max_tokens" in novos:
        atual["max_tokens"] = max(128, min(4096, int(novos["max_tokens"])))
    if "web_fallback" in novos:
        atual["web_fallback"] = bool(novos["web_fallback"])

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(atual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    try:
        if os.name != "nt":
            os.chmod(path, 0o600)
    except OSError:
        pass
    return obter_config_publica(path)


def obter_chave_efetiva(provider: str, cfg: Optional[dict[str, Any]] = None) -> str:
    """Resolve a chave de API do provedor (config salva ou variável de ambiente)."""
    c = cfg or carregar_config_llm()
    if c.get("provider") == provider and str(c.get("api_key", "")).strip():
        return str(c["api_key"]).strip()
    meta = PROVIDERS_CATALOG.get(provider, {})
    env_name = meta.get("env_key", "")
    if env_name:
        val = os.environ.get(env_name, "").strip()
        if val:
            return val
    if provider in {"openai", "custom_openai"}:
        return (os.environ.get("ONIX_API_KEY") or os.environ.get("OPENAI_API_KEY") or "").strip()
    return ""


def resolver_provedor_ativo(cfg: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Resolve qual provedor externo/local está configurado (além do Ollama)."""
    c = cfg or carregar_config_llm()
    prov = c.get("provider", "auto")

    if prov == "offline":
        return {"provider": "offline", "model": "onix-offline", "base_url": "", "api_key": "", "ready": True}

    if prov == "ollama":
        meta = PROVIDERS_CATALOG["ollama"]
        return {
            "provider": "ollama",
            "model": c.get("model") or meta["default_model"],
            "base_url": (c.get("base_url") or os.environ.get("OLLAMA_HOST") or meta["base_url"]).rstrip("/"),
            "api_key": "",
            "ready": True,
        }

    if prov != "auto":
        meta = PROVIDERS_CATALOG[prov]
        key = obter_chave_efetiva(prov, c)
        base_url = (c.get("base_url") or meta["base_url"]).rstrip("/")
        model = c.get("model") or meta["default_model"]
        ready = bool(key) or prov == "custom_openai"
        return {"provider": prov, "model": model, "base_url": base_url, "api_key": key, "ready": ready}

    # Modo auto: verifica se há alguma API key configurada no ambiente (todas as principais IAs do mercado)
    for cand in (
        "groq", "gemini", "openai", "deepseek", "anthropic",
        "xai", "perplexity", "cohere", "qwen_dashscope", "together",
        "openrouter", "mistral",
    ):
        key = obter_chave_efetiva(cand, c)
        if key:
            meta = PROVIDERS_CATALOG[cand]
            return {
                "provider": cand,
                "model": meta["default_model"],
                "base_url": meta["base_url"],
                "api_key": key,
                "ready": True,
            }
    if os.environ.get("ONIX_API_BASE", "").strip():
        return {
            "provider": "custom_openai",
            "model": os.environ.get("ONIX_API_MODEL", "local-model"),
            "base_url": os.environ["ONIX_API_BASE"].strip().rstrip("/"),
            "api_key": os.environ.get("ONIX_API_KEY", "").strip(),
            "ready": True,
        }
    return {"provider": "offline", "model": "onix-offline", "base_url": "", "api_key": "", "ready": True}


def obter_config_publica(path: Path = SETTINGS_FILE) -> dict[str, Any]:
    """Retorna configuração sanitizada para exibição no painel web (sem chave em texto claro)."""
    cfg = carregar_config_llm(path)
    chave_atual = str(cfg.get("api_key", "")).strip()
    env_detectados = {
        k: bool(obter_chave_efetiva(k, cfg))
        for k in (
            "openai", "gemini", "anthropic", "groq", "deepseek",
            "xai", "perplexity", "cohere", "qwen_dashscope", "together",
            "openrouter", "mistral",
        )
    }
    return {
        "provider": cfg["provider"],
        "model": cfg.get("model", ""),
        "base_url": cfg.get("base_url", ""),
        "has_api_key": bool(chave_atual),
        "api_key_masked": mascarar_chave(chave_atual),
        "temperature": cfg["temperature"],
        "max_tokens": cfg["max_tokens"],
        "web_fallback": cfg["web_fallback"],
        "env_providers_ready": env_detectados,
        "providers": {
            k: {
                "label": v["label"],
                "default_model": v["default_model"],
                "default_base_url": v["base_url"],
            }
            for k, v in PROVIDERS_CATALOG.items()
        },
    }


def chamar_provedor_chat(
    mensagens: list[dict[str, str]],
    cfg: Optional[dict[str, Any]] = None,
    timeout_s: float = 35.0,
) -> Optional[dict[str, str]]:
    """
    Executa chamada de chat para o provedor configurado (OpenAI-compat, Gemini ou Anthropic).
    Retorna `{"reply": ..., "provider": ..., "model": ...}` ou `None` se indisponível.
    """
    c = cfg or carregar_config_llm()
    ativo = resolver_provedor_ativo(c)
    prov = ativo["provider"]
    if prov in {"offline", "ollama"} or not ativo.get("ready"):
        return None

    modelo = ativo["model"]
    base_url = ativo["base_url"].rstrip("/")
    api_key = ativo["api_key"]
    temp = float(c.get("temperature", 0.35))
    max_tok = int(c.get("max_tokens", 900))

    try:
        if prov == "gemini":
            sys_parts = [m["content"] for m in mensagens if m.get("role") == "system" and m.get("content")]
            contents = []
            for m in mensagens:
                role = m.get("role", "user")
                if role == "system":
                    continue
                g_role = "model" if role == "assistant" else "user"
                contents.append({"role": g_role, "parts": [{"text": str(m.get("content", ""))}]})
            body_obj: dict[str, Any] = {
                "contents": contents or [{"role": "user", "parts": [{"text": "Olá"}]}],
                "generationConfig": {"temperature": temp, "maxOutputTokens": max_tok},
            }
            if sys_parts:
                body_obj["systemInstruction"] = {"parts": [{"text": "\n".join(sys_parts)}]}
            url = f"{base_url}/models/{modelo}:generateContent?key={api_key}"
            req = urllib.request.Request(
                url,
                data=json.dumps(body_obj).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                d = json.loads(resp.read().decode("utf-8", errors="replace"))
            cands = d.get("candidates") or []
            parts = cands[0].get("content", {}).get("parts", []) if cands else []
            texto = "".join(str(p.get("text", "")) for p in parts).strip()
            return {"reply": texto, "provider": prov, "model": modelo} if texto else None

        if prov == "anthropic":
            sys_txt = "\n".join(m["content"] for m in mensagens if m.get("role") == "system" and m.get("content"))
            a_msgs = [
                {"role": "assistant" if m.get("role") == "assistant" else "user", "content": str(m.get("content", ""))}
                for m in mensagens
                if m.get("role") != "system"
            ]
            body_a: dict[str, Any] = {
                "model": modelo,
                "max_tokens": max_tok,
                "temperature": min(1.0, temp),
                "messages": a_msgs or [{"role": "user", "content": "Olá"}],
            }
            if sys_txt:
                body_a["system"] = sys_txt
            req = urllib.request.Request(
                f"{base_url}/messages",
                data=json.dumps(body_a).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                d = json.loads(resp.read().decode("utf-8", errors="replace"))
            blocos = d.get("content") or []
            texto = "".join(str(b.get("text", "")) for b in blocos if isinstance(b, dict)).strip()
            return {"reply": texto, "provider": prov, "model": modelo} if texto else None

        # OpenAI-compatible (OpenAI, Groq, DeepSeek, OpenRouter, Mistral, LM Studio, vLLM)
        endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload = {
            "model": modelo,
            "messages": mensagens,
            "temperature": temp,
            "max_tokens": max_tok,
        }
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
        choices = d.get("choices") or []
        texto = str(choices[0].get("message", {}).get("content", "")).strip() if choices else ""
        return {"reply": texto, "provider": prov, "model": modelo} if texto else None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, KeyError):
        return None


def testar_conexao_llm(path: Path = SETTINGS_FILE) -> dict[str, Any]:
    """Testa conectividade do provedor LLM configurado (Ollama ou API externa)."""
    cfg = carregar_config_llm(path)
    prov = cfg["provider"]
    if prov == "offline":
        return {"ok": True, "provider": "offline", "message": "Modo Offline ONIX ativo e operacional (zero dependência externa)."}

    if prov in {"auto", "ollama"}:
        ollama_url = (cfg.get("base_url") or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
        try:
            req = urllib.request.Request(f"{ollama_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            modelos = [str(m.get("name", "")) for m in (data.get("models") or []) if m.get("name")]
            return {
                "ok": True,
                "provider": "ollama",
                "models": modelos,
                "message": f"Ollama conectado em {ollama_url} ({len(modelos)} modelo(s): {', '.join(modelos[:5]) or 'nenhum baixado'}).",
            }
        except Exception as exc:
            if prov == "ollama":
                return {
                    "ok": False,
                    "provider": "ollama",
                    "models": [],
                    "message": f"Ollama não respondeu em {ollama_url}: {exc}. Inicie o Ollama ou escolha outro provedor.",
                }

    res = chamar_provedor_chat(
        [{"role": "user", "content": "Responda apenas: OK"}],
        cfg=cfg,
        timeout_s=15.0,
    )
    if res and res.get("reply"):
        return {
            "ok": True,
            "provider": res["provider"],
            "model": res["model"],
            "message": f"Conexão confirmada com {res['provider']} ({res['model']}). Resposta: {res['reply'][:80]}",
        }
    ativo = resolver_provedor_ativo(cfg)
    if ativo["provider"] == "offline":
        return {
            "ok": True,
            "provider": "offline",
            "message": "Nenhum servidor Ollama ou chave de API externa configurada; operando em Modo Offline ONIX.",
        }
    return {
        "ok": False,
        "provider": ativo["provider"],
        "message": f"Falha ao conectar em {ativo['provider']} ({ativo['model']}). Verifique chave de API, URL e internet.",
    }


def self_test() -> bool:
    """Valida leitura, salvamento seguro, mascaramento de chave e resolução de provedor."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "llm_settings.json"
        pub0 = obter_config_publica(p)
        assert pub0["provider"] == "auto" and pub0["has_api_key"] is False

        pub1 = salvar_config_llm(
            {
                "provider": "groq",
                "model": "llama-3.3-70b-versatile",
                "api_key": "gsk_test_secret_1234567890",
                "temperature": 0.4,
                "max_tokens": 1024,
            },
            path=p,
        )
        assert pub1["provider"] == "groq"
        assert pub1["has_api_key"] is True
        assert "secret" not in pub1["api_key_masked"]
        assert pub1["api_key_masked"].startswith("gsk_")

        # Atualizar modelo sem reenviar chave deve preservar a chave salva
        salvar_config_llm({"provider": "groq", "model": "llama-3.1-8b-instant", "api_key": pub1["api_key_masked"]}, path=p)
        raw = carregar_config_llm(p)
        assert raw["api_key"] == "gsk_test_secret_1234567890"
        assert raw["model"] == "llama-3.1-8b-instant"

        # Limpar chave explicitamente
        pub2 = salvar_config_llm({"provider": "offline", "api_key": "__CLEAR__"}, path=p)
        assert pub2["provider"] == "offline" and pub2["has_api_key"] is False
        res_t = testar_conexao_llm(p)
        assert res_t["ok"] is True
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Gerenciador de configuração LLM da ONIX.")
    parser.add_argument("action", choices=["status", "test"])
    args = parser.parse_args()
    if args.action == "test":
        ok = self_test()
        print("llm_config self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print(json.dumps(obter_config_publica(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
