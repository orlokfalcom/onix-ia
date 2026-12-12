#!/usr/bin/env python3
"""
ONIX Skill — Aprimorador Autônomo de Projetos (project_enhancer.py)

Pega todos os projetos de um diretório fonte (ex.: pasta GitHub local), cria
uma cópia segura e limpa em uma pasta de saída (ex.: `trabalhos onix`),
aplica melhorias automáticas não-destrutivas e gera relatórios em linguagem
humana para cada projeto + um relatório geral consolidado.

Melhorias aplicadas automaticamente na cópia (nunca altera os originais):
- Limpeza de espaços sobrando no fim das linhas e padronização UTF-8/LF;
- Validação de sintaxe Python via AST + detecção de padrões de risco em
  Python, JavaScript, HTML e PHP;
- Criação de `.gitignore` adequado à stack (quando ausente);
- Criação de `README.md` documentado (quando ausente);
- Geração de `ONIX_MELHORIAS.md` em linguagem humana em cada projeto;
- Geração de `RELATORIO_GERAL_ONIX.md` na pasta de destino.

Uso CLI:
  python3 skills/project_enhancer.py --source "E:/documentos/github/GitHub" --dest "E:/documentos/ia/trabalhos onix"
  python3 skills/project_enhancer.py --test
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".idea", ".vscode", ".github",
    "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
}

TEXT_CODE_EXTS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".htm", ".css",
    ".php", ".sql", ".md", ".txt", ".json", ".yaml", ".yml", ".sh",
}

SECURITY_HINTS = [
    (re.compile(r"\beval\s*\("), "Uso de `eval()` — risco de injeção/execução arbitrária."),
    (re.compile(r"\bexec\s*\("), "Uso de `exec()` — revisar necessidade de execução dinâmica."),
    (re.compile(r"innerHTML\s*="), "Uso de `innerHTML` — prefira `textContent` ou sanitização contra XSS."),
    (re.compile(r"mysql_query\s*\(", re.IGNORECASE), "Função PHP obsoleta `mysql_query()` — migrar para PDO com prepared statements."),
    (re.compile(r"(password|senha|api_key|secret)\s*=\s*['\"][^'\"]{4,}['\"]", re.IGNORECASE), "Possível credencial fixa no código — mover para variáveis de ambiente."),
]

STACK_LABELS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".php": "PHP",
    ".sql": "SQL",
    ".java": "Java",
    ".cs": "C#",
}


def detectar_stack(ext_counts: Counter[str]) -> list[str]:
    """Identifica as linguagens/tecnologias presentes no projeto."""
    stacks: list[str] = []
    for ext, _ in ext_counts.most_common():
        label = STACK_LABELS.get(ext)
        if label and label not in stacks:
            stacks.append(label)
    return stacks or ["Geral / Documentos"]


def gerar_gitignore(stacks: list[str]) -> str:
    """Gera `.gitignore` adequado às tecnologias do projeto."""
    linhas = ["# Gerado automaticamente pela ONIX", ".DS_Store", "Thumbs.db", "*.log", ".env"]
    if "Python" in stacks:
        linhas += ["__pycache__/", "*.py[cod]", ".venv/", "venv/", ".pytest_cache/"]
    if "JavaScript" in stacks or "TypeScript" in stacks:
        linhas += ["node_modules/", "dist/", "build/"]
    if "PHP" in stacks:
        linhas += ["vendor/", "composer.lock"]
    return "\n".join(linhas) + "\n"


def gerar_readme(nome: str, stacks: list[str], total_arquivos: int, total_linhas: int) -> str:
    """Gera `README.md` inicial em linguagem humana quando ausente."""
    stack_txt = ", ".join(stacks)
    return (
        f"# {nome}\n\n"
        f"> Documentação inicial gerada automaticamente pela **ONIX** durante o processo de aprimoramento.\n\n"
        f"## Visão Geral\n"
        f"- **Tecnologias identificadas:** {stack_txt}\n"
        f"- **Arquivos analisados:** {total_arquivos}\n"
        f"- **Linhas de código/texto:** {total_linhas}\n\n"
        f"## Próximos Passos\n"
        f"Consulte [ONIX_MELHORIAS.md](./ONIX_MELHORIAS.md) para ver todas as melhorias aplicadas "
        f"e as recomendações técnicas de evolução para este projeto.\n"
    )


def aprimorar_projeto(
    src_dir: Path,
    dest_dir: Path,
    max_copy_files: int = 1200,
    max_file_bytes: int = 5 * 1024 * 1024,
) -> dict[str, Any]:
    """
    Copia e aprimora um único projeto em `dest_dir` sem tocar em `src_dir`.
    Retorna resumo detalhado das métricas e melhorias aplicadas.
    """
    nome = src_dir.name
    arquivos_validos: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(src_dir, topdown=True, onerror=lambda _e: None):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
        for fname in filenames:
            p = Path(dirpath) / fname
            try:
                if p.stat().st_size <= max_file_bytes:
                    arquivos_validos.append(p)
            except OSError:
                continue

    if not arquivos_validos:
        return {"name": nome, "status": "IGNORA_VAZIO", "files": 0}

    dest_dir.mkdir(parents=True, exist_ok=True)
    copia_completa = len(arquivos_validos) <= max_copy_files

    ext_counts: Counter[str] = Counter()
    total_linhas = 0
    arquivos_higienizados = 0
    erros_sintaxe_py: list[str] = []
    alertas_seguranca: list[str] = []
    acoes_aplicadas: list[str] = []

    for src_file in arquivos_validos:
        rel = src_file.relative_to(src_dir)
        ext = src_file.suffix.lower()
        ext_counts[ext] += 1

        dst_file = dest_dir / rel
        if copia_completa:
            dst_file.parent.mkdir(parents=True, exist_ok=True)

        if ext in TEXT_CODE_EXTS:
            try:
                bruto = src_file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            linhas = bruto.splitlines()
            total_linhas += len(linhas)

            # Auditoria de sintaxe Python
            if ext == ".py":
                try:
                    ast.parse(bruto, filename=str(rel))
                except SyntaxError as exc:
                    erros_sintaxe_py.append(f"`{rel.as_posix()}` (linha {exc.lineno}): {exc.msg}")

            # Auditoria de padrões de risco/melhoria
            for padrao, msg in SECURITY_HINTS:
                if padrao.search(bruto):
                    alertas_seguranca.append(f"`{rel.as_posix()}`: {msg}")

            # Higiene não-destrutiva: remove espaços no fim das linhas e normaliza quebra final
            limpas = [ln.rstrip() for ln in linhas]
            novo_conteudo = "\n".join(limpas) + ("\n" if limpas else "")
            if novo_conteudo != bruto:
                arquivos_higienizados += 1

            if copia_completa:
                dst_file.write_text(novo_conteudo, encoding="utf-8")
        elif copia_completa:
            try:
                shutil.copy2(src_file, dst_file)
            except OSError:
                continue

    stacks = detectar_stack(ext_counts)

    if not copia_completa:
        acoes_aplicadas.append(
            f"Repositório de grande porte ({len(arquivos_validos)} arquivos): gerado dossiê de auditoria sem duplicar o volume bruto."
        )
    else:
        acoes_aplicadas.append(f"Cópia limpa criada com {len(arquivos_validos)} arquivo(s) (sem `.git`/caches).")
        if arquivos_higienizados > 0:
            acoes_aplicadas.append(f"Higiene automática (UTF-8/LF e remoção de espaços sobrando) aplicada em {arquivos_higienizados} arquivo(s).")

    # Adiciona .gitignore se não existir
    if copia_completa and not (dest_dir / ".gitignore").exists():
        (dest_dir / ".gitignore").write_text(gerar_gitignore(stacks), encoding="utf-8")
        acoes_aplicadas.append("Criado `.gitignore` padronizado para a stack detectada.")

    # Adiciona README.md se não existir
    tem_readme = any((dest_dir / r).exists() for r in ("README.md", "readme.md", "README.txt"))
    if copia_completa and not tem_readme:
        (dest_dir / "README.md").write_text(
            gerar_readme(nome, stacks, len(arquivos_validos), total_linhas),
            encoding="utf-8",
        )
        acoes_aplicadas.append("Criado `README.md` estruturado em linguagem humana.")

    # Gera relatório individual ONIX_MELHORIAS.md
    relatorio_md = [
        f"# Relatório de Aprimoramento da ONIX — {nome}",
        "",
        f"- **Data:** {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"- **Origem preservada:** `{src_dir}`",
        f"- **Tecnologias:** {', '.join(stacks)}",
        f"- **Arquivos analisados:** {len(arquivos_validos)} | **Linhas de código/texto:** {total_linhas}",
        "",
        "## Melhorias aplicadas automaticamente",
    ]
    for a in acoes_aplicadas:
        relatorio_md.append(f"- {a}")

    relatorio_md.append("\n## Diagnóstico técnico e recomendações")
    if erros_sintaxe_py:
        relatorio_md.append("### Erros de sintaxe Python encontrados")
        for e in erros_sintaxe_py[:20]:
            relatorio_md.append(f"- {e}")
    if alertas_seguranca:
        relatorio_md.append("### Pontos de atenção de segurança e modernização")
        for s in list(dict.fromkeys(alertas_seguranca))[:25]:
            relatorio_md.append(f"- {s}")
    if not erros_sintaxe_py and not alertas_seguranca:
        relatorio_md.append("- Nenhum erro de sintaxe ou alerta crítico de segurança encontrado na varredura estática.")

    (dest_dir / "ONIX_MELHORIAS.md").write_text("\n".join(relatorio_md) + "\n", encoding="utf-8")

    return {
        "name": nome,
        "status": "APRIMORADO" if copia_completa else "AUDITADO_GRANDE_PORTE",
        "stacks": stacks,
        "files": len(arquivos_validos),
        "lines": total_linhas,
        "cleaned_files": arquivos_higienizados,
        "python_syntax_errors": len(erros_sintaxe_py),
        "security_hints": len(set(alertas_seguranca)),
        "actions": acoes_aplicadas,
        "dest": str(dest_dir),
    }


def aprimorar_todos_projetos(source_root: Path, dest_root: Path) -> dict[str, Any]:
    """Processa todos os projetos de `source_root` e salva em `dest_root`."""
    dest_root.mkdir(parents=True, exist_ok=True)
    resultados: list[dict[str, Any]] = []
    ignorados_vazios: list[str] = []

    for subdir in sorted(source_root.iterdir()):
        if not subdir.is_dir() or subdir.name in IGNORED_DIRS or subdir.name.startswith("."):
            continue
        res = aprimorar_projeto(subdir, dest_root / subdir.name)
        if res["status"] == "IGNORA_VAZIO":
            ignorados_vazios.append(subdir.name)
        else:
            resultados.append(res)

    # Gera relatório geral consolidado em linguagem humana
    linhas = [
        "# Relatório Geral — Trabalhos ONIX",
        "",
        f"Acabei de analisar e aprimorar os projetos encontrados em `{source_root}`.",
        f"- **Projetos aprimorados/auditados:** {len(resultados)}",
        f"- **Pastas vazias ignoradas:** {len(ignorados_vazios)}",
        f"- **Pasta de saída:** `{dest_root}`",
        "",
        "## Resumo por Projeto",
        "",
        "| Projeto | Status | Tecnologias | Arquivos | Higienizados | Erros Py | Alertas |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for r in resultados:
        linhas.append(
            f"| {r['name']} | {r['status']} | {', '.join(r['stacks'])} | {r['files']} | "
            f"{r['cleaned_files']} | {r['python_syntax_errors']} | {r['security_hints']} |"
        )

    linhas.append("\n> Cada pasta dentro de `trabalhos onix` contém seu arquivo `ONIX_MELHORIAS.md` com o diagnóstico detalhado.")
    (dest_root / "RELATORIO_GERAL_ONIX.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")

    return {
        "source": str(source_root),
        "dest": str(dest_root),
        "enhanced_count": len(resultados),
        "empty_skipped": len(ignorados_vazios),
        "projects": resultados,
    }


def self_test() -> bool:
    """Valida aprimoramento de projeto em diretório temporário."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        src = tdp / "github" / "meu_app"
        src.mkdir(parents=True)
        (src / "app.py").write_text("def ola():   \n    return 'oi'  \n", encoding="utf-8")
        dest = tdp / "trabalhos onix"

        res = aprimorar_todos_projetos(tdp / "github", dest)
        assert res["enhanced_count"] == 1
        assert (dest / "meu_app" / "README.md").exists()
        assert (dest / "meu_app" / ".gitignore").exists()
        assert (dest / "meu_app" / "ONIX_MELHORIAS.md").exists()
        assert (dest / "RELATORIO_GERAL_ONIX.md").exists()
        assert (dest / "meu_app" / "app.py").read_text(encoding="utf-8") == "def ola():\n    return 'oi'\n"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Aprimorador autônomo de projetos da ONIX.")
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--dest", type=Path, default=None)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("project_enhancer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if not args.source or not args.dest:
        print("Uso: python3 project_enhancer.py --source <pasta_github> --dest <trabalhos_onix>")
        return 1

    res = aprimorar_todos_projetos(args.source.resolve(), args.dest.resolve())
    print(f"Concluído! {res['enhanced_count']} projeto(s) aprimorado(s) em: {res['dest']}")
    print(f"Pastas vazias ignoradas: {res['empty_skipped']}")
    for p in res["projects"]:
        print(
            f"  - {p['name']} [{p['status']}]: {p['files']} arq, "
            f"{p['cleaned_files']} higienizados, {p['python_syntax_errors']} erro(s) Py, "
            f"{p['security_hints']} alerta(s)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
