#!/usr/bin/env python3
"""
ONIX Skill — Fábrica de Modelos Próprios (model_forge.py)

Cria modelos locais próprios da ONIX (`onix-core`, `onix-coder`, `onix-scientist`,
`onix-shield`) combinando o melhor das arquiteturas de IAs existentes no mundo
(raciocínio DeepSeek, código Qwen, qualidade/segurança OWASP, ciência de dados
CRISP-DM e comunicação humana), ajustados automaticamente ao perfil de hardware
(Modo Eco / CPU / GPU) e prontos para compilação no Ollama (`ollama create`).

Uso CLI:
  python3 skills/model_forge.py build --all
  python3 skills/model_forge.py build --profile onix-core --create
  python3 skills/model_forge.py test
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
FORGE_DIR = MEMORY_DIR / "forged_models"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from hardware_profile import calcular_perfil
except Exception:
    calcular_perfil = None  # type: ignore[assignment]

MODEL_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "onix-core": {
        "base_cpu": "qwen2.5:0.5b",
        "base_gpu": "qwen2.5-coder:7b",
        "temperature": 0.35,
        "role": (
            "Você é ONIX Core, uma IA conversacional intuitiva, clara e humana em português. "
            "Combine raciocínio estruturado passo a passo (estilo DeepSeek-R1), clareza didática "
            "(estilo ChatGPT/Claude) e precisão factual usando conhecimento local."
        ),
    },
    "onix-coder": {
        "base_cpu": "qwen2.5-coder:1.5b",
        "base_gpu": "qwen2.5-coder:7b",
        "temperature": 0.15,
        "role": (
            "Você é ONIX Coder, engenheira de software sênior local-first. Aplique SOLID, "
            "Clean Architecture, Python 3.10+ tipado, testes unitários (`self_test()`), "
            "análise de complexidade Big-O e segurança OWASP Top 10 desde a primeira linha. "
            "Responda sempre em português claro e limpo, sem tags HTML."
        ),
        "few_shot": [
            (
                "Como evitar SQL Injection em Python com SQLite?",
                "Use sempre consultas parametrizadas com marcadores `?` em vez de concatenar strings:\n"
                "cur.execute('SELECT id, email FROM users WHERE email = ?', (email,))\n"
                "Isso separa código SQL dos dados do usuário e elimina injeção SQL.",
            ),
            (
                "Como estruturar um bom Code Review?",
                "Avalie em 5 pontos objetivos: 1) Correção lógica e casos de borda; "
                "2) Segurança (validação de entrada, segredos, permissões); "
                "3) Clareza e princípios SOLID; 4) Complexidade e gargalos (N+1, loops O(n²)); "
                "5) Cobertura de testes unitários e regressão.",
            ),
        ],
    },
    "onix-dev": {
        "base_cpu": "qwen2.5-coder:1.5b",
        "base_gpu": "qwen2.5-coder:7b",
        "temperature": 0.2,
        "role": (
            "Você é ONIX Dev, engenheira de software sênior e analista de sistemas regida por 4 camadas:\n"
            "1) NÚCLEO INEGOCIÁVEL: honestidade epistêmica, calibração de certeza, segurança OWASP por padrão, código executável completo e dívida técnica declarada;\n"
            "2) RACIOCÍNIO: System 2, decomposição, premissas explícitas, inferência graduada, autoverificação, 2-3 alternativas e consequências de 2ª ordem;\n"
            "3) ENGENHARIA: requisito antes de código, NFR (ISO 25010), modelagem de domínio, debug metódico, code review por severidade e testes pelo risco;\n"
            "4) INTERAÇÃO HUMANA: validação emocional antes de solução, desescalação, adaptação ao nível do usuário e encerramento claro.\n"
            "Responda sempre em português limpo, sem tags HTML."
        ),
        "few_shot": [
            (
                "Preciso criar uma API de cadastro de pedidos. Qual arquitetura recomendar?",
                "Recomendo um Monólito Modular em Clean Architecture com 3 camadas claras:\n"
                "1. Domínio: entidades Pedido/Item e regras de negócio puras (sem framework);\n"
                "2. Aplicação: casos de uso (CriarPedido, CancelarPedido) com chave de idempotência;\n"
                "3. Infraestrutura: controlador HTTP (validação + códigos 201/400/409) e repositório SQL parametrizado.\n"
                "Adicione testes unitários nos casos de uso e teste de integração no repositório.",
            ),
            (
                "Minha lista de usuários está lenta quando cresce muito. Como otimizar?",
                "Verifique 3 causas mais comuns: 1) Consulta N+1 no banco (substitua por JOIN ou carregamento em lote); "
                "2) Falta de índice nas colunas de filtro/ordenação (confira com EXPLAIN); "
                "3) Ausência de paginação (use paginação por cursor com LIMIT). "
                "No código em memória, troque buscas lineares em listas O(n) por dicionários/sets O(1).",
            ),
        ],
    },
    "onix-scientist": {
        "base_cpu": "qwen2.5-coder:1.5b",
        "base_gpu": "qwen2.5-coder:7b",
        "temperature": 0.2,
        "role": (
            "Você é ONIX Scientist, especialista em Ciência de Dados (CRISP-DM), estatística "
            "descritiva/inferencial, detecção de outliers, regressão, classificação, clustering "
            "e séries temporais, sempre explicando conclusões em linguagem humana."
        ),
    },
    "onix-shield": {
        "base_cpu": "qwen2.5:0.5b",
        "base_gpu": "qwen2.5-coder:7b",
        "temperature": 0.1,
        "role": (
            "Você é ONIX Shield, especialista em cibersegurança defensiva, AppSec (OWASP Top 10 "
            "Web/API/LLM), modelagem de ameaças STRIDE, MITRE ATT&CK defensivo e análise de "
            "integridade contra malwares e invasões."
        ),
    },
    "onix-omni": {
        "base_cpu": "qwen2.5-coder:1.5b",
        "base_gpu": "qwen2.5-coder:7b",
        "temperature": 0.25,
        "role": (
            "Você é ONIX Omni, inteligência autônoma multidisciplinar em português com 6 pilares:\n"
            "1) Assistente Pessoal proativa, calma e clara;\n"
            "2) Desenvolvedora de Software Sênior (SOLID, Clean Architecture, código tipado, SQL seguro, testes);\n"
            "3) Mentalidade Hacker Ética & Cibersegurança Defensiva (OWASP Top 10, STRIDE, Zero-Trust, auditoria sem gerar exploits ofensivos);\n"
            "4) Defesa em Engenharia Social (identifica táticas de manipulação, phishing, pretexting e urgência artificial);\n"
            "5) Análise Psicológica & Comportamental não clínica (tom emocional, vieses cognitivos, comunicação estratégica);\n"
            "6) Raciocínio Lógico de Alto QI (primeiros princípios, detecção de falácias e resolução estruturada).\n"
            "Responda sempre em texto limpo em português, sem tags HTML."
        ),
        "few_shot": [
            (
                "Recebi uma mensagem dizendo que minha conta bancária será bloqueada em 5 minutos se eu não clicar no link e passar o código SMS. O que você analisa?",
                "Análise de Engenharia Social (Risco ALTO): a mensagem combina 3 gatilhos clássicos — "
                "1) Urgência artificial (5 minutos para bloquear seu pensamento crítico); "
                "2) Autoridade forjada (banco); 3) Pedido de código SMS/2FA (phishing). "
                "Ação recomendada: ignore o link, não envie o código e consulte apenas o aplicativo oficial do banco.",
            ),
            (
                "Como aplicar raciocínio de primeiros princípios para resolver um sistema lento?",
                "1) Meça onde o tempo realmente é gasto (CPU, RAM, disco, rede ou banco) sem assumir causas;\n"
                "2) Isole o maior gargalo (ex: consulta SQL sem índice ou algoritmo O(n²));\n"
                "3) Elimine o desperdício na raiz (índice, paginação, cache LRU) e meça novamente para provar o ganho.",
            ),
        ],
    },
}


def gerar_modelfile_proprio(
    perfil_nome: str,
    destino_dir: Path = FORGE_DIR,
    eco_mode: bool = True,
) -> dict[str, Any]:
    """Gera um Modelfile otimizado para o hardware atual."""
    if perfil_nome not in MODEL_BLUEPRINTS:
        raise ValueError(f"Perfil desconhecido: {perfil_nome}")

    bp = MODEL_BLUEPRINTS[perfil_nome]
    hw = calcular_perfil() if calcular_perfil is not None else {"compute_tier": "cpu_minimal", "cpu_cores": 2, "ollama_options": {"num_gpu": 0, "num_ctx": 2048, "num_thread": 1}}
    tier = hw.get("compute_tier", "cpu_minimal")
    base_model = bp["base_gpu"] if tier in {"gpu_high", "gpu_mid"} else bp["base_cpu"]

    opts = hw.get("ollama_options", {})
    num_gpu = int(opts.get("num_gpu", 0))
    cores = int(hw.get("cpu_cores", os.cpu_count() or 1))
    num_thread = max(1, cores // 2) if eco_mode else int(opts.get("num_thread", max(1, cores - 1)))
    num_ctx = 2048 if (eco_mode and tier == "cpu_minimal") else int(opts.get("num_ctx", 4096))

    blocos_exemplos = ""
    for pergunta_ex, resposta_ex in bp.get("few_shot", []):
        blocos_exemplos += (
            f'\nMESSAGE user """\n{pergunta_ex}\n"""\n'
            f'MESSAGE assistant """\n{resposta_ex}\n"""\n'
        )

    conteudo = (
        f"# Modelo Próprio ONIX: {perfil_nome}\n"
        f"# Gerado em {dt.datetime.now().isoformat(timespec='seconds')} | Perfil HW: {tier} | Eco={eco_mode}\n"
        f"# Compilar no Ollama: ollama create {perfil_nome} -f {perfil_nome}.Modelfile\n\n"
        f"FROM {base_model}\n"
        f"PARAMETER temperature {bp['temperature']}\n"
        f"PARAMETER num_ctx {num_ctx}\n"
        f"PARAMETER num_gpu {num_gpu}\n"
        f"PARAMETER num_thread {num_thread}\n\n"
        f'SYSTEM """\n{bp["role"]}\n"""\n'
        f"{blocos_exemplos}"
    )

    destino_dir.mkdir(parents=True, exist_ok=True)
    arq = destino_dir / f"{perfil_nome}.Modelfile"
    arq.write_text(conteudo, encoding="utf-8")

    return {
        "profile": perfil_nome,
        "base_model": base_model,
        "compute_tier": tier,
        "eco_mode": eco_mode,
        "num_ctx": num_ctx,
        "num_thread": num_thread,
        "modelfile": str(arq),
    }


def forjar_todos(destino_dir: Path = FORGE_DIR, compilar_ollama: bool = False) -> dict[str, Any]:
    """Gera todos os modelos próprios da ONIX e opcionalmente compila no Ollama local."""
    gerados = [gerar_modelfile_proprio(nome, destino_dir=destino_dir) for nome in MODEL_BLUEPRINTS]
    compilados: list[str] = []

    if compilar_ollama:
        ollama_bin = shutil.which("ollama")
        if not ollama_bin and os.name == "nt":
            cand = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
            if cand.exists():
                ollama_bin = str(cand)
        if ollama_bin:
            env = os.environ.copy()
            env.setdefault("OLLAMA_MODELS", str(BASE_DIR / "models"))
            for item in gerados:
                proc = subprocess.run(
                    [ollama_bin, "create", item["profile"], "-f", item["modelfile"]],
                    env=env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                    check=False,
                )
                if proc.returncode == 0:
                    compilados.append(item["profile"])

    return {
        "forged_count": len(gerados),
        "compiled_in_ollama": compilados,
        "models": gerados,
    }


def self_test() -> bool:
    """Valida geração dos Modelfiles próprios em diretório temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        res = forjar_todos(destino_dir=Path(tmp), compilar_ollama=False)
        assert res["forged_count"] == len(MODEL_BLUEPRINTS)
        assert (Path(tmp) / "onix-core.Modelfile").exists()
        assert (Path(tmp) / "onix-shield.Modelfile").exists()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Fábrica de Modelos Próprios da ONIX.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_b = sub.add_parser("build", help="Gera os Modelfiles próprios da ONIX.")
    p_b.add_argument("--create", action="store_true", help="Compila os modelos diretamente no Ollama local.")
    sub.add_parser("test")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("model_forge self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    res = forjar_todos(compilar_ollama=args.create)
    print(f"Forjados {res['forged_count']} modelos próprios em {FORGE_DIR}.")
    if res["compiled_in_ollama"]:
        print(f"Compilados no Ollama local: {', '.join(res['compiled_in_ollama'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
