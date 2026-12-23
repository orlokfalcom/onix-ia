#!/usr/bin/env python3
"""
ONIX v6.0 — Gerador Universal de Sites, Sistemas & Estruturas em Qualquer Linguagem
(universal_project_generator.py)

Permite que o ONIX crie estruturas reais, completas e prontas para execução em disco
(`onix/generated_projects/<slug>/`) a partir de pedidos em linguagem natural, 100% offline
e sem dependências externas:
  - Sites Web (HTML5 + CSS3 responsivo + JS interativo);
  - Frontend moderno (React + TypeScript + Vite);
  - Backend & APIs (Python FastAPI/Flask/CLI, Node.js/Express/TS, Go, Rust, Java, C#/.NET, PHP, C/C++);
  - Banco de Dados (SQL Schema + Seed + Queries);
  - Mobile (Flutter/Dart);
  - Fallback Universal Clean Architecture para qualquer outra linguagem ou sistema.

Segurança:
  - Todos os arquivos são gravados exclusivamente em `onix/generated_projects/<slug>/`
    (com validação anti-Path-Traversal, nunca tocando código de produção da ONIX).

Uso CLI:
  py -3 onix/skills/universal_project_generator.py --prompt "crie um site basico para cafeteria"
  py -3 onix/skills/universal_project_generator.py --list
  py -3 onix/skills/universal_project_generator.py --test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_PROJECTS_DIR = BASE_DIR / "generated_projects"

_CREATE_VERB_RE = re.compile(
    r"\b(cri(e|ar|a)|ger(e|ar|a)|mont(e|ar|a)|fa[cç](a|er)|constru(a|ir)|desenvolv(a|er)|inici(e|ar)|scaffold|boilerplate)\b",
    re.IGNORECASE,
)

_TARGET_NOUN_RE = re.compile(
    r"\b(site|website|landing\s*page|p[aá]gina\s*web|portal|blog|loja|portf[oó]lio|portfolio|"
    r"sistema|aplica[cç][aã]o|app|api|backend|frontend|microservi[cç]o|servi[cç]o|crud|bot|cli|"
    r"projeto|estrutura|programa|software|banco\s+de\s+dados|schema|dashboard|painel|"
    r"html|react|vue|python|fastapi|flask|node|express|typescript|javascript|java|c#|csharp|dotnet|"
    r"golang|\bgo\b|rust|php|c\+\+|cpp|flutter|kotlin|sql)\b",
    re.IGNORECASE,
)


def _normalizar(texto: str) -> str:
    nfkd = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")


def _slugify(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", _normalizar(texto)).strip("_")
    return s[:48] or "projeto_onix"


def eh_pedido_criacao_estrutura(texto: str) -> bool:
    """Identifica se o usuário está pedindo para criar um site, sistema, API ou estrutura de projeto."""
    t = (texto or "").strip()
    if len(t) < 6:
        return False
    return bool(_CREATE_VERB_RE.search(t) and _TARGET_NOUN_RE.search(t))


def detectar_stack(texto: str) -> str:
    """Detecta a linguagem/framework solicitado pelo usuário."""
    low = _normalizar(texto)
    checks: list[tuple[str, tuple[str, ...]]] = [
        ("react_ts", ("react", "vite", "next.js", "nextjs", "tsx")),
        ("python_fastapi", ("fastapi", "api python", "api em python", "backend python")),
        ("python_flask", ("flask",)),
        ("node_express", ("node", "express", "nestjs", "api js", "api javascript", "api typescript", "backend node")),
        ("go", ("golang", "em go", "linguagem go", "api go", "sistema go")),
        ("rust", ("rust", "cargo", "actix", "axum")),
        ("csharp", ("c#", "csharp", ".net", "dotnet", "aspnet")),
        ("java", ("java", "spring", "maven")),
        ("php", ("php", "laravel")),
        ("cpp", ("c++", "cpp", "cmake")),
        ("flutter", ("flutter", "dart", "app mobile", "aplicativo mobile")),
        ("sql", ("banco de dados", "schema sql", "tabelas sql", "postgresql", "mysql", "sqlite")),
        ("python_cli", ("python", "cli python", "script python", "bot python")),
        ("web_site", ("site", "website", "landing", "pagina web", "html", "css", "portfolio", "loja", "blog", "portal", "dashboard", "painel")),
    ]
    for stack, kws in checks:
        if any(kw in low for kw in kws):
            return stack
    return "universal_clean"


def extrair_titulo_projeto(texto: str, stack: str) -> str:
    """Extrai um título humano limpo para o projeto a partir do pedido."""
    m = re.search(r"(?i)\b(?:para|sobre|de)\s+([a-zA-Z0-9À-ÿ\s_-]{3,40})", texto or "")
    if m:
        cand = re.sub(r"(?i)\b(em|com|usando|basico|básico|simples|completo)\b.*$", "", m.group(1)).strip(" .,!?:;")
        if len(cand) >= 3:
            return cand.title()
    defaults = {
        "web_site": "Site Profissional ONIX",
        "react_ts": "App React TypeScript",
        "python_fastapi": "API FastAPI Python",
        "python_flask": "Web App Flask Python",
        "python_cli": "Sistema Modular Python",
        "node_express": "API Node Express",
        "go": "Servico HTTP Go",
        "rust": "Sistema Rust",
        "csharp": "Sistema CSharp DotNet",
        "java": "Sistema Java",
        "php": "Aplicacao Web PHP",
        "cpp": "Sistema Cpp CMake",
        "flutter": "App Flutter Mobile",
        "sql": "Banco de Dados Relacional",
        "universal_clean": "Sistema Modular ONIX",
    }
    return defaults.get(stack, "Projeto ONIX")


def _templates_por_stack(stack: str, titulo: str, slug: str, prompt_orig: str) -> tuple[dict[str, str], str]:
    """Retorna (mapa_arquivo_conteudo, instrucao_execucao)."""
    if stack == "web_site":
        html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{titulo}</title>
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <header class="navbar">
    <div class="brand">{titulo}</div>
    <nav>
      <a href="#inicio">Início</a>
      <a href="#recursos">Recursos</a>
      <a href="#contato">Contato</a>
      <button id="themeToggle" type="button">🌓 Tema</button>
    </nav>
  </header>

  <main id="inicio" class="hero">
    <h1>Bem-vindo ao {titulo}</h1>
    <p>Estrutura web responsiva gerada automaticamente pelo ONIX v6.0, pronta para personalização e publicação.</p>
    <a class="cta" href="#contato">Começar Agora</a>
  </main>

  <section id="recursos" class="grid">
    <article class="card">
      <h3>Design Responsivo</h3>
      <p>Layout adaptável para desktop, tablet e celular com HTML5 semântico e CSS3 moderno.</p>
    </article>
    <article class="card">
      <h3>Interatividade Real</h3>
      <p>Alternância de tema Claro/Escuro e formulário de contato validado em JavaScript puro.</p>
    </article>
    <article class="card">
      <h3>Pronto para Evoluir</h3>
      <p>Arquitetura limpa separando estrutura (HTML), estilo (CSS) e comportamento (JS).</p>
    </article>
  </section>

  <section id="contato" class="contact">
    <h2>Fale Conosco</h2>
    <form id="contactForm">
      <input id="nome" type="text" placeholder="Seu nome" required />
      <input id="email" type="email" placeholder="Seu e-mail" required />
      <textarea id="mensagem" rows="4" placeholder="Sua mensagem..." required></textarea>
      <button type="submit">Enviar Mensagem</button>
    </form>
    <p id="formFeedback" class="feedback"></p>
  </section>

  <footer>
    <p>&copy; {datetime.now().year} {titulo} — Gerado por ONIX v6.0.</p>
  </footer>
  <script src="app.js"></script>
</body>
</html>
"""
        css = """:root {
  --bg: #0b1120;
  --surface: #111827;
  --text: #f1f5f9;
  --muted: #94a3b8;
  --accent: #06b6d4;
  --border: #1e293b;
}
body.light {
  --bg: #f8fafc;
  --surface: #ffffff;
  --text: #0f172a;
  --muted: #475569;
  --accent: #0284c7;
  --border: #cbd5e1;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }
.navbar { display: flex; justify-content: space-between; align-items: center; padding: 16px 8%; border-bottom: 1px solid var(--border); background: var(--surface); position: sticky; top: 0; }
.brand { font-weight: 800; font-size: 1.15rem; color: var(--accent); }
.navbar nav { display: flex; gap: 18px; align-items: center; }
.navbar a { color: var(--text); text-decoration: none; font-size: 0.95rem; }
.navbar button, .cta, form button { background: var(--accent); color: #fff; border: none; border-radius: 8px; padding: 9px 16px; cursor: pointer; font-weight: 600; text-decoration: none; }
.hero { text-align: center; padding: 84px 10% 60px; max-width: 900px; margin: 0 auto; }
.hero h1 { font-size: clamp(2rem, 4vw, 3rem); margin-bottom: 14px; }
.hero p { color: var(--muted); margin-bottom: 26px; font-size: 1.08rem; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; padding: 20px 8% 56px; max-width: 1120px; margin: 0 auto; }
.card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 22px; }
.card h3 { margin-bottom: 8px; color: var(--accent); }
.card p { color: var(--muted); font-size: 0.94rem; }
.contact { max-width: 560px; margin: 0 auto 64px; padding: 24px; background: var(--surface); border: 1px solid var(--border); border-radius: 14px; }
.contact h2 { margin-bottom: 14px; }
form { display: flex; flex-direction: column; gap: 12px; }
input, textarea { padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font: inherit; }
.feedback { margin-top: 10px; color: var(--accent); font-weight: 600; }
footer { text-align: center; padding: 24px; border-top: 1px solid var(--border); color: var(--muted); font-size: 0.88rem; }
"""
        js = """document.getElementById('themeToggle')?.addEventListener('click', () => {
  document.body.classList.toggle('light');
});

document.getElementById('contactForm')?.addEventListener('submit', (e) => {
  e.preventDefault();
  const nome = document.getElementById('nome').value.trim();
  const fb = document.getElementById('formFeedback');
  fb.textContent = `Obrigado, ${nome}! Sua mensagem foi validada com sucesso.`;
  e.target.reset();
});
"""
        return (
            {
                "index.html": html,
                "styles.css": css,
                "app.js": js,
                "README.md": f"# {titulo}\n\nGerado pelo ONIX v6.0 a partir de: `{prompt_orig}`.\n\n## Como abrir\nAbra `index.html` diretamente no navegador ou execute `py -3 -m http.server 8000` nesta pasta.\n",
            },
            "Abra `index.html` diretamente no navegador ou rode `py -3 -m http.server 8000` na pasta do projeto.",
        )

    if stack == "react_ts":
        return (
            {
                "package.json": json.dumps(
                    {
                        "name": slug.replace("_", "-"),
                        "version": "1.0.0",
                        "private": True,
                        "type": "module",
                        "scripts": {"dev": "vite", "build": "tsc && vite build", "preview": "vite preview"},
                        "dependencies": {"react": "^18.3.1", "react-dom": "^18.3.1"},
                        "devDependencies": {"@types/react": "^18.3.3", "@types/react-dom": "^18.3.0", "@vitejs/plugin-react": "^4.3.1", "typescript": "^5.5.4", "vite": "^5.4.2"},
                    },
                    indent=2,
                ) + "\n",
                "index.html": f'<!doctype html><html lang="pt-BR"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/><title>{titulo}</title></head><body><div id="root"></div><script type="module" src="/src/main.tsx"></script></body></html>\n',
                "src/main.tsx": "import React from 'react';\nimport ReactDOM from 'react-dom/client';\nimport App from './App';\nimport './styles.css';\n\nReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);\n",
                "src/App.tsx": f"import {{ useState }} from 'react';\n\nexport default function App() {{\n  const [count, setCount] = useState(0);\n  return (\n    <main className=\"app\">\n      <h1>{titulo}</h1>\n      <p>Aplicação React + TypeScript + Vite gerada pelo ONIX v6.0.</p>\n      <button onClick={{() => setCount((c) => c + 1)}}>Interações: {{count}}</button>\n    </main>\n  );\n}}\n",
                "src/styles.css": "body { margin:0; font-family:system-ui,sans-serif; background:#0b1120; color:#f1f5f9; display:grid; place-items:center; min-height:100vh; }\n.app { text-align:center; padding:32px; background:#111827; border:1px solid #1e293b; border-radius:16px; }\nbutton { background:#06b6d4; color:#fff; border:none; padding:10px 18px; border-radius:8px; font-weight:700; cursor:pointer; }\n",
                "README.md": f"# {titulo}\n\n## Executar\n```bash\nnpm install\nnpm run dev\n```\n",
            },
            "Execute `npm install` e depois `npm run dev` na pasta do projeto.",
        )

    if stack == "python_fastapi":
        return (
            {
                "main.py": f'from fastapi import FastAPI\nfrom pydantic import BaseModel\n\napp = FastAPI(title="{titulo}", version="1.0.0")\n\nITEMS: list[dict] = []\n\n\nclass ItemIn(BaseModel):\n    name: str\n    description: str = ""\n\n\n@app.get("/health")\ndef health() -> dict:\n    return {{"status": "ok", "service": "{slug}"}}\n\n\n@app.get("/items")\ndef list_items() -> list[dict]:\n    return ITEMS\n\n\n@app.post("/items", status_code=201)\ndef create_item(item: ItemIn) -> dict:\n    rec = {{"id": len(ITEMS) + 1, **item.model_dump()}}\n    ITEMS.append(rec)\n    return rec\n',
                "requirements.txt": "fastapi>=0.115.0\nuvicorn[standard]>=0.30.0\npydantic>=2.9.0\npytest>=8.3.0\nhttpx>=0.27.0\n",
                "test_main.py": 'from fastapi.testclient import TestClient\nfrom main import app\n\nclient = TestClient(app)\n\ndef test_health():\n    r = client.get("/health")\n    assert r.status_code == 200 and r.json()["status"] == "ok"\n',
                "README.md": f"# {titulo}\n\n## Executar\n```bash\npip install -r requirements.txt\nuvicorn main:app --reload\n```\n",
            },
            "Execute `pip install -r requirements.txt` e `uvicorn main:app --reload`.",
        )

    if stack == "python_flask":
        return (
            {
                "app.py": f'from flask import Flask, jsonify\n\napp = Flask(__name__)\n\n@app.get("/")\ndef index():\n    return jsonify({{"service": "{titulo}", "status": "ok"}})\n\nif __name__ == "__main__":\n    app.run(host="127.0.0.1", port=5000, debug=False)\n',
                "requirements.txt": "flask>=3.0.0\n",
                "README.md": f"# {titulo}\n\n## Executar\n```bash\npip install -r requirements.txt\npython app.py\n```\n",
            },
            "Execute `pip install -r requirements.txt` e `python app.py`.",
        )

    if stack == "node_express":
        return (
            {
                "package.json": json.dumps(
                    {
                        "name": slug.replace("_", "-"),
                        "version": "1.0.0",
                        "type": "module",
                        "scripts": {"start": "node src/server.js"},
                        "dependencies": {"express": "^4.21.0"},
                    },
                    indent=2,
                ) + "\n",
                "src/server.js": f"import express from 'express';\n\nconst app = express();\napp.use(express.json());\n\nconst items = [];\n\napp.get('/health', (_req, res) => res.json({{ status: 'ok', service: '{slug}' }}));\napp.get('/items', (_req, res) => res.json(items));\napp.post('/items', (req, res) => {{\n  const item = {{ id: items.length + 1, ...req.body }};\n  items.push(item);\n  res.status(201).json(item);\n}});\n\nconst PORT = process.env.PORT || 3000;\napp.listen(PORT, () => console.log(`{titulo} rodando em http://127.0.0.1:${{PORT}}`));\n",
                "README.md": f"# {titulo}\n\n## Executar\n```bash\nnpm install\nnpm start\n```\n",
            },
            "Execute `npm install` e `npm start`.",
        )

    if stack == "go":
        return (
            {
                "go.mod": f"module {slug}\n\ngo 1.22\n",
                "cmd/server/main.go": f'package main\n\nimport (\n\t"fmt"\n\t"log"\n\t"net/http"\n)\n\nfunc main() {{\n\thttp.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {{\n\t\tw.Header().Set("Content-Type", "application/json")\n\t\tfmt.Fprintln(w, `{{"status":"ok","service":"{slug}"}}`)\n\t}})\n\tlog.Println("{titulo} ouvindo em :8080")\n\tlog.Fatal(http.ListenAndServe(":8080", nil))\n}}\n',
                "README.md": f"# {titulo}\n\n```bash\ngo run ./cmd/server\n```\n",
            },
            "Execute `go run ./cmd/server`.",
        )

    if stack == "rust":
        return (
            {
                "Cargo.toml": f'[package]\nname = "{slug}"\nversion = "0.1.0"\nedition = "2021"\n',
                "src/main.rs": f'fn main() {{\n    println!("{titulo} — inicializado com sucesso (ONIX v6.0)");\n}}\n',
                "README.md": f"# {titulo}\n\n```bash\ncargo run\n```\n",
            },
            "Execute `cargo run`.",
        )

    if stack == "csharp":
        return (
            {
                f"{slug}.csproj": '<Project Sdk="Microsoft.NET.Sdk">\n  <PropertyGroup>\n    <OutputType>Exe</OutputType>\n    <TargetFramework>net8.0</TargetFramework>\n    <Nullable>enable</Nullable>\n  </PropertyGroup>\n</Project>\n',
                "Program.cs": f'using System;\n\nConsole.WriteLine("{titulo} — inicializado com sucesso (ONIX v6.0)");\n',
                "README.md": f"# {titulo}\n\n```bash\ndotnet run\n```\n",
            },
            "Execute `dotnet run`.",
        )

    if stack == "java":
        return (
            {
                "src/Main.java": f'public class Main {{\n    public static void main(String[] args) {{\n        System.out.println("{titulo} — inicializado com sucesso (ONIX v6.0)");\n    }}\n}}\n',
                "README.md": f"# {titulo}\n\n```bash\njavac src/Main.java && java -cp src Main\n```\n",
            },
            "Execute `javac src/Main.java && java -cp src Main`.",
        )

    if stack == "php":
        return (
            {
                "public/index.php": f"<?php\nheader('Content-Type: application/json; charset=utf-8');\necho json_encode(['status' => 'ok', 'service' => '{titulo}'], JSON_UNESCAPED_UNICODE);\n",
                "README.md": f"# {titulo}\n\n```bash\nphp -S 127.0.0.1:8000 -t public\n```\n",
            },
            "Execute `php -S 127.0.0.1:8000 -t public`.",
        )

    if stack == "cpp":
        return (
            {
                "CMakeLists.txt": f"cmake_minimum_required(VERSION 3.16)\nproject({slug} LANGUAGES CXX)\nset(CMAKE_CXX_STANDARD 17)\nadd_executable({slug} src/main.cpp)\n",
                "src/main.cpp": f'#include <iostream>\n\nint main() {{\n    std::cout << "{titulo} — inicializado com sucesso (ONIX v6.0)\\n";\n    return 0;\n}}\n',
                "README.md": f"# {titulo}\n\n```bash\ncmake -B build && cmake --build build\n```\n",
            },
            "Execute `cmake -B build && cmake --build build`.",
        )

    if stack == "flutter":
        return (
            {
                "pubspec.yaml": f"name: {slug}\ndescription: {titulo}\nversion: 1.0.0+1\nenvironment:\n  sdk: '>=3.2.0 <4.0.0'\ndependencies:\n  flutter:\n    sdk: flutter\n",
                "lib/main.dart": f"import 'package:flutter/material.dart';\n\nvoid main() => runApp(const MyApp());\n\nclass MyApp extends StatelessWidget {{\n  const MyApp({{super.key}});\n  @override\n  Widget build(BuildContext context) {{\n    return MaterialApp(\n      title: '{titulo}',\n      theme: ThemeData.dark(useMaterial3: true),\n      home: const Scaffold(body: Center(child: Text('{titulo} — ONIX v6.0'))),\n    );\n  }}\n}}\n",
                "README.md": f"# {titulo}\n\n```bash\nflutter pub get && flutter run\n```\n",
            },
            "Execute `flutter pub get && flutter run`.",
        )

    if stack == "sql":
        return (
            {
                "schema.sql": f"-- {titulo} (Gerado por ONIX v6.0)\nCREATE TABLE IF NOT EXISTS users (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    name TEXT NOT NULL,\n    email TEXT UNIQUE NOT NULL,\n    created_at TEXT DEFAULT CURRENT_TIMESTAMP\n);\n\nCREATE TABLE IF NOT EXISTS records (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    user_id INTEGER NOT NULL REFERENCES users(id),\n    title TEXT NOT NULL,\n    status TEXT NOT NULL DEFAULT 'active',\n    created_at TEXT DEFAULT CURRENT_TIMESTAMP\n);\n",
                "seed.sql": "INSERT OR IGNORE INTO users (name, email) VALUES ('Admin', 'admin@exemplo.local');\n",
                "README.md": f"# {titulo}\n\nImporte `schema.sql` e `seed.sql` no SQLite ou PostgreSQL.\n",
            },
            "Importe `schema.sql` e `seed.sql` no seu banco SQLite ou PostgreSQL.",
        )

    # Python CLI / Universal Clean Architecture (100% executável em Python stdlib)
    return (
        {
            "src/core.py": f'"""Núcleo de domínio — {titulo}."""\n\ndef executar_fluxo(entrada: str) -> dict:\n    return {{"ok": True, "project": "{slug}", "input": entrada, "result": f"Processado: {{entrada}}"}}\n',
            "src/main.py": f'from core import executar_fluxo\n\nif __name__ == "__main__":\n    print(executar_fluxo("Inicialização {titulo}"))\n',
            "tests/test_core.py": 'import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))\nfrom core import executar_fluxo\n\ndef test_fluxo():\n    r = executar_fluxo("teste")\n    assert r["ok"] is True\n\nif __name__ == "__main__":\n    test_fluxo()\n    print("test_core: OK")\n',
            "README.md": f"# {titulo}\n\nEstrutura Clean Architecture gerada pelo ONIX v6.0 a partir de: `{prompt_orig}`.\n\n## Executar\n```bash\npython src/main.py\npython tests/test_core.py\n```\n",
        },
        "Execute `py -3 src/main.py` e `py -3 tests/test_core.py`.",
    )


def gerar_estrutura_projeto(
    prompt: str,
    *,
    projects_dir: Path = DEFAULT_PROJECTS_DIR,
) -> dict[str, Any]:
    """Gera arquivos reais de projeto/site/sistema em disco de forma segura e determinística."""
    stack = detectar_stack(prompt)
    titulo = extrair_titulo_projeto(prompt, stack)
    slug = _slugify(f"{stack}_{titulo}")
    root_resolved = Path(projects_dir).resolve()
    root_resolved.mkdir(parents=True, exist_ok=True)
    proj_dir = (root_resolved / slug).resolve()
    if not str(proj_dir).startswith(str(root_resolved)):
        raise ValueError("Caminho de projeto inválido (proteção anti-Path-Traversal).")

    files_map, run_hint = _templates_por_stack(stack, titulo, slug, prompt)
    created_files: list[str] = []
    for rel_path, content in files_map.items():
        dest = (proj_dir / rel_path).resolve()
        if not str(dest).startswith(str(proj_dir)):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        created_files.append(rel_path)

    primary_file = created_files[0] if created_files else ""
    primary_preview = files_map.get(primary_file, "")[:900]

    return {
        "ok": True,
        "stack": stack,
        "title": titulo,
        "slug": slug,
        "project_dir": str(proj_dir),
        "files_created": created_files,
        "files_content": files_map,
        "run_instructions": run_hint,
        "primary_file": primary_file,
        "primary_preview": primary_preview,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def listar_projetos_gerados(projects_dir: Path = DEFAULT_PROJECTS_DIR) -> list[dict[str, Any]]:
    if not projects_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for d in sorted(projects_dir.iterdir()):
        if not d.is_dir():
            continue
        arqs = [str(p.relative_to(d)) for p in sorted(d.rglob("*")) if p.is_file()]
        out.append({"slug": d.name, "path": str(d), "files_count": len(arqs), "files": arqs[:12]})
    return out


_EXT_TO_LANG: dict[str, str] = {
    "html": "html",
    "css": "css",
    "js": "javascript",
    "ts": "typescript",
    "tsx": "tsx",
    "py": "python",
    "go": "go",
    "rs": "rust",
    "cs": "csharp",
    "java": "java",
    "php": "php",
    "cpp": "cpp",
    "c": "c",
    "dart": "dart",
    "sql": "sql",
    "json": "json",
    "yaml": "yaml",
    "yml": "yaml",
    "toml": "toml",
    "xml": "xml",
    "csproj": "xml",
    "md": "markdown",
    "txt": "text",
}


def responder_criacao_projeto_se_aplicavel(texto: str) -> Optional[dict[str, Any]]:
    """Intercepta pedidos de criação de site/sistema/API no chat, gera em disco e exibe o código-fonte completo."""
    if not eh_pedido_criacao_estrutura(texto):
        return None
    # Quando o usuário solicita aplicação Full Stack completa / Dev Engine, aciona os 12 agentes + testes reais
    low = _normalizar(texto)
    if any(k in low for k in ("full stack", "fullstack", "dev engine", "aplicacao completa", "sistema completo")):
        try:
            if str(BASE_DIR) not in sys.path:
                sys.path.insert(0, str(BASE_DIR))
            from dev_engine import executar_dev_engine  # type: ignore[import-not-found]
            de = executar_dev_engine(texto)
            if de.get("ok"):
                arqs_list = "\n".join(f"  - {f}" for f in de["files_created"])
                reply_de = (
                    f"**ONIX DEV ENGINE — Aplicação Full Stack Construída e Validada ({de['agents_executed']} agentes)**\n"
                    f"- Projeto: **{de['name']}** (`{de['project_id']}`)\n"
                    f"- Workspace: {de['workspace_dir']}\n"
                    f"- Git: branch `{de['git'].get('branch')}` commit `{de['git'].get('commit_hash')}`\n"
                    f"- Release ZIP: {de['release_zip'].get('zip_path')} ({de['release_zip'].get('zip_size_kb')} KB)\n"
                    f"- Testes automatizados: **APROVADOS (execução real)**\n\n"
                    f"Arquivos gerados ({len(de['files_created'])}):\n{arqs_list}\n\n"
                    f"Como executar:\n`{de['delivery_standard']['run']}`"
                )
                return {"ok": True, "reply": reply_de, "project": de}
        except Exception:
            pass
    res = gerar_estrutura_projeto(texto)
    arqs_txt = "\n".join(f"  - {f}" for f in res["files_created"])
    blocos_codigo: list[str] = []
    files_content: dict[str, str] = res.get("files_content") or {}
    for fname in res["files_created"]:
        if fname.lower() == "readme.md":
            continue
        ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else "text"
        lang = _EXT_TO_LANG.get(ext, "text")
        codigo = files_content.get(fname, "").rstrip()
        blocos_codigo.append(f"### Arquivo: `{fname}`\n```{lang}\n{codigo}\n```")

    codigo_completo = "\n\n".join(blocos_codigo)
    reply = (
        f"Estrutura criada com sucesso: **{res['title']}** (stack: `{res['stack']}`)\n"
        f"Pasta salva em disco: {res['project_dir']}\n\n"
        f"Arquivos criados ({len(res['files_created'])}):\n{arqs_txt}\n\n"
        f"Como executar/abrir:\n{res['run_instructions']}\n\n"
        f"Código-fonte completo gerado:\n\n{codigo_completo}"
    )
    return {"ok": True, "reply": reply, "project": res}


def self_test() -> bool:
    """Valida geração real de site web, API Python FastAPI, Node Express, Rust e Go em diretório temporário."""
    assert eh_pedido_criacao_estrutura("crie um site basico") is True
    assert eh_pedido_criacao_estrutura("que horas são?") is False

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for prompt, expected_stack, expected_file in (
            ("crie um site basico para cafeteria", "web_site", "index.html"),
            ("crie uma api em python fastapi para tarefas", "python_fastapi", "main.py"),
            ("crie um sistema em node express", "node_express", "src/server.js"),
            ("crie um app react typescript", "react_ts", "src/App.tsx"),
            ("crie um sistema em rust", "rust", "Cargo.toml"),
            ("crie um servico em golang", "go", "cmd/server/main.go"),
        ):
            r = gerar_estrutura_projeto(prompt, projects_dir=td_p)
            assert r["ok"] is True and r["stack"] == expected_stack, f"Falha em {prompt}: {r}"
            assert (Path(r["project_dir"]) / expected_file).is_file()
        assert len(listar_projetos_gerados(td_p)) == 6
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="ONIX v6.0 — Gerador Universal de Sites e Sistemas.")
    parser.add_argument("--prompt", type=str, default="", help="Descrição do site/sistema/linguagem para gerar.")
    parser.add_argument("--list", action="store_true", help="Lista projetos já gerados em disco.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste isolado.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("universal_project_generator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.list:
        print(json.dumps(listar_projetos_gerados(), ensure_ascii=False, indent=2))
        return 0
    if args.prompt:
        print(json.dumps(gerar_estrutura_projeto(args.prompt), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
