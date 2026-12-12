#!/usr/bin/env python3
"""
ONIX Skill — Auto-Treinamento e Ingestão de Conhecimento do Disco (disk_trainer.py)

Permite que a ONIX aproveite todo o material textual/técnico existente no disco
(ou diretório raiz) onde está alocada para aprender e se autoaprimorar de forma
100% local, incremental e independente de sistemas externos (Python 3.10+ stdlib):

1. Varredura incremental por SHA-256 (ignora arquivos inalterados, binários,
   caches e arquivos sensíveis como .env / chaves privadas);
2. Base de conhecimento persistente em SQLite (`./memory/knowledge_base.db`)
   com busca rápida por relevância (TF-IDF + cosseno);
3. Extração de padrões de código, tópicos dominantes e vocabulário do disco
   em `./memory/learned_patterns.json`;
4. Geração contínua de dataset de fine-tuning (`./memory/training_dataset.jsonl`)
   no formato instruction/output para LoRA/QLoRA/Ollama;
5. Geração automática de `./memory/Modelfile.onix` para criar modelo customizado
   no Ollama com o conhecimento destilado do disco;
6. Proposição de novas skills de autoaprimoramento com base no perfil real
   dos arquivos encontrados no disco.

Uso CLI:
  python3 skills/disk_trainer.py train --root /caminho/ou/disco
  python3 skills/disk_trainer.py search "termo de busca" --top-k 5
  python3 skills/disk_trainer.py stats
  python3 skills/disk_trainer.py test
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as dt
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterator, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
DEFAULT_KB_PATH = MEMORY_DIR / "knowledge_base.db"
PATTERNS_PATH = MEMORY_DIR / "learned_patterns.json"
DATASET_PATH = MEMORY_DIR / "training_dataset.jsonl"
MODELFILE_PATH = MEMORY_DIR / "Modelfile.onix"
SYSTEM_PROMPT_FILE = BASE_DIR / "system_prompt.md"

# Extensões de texto/código seguras para aprendizado
SUPPORTED_EXTENSIONS = {
    ".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv",
    ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".sql", ".sh",
    ".ps1", ".bat", ".rs", ".go", ".java", ".c", ".cpp", ".h",
    ".hpp", ".ini", ".cfg", ".rst", ".xml", ".rb", ".php",
}

# Diretórios ignorados (sistema, dependências, caches, credenciais)
IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    "env", ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build",
    "target", "$recycle.bin", "system volume information", "windows",
    "program files", "program files (x86)", "programdata", "appdata",
    "proc", "sys", "dev", "run", ".ssh", ".aws", ".gnupg", ".kube",
    "logs", "traces",
}

# Padrões de nomes de arquivos sensíveis nunca ingeridos
SENSITIVE_NAME_RE = re.compile(
    r"(^\.env(\.|$)|secret|credential|password|id_rsa|id_ed25519|\.pem$|\.key$|\.pfx$|\.p12$)",
    re.IGNORECASE,
)

TOKEN_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]{3,}")
STOPWORDS = {
    "para", "com", "que", "uma", "dos", "das", "por", "como", "mais", "não",
    "nao", "this", "that", "with", "from", "have", "will", "your", "true",
    "false", "none", "self", "return", "import", "class", "def", "pass",
    "else", "elif", "while", "async", "await", "const", "function", "var",
    "let", "the", "and", "for", "are", "was", "were", "been", "being",
}


def detectar_raiz_disco(base: Path = BASE_DIR) -> Path:
    """
    Retorna a raiz do disco/volume onde a ONIX está alocada (ex.: `E:\\` no
    Windows ou o ponto de montagem no Linux/macOS).
    """
    resolvido = base.resolve()
    if os.name == "nt" and resolvido.anchor:
        return Path(resolvido.anchor)
    # Em Unix, sobe até encontrar um ponto de montagem diferente do pai
    atual = resolvido
    while atual != atual.parent and not os.path.ismount(atual):
        atual = atual.parent
    return atual


def _conectar(db_path: Path) -> contextlib.AbstractContextManager[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return contextlib.closing(sqlite3.connect(str(db_path)))


def inicializar_banco(db_path: Path = DEFAULT_KB_PATH) -> None:
    """Cria tabelas da base de conhecimento incremental em SQLite."""
    with _conectar(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS indexed_files (
                path TEXT PRIMARY KEY,
                sha256 TEXT NOT NULL,
                ext TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                indexed_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS knowledge_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                ext TEXT NOT NULL,
                content TEXT NOT NULL,
                tokens_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_chunks_file ON knowledge_chunks(file_path)"
        )
        conn.commit()


def tokenizar(texto: str) -> list[str]:
    """Tokeniza texto filtrando stopwords comuns."""
    return [
        t.lower()
        for t in TOKEN_RE.findall(texto)
        if t.lower() not in STOPWORDS and not t.isdigit()
    ]


def dividir_em_chunks(texto: str, tamanho: int = 1200, sobreposicao: int = 150) -> list[str]:
    """Divide texto longo em blocos com pequena sobreposição para preservação de contexto."""
    limpo = texto.strip()
    if not limpo:
        return []
    if len(limpo) <= tamanho:
        return [limpo]

    chunks: list[str] = []
    passo = max(200, tamanho - sobreposicao)
    for i in range(0, len(limpo), passo):
        pedaco = limpo[i : i + tamanho].strip()
        if pedaco:
            chunks.append(pedaco)
        if i + tamanho >= len(limpo):
            break
    return chunks


def iterar_arquivos_elegiveis(
    raiz: Path,
    max_file_bytes: int = 512 * 1024,
    max_files: int = 2000,
) -> Iterator[Path]:
    """Percorre a raiz respeitando exclusões de sistema, tamanho e privacidade."""
    contagem = 0
    for dirpath, dirnames, filenames in os.walk(raiz, topdown=True, onerror=lambda _e: None):
        # Filtra diretórios ignorados in-place para não descer neles
        dirnames[:] = [
            d for d in dirnames
            if d.lower() not in IGNORED_DIRS and not d.startswith(".Trash")
        ]
        for fname in filenames:
            if SENSITIVE_NAME_RE.search(fname):
                continue
            caminho = Path(dirpath) / fname
            ext = caminho.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            try:
                st = caminho.stat()
                if st.st_size == 0 or st.st_size > max_file_bytes:
                    continue
            except OSError:
                continue

            yield caminho
            contagem += 1
            if contagem >= max_files:
                return


def _extrair_amostras_treino_python(caminho: Path, codigo: str) -> list[dict[str, str]]:
    """Extrai pares instrução/saída reais de funções Python documentadas."""
    amostras: list[dict[str, str]] = []
    try:
        arvore = ast.parse(codigo, filename=str(caminho))
    except SyntaxError:
        return amostras

    linhas = codigo.splitlines()
    for node in ast.walk(arvore):
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            doc = (ast.get_docstring(node) or "").strip()
            if not doc or not hasattr(node, "end_lineno") or node.end_lineno is None:
                continue
            trecho = "\n".join(linhas[node.lineno - 1 : node.end_lineno])
            if 40 <= len(trecho) <= 2500:
                amostras.append(
                    {
                        "instruction": f"Implemente em Python a função `{node.name}`: {doc.splitlines()[0]}",
                        "input": f"Arquivo de referência: {caminho.name}",
                        "output": trecho,
                        "source": str(caminho),
                    }
                )
    return amostras


def _extrair_amostras_treino_doc(caminho: Path, texto: str) -> list[dict[str, str]]:
    """Extrai pares de conhecimento de arquivos Markdown/Texto estruturados."""
    amostras: list[dict[str, str]] = []
    secoes = re.split(r"\n(?=#{1,3}\s+)", texto)
    for sec in secoes[:6]:
        linhas = [ln for ln in sec.strip().splitlines() if ln.strip()]
        if len(linhas) < 2:
            continue
        titulo = linhas[0].lstrip("# ").strip()
        corpo = "\n".join(linhas[1:]).strip()
        if 40 <= len(corpo) <= 2000:
            amostras.append(
                {
                    "instruction": f"Explique e aplique o conceito/procedimento: {titulo}",
                    "input": f"Documento local: {caminho.name}",
                    "output": corpo,
                    "source": str(caminho),
                }
            )
    return amostras


def treinar_com_disco(
    raiz: Path,
    db_path: Path = DEFAULT_KB_PATH,
    patterns_path: Path = PATTERNS_PATH,
    dataset_path: Path = DATASET_PATH,
    modelfile_path: Path = MODELFILE_PATH,
    max_files: int = 2000,
    max_file_bytes: int = 512 * 1024,
) -> dict[str, Any]:
    """
    Executa ciclo completo de auto-treinamento incremental sobre o material
    existente na raiz/disco informado.
    """
    inicializar_banco(db_path)
    raiz_resolvida = raiz.resolve()

    novos_ou_alterados = 0
    ignorados_inalterados = 0
    erros_leitura = 0
    chunks_criados = 0
    ext_counter: Counter[str] = Counter()
    vocab_counter: Counter[str] = Counter()
    amostras_dataset: list[dict[str, str]] = []

    with _conectar(db_path) as conn:
        existentes = {
            row[0]: row[1]
            for row in conn.execute("SELECT path, sha256 FROM indexed_files").fetchall()
        }

        for arquivo in iterar_arquivos_elegiveis(
            raiz_resolvida, max_file_bytes=max_file_bytes, max_files=max_files
        ):
            ext = arquivo.suffix.lower()
            ext_counter[ext] += 1
            chave = str(arquivo)

            try:
                raw = arquivo.read_bytes()
                sha = hashlib.sha256(raw).hexdigest()
                texto = raw.decode("utf-8", errors="ignore")
            except OSError:
                erros_leitura += 1
                continue

            if not texto.strip():
                continue

            # Extrai amostras de fine-tuning mesmo em arquivos já indexados
            if ext == ".py":
                amostras_dataset.extend(_extrair_amostras_treino_python(arquivo, texto))
            elif ext in {".md", ".rst", ".txt"}:
                amostras_dataset.extend(_extrair_amostras_treino_doc(arquivo, texto))

            if existentes.get(chave) == sha:
                ignorados_inalterados += 1
                continue

            novos_ou_alterados += 1
            conn.execute("DELETE FROM knowledge_chunks WHERE file_path = ?", (chave,))

            for idx, chunk in enumerate(dividir_em_chunks(texto)):
                toks = tokenizar(chunk)
                if not toks:
                    continue
                vocab_counter.update(toks)
                freq = dict(Counter(toks).most_common(60))
                conn.execute(
                    """
                    INSERT INTO knowledge_chunks (file_path, chunk_index, ext, content, tokens_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (chave, idx, ext, chunk, json.dumps(freq, ensure_ascii=False)),
                )
                chunks_criados += 1

            conn.execute(
                """
                INSERT OR REPLACE INTO indexed_files (path, sha256, ext, size_bytes, indexed_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (chave, sha, ext, len(raw), dt.datetime.now().isoformat(timespec="seconds")),
            )

        conn.commit()
        total_files = int(conn.execute("SELECT COUNT(*) FROM indexed_files").fetchone()[0])
        total_chunks = int(conn.execute("SELECT COUNT(*) FROM knowledge_chunks").fetchone()[0])

    # Atualiza dataset JSONL de fine-tuning (deduplicado)
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    vistos: set[str] = set()
    linhas_jsonl: list[str] = []
    for item in amostras_dataset[:5000]:
        chave_item = hashlib.sha256(
            (item["instruction"] + item["output"]).encode("utf-8")
        ).hexdigest()
        if chave_item not in vistos:
            vistos.add(chave_item)
            linhas_jsonl.append(json.dumps(item, ensure_ascii=False))
    dataset_path.write_text("\n".join(linhas_jsonl) + ("\n" if linhas_jsonl else ""), encoding="utf-8")

    # Propostas de autoaprimoramento baseadas no perfil real do disco
    propostas = _propor_melhorias_por_perfil(ext_counter)
    top_termos = [t for t, _ in vocab_counter.most_common(25)]

    padroes = {
        "trained_at": dt.datetime.now().isoformat(timespec="seconds"),
        "root_scanned": str(raiz_resolvida),
        "files_new_or_updated": novos_ou_alterados,
        "files_unchanged": ignorados_inalterados,
        "files_total_indexed": total_files,
        "chunks_total_indexed": total_chunks,
        "dataset_examples": len(linhas_jsonl),
        "extensions_distribution": dict(ext_counter.most_common(15)),
        "top_domain_terms": top_termos,
        "suggested_improvements": propostas,
    }
    patterns_path.parent.mkdir(parents=True, exist_ok=True)
    patterns_path.write_text(json.dumps(padroes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Gera Modelfile.onix atualizado com o perfil de domínio aprendido do disco
    _gerar_modelfile(modelfile_path, padroes)

    return padroes


def _propor_melhorias_por_perfil(ext_counter: Counter[str]) -> list[str]:
    """Sugere novas skills úteis que ainda não existem em `./skills/`."""
    skills_dir = BASE_DIR / "skills"
    existentes = {p.name for p in skills_dir.glob("*.py")} if skills_dir.exists() else set()

    candidatas = [
        (
            "code_quality_audit.py",
            ext_counter.get(".py", 0) >= 3,
            "Criar skill `./skills/code_quality_audit.py` para analisar complexidade, docstrings e cobertura de testes nos scripts Python do disco.",
        ),
        (
            "doc_synthesizer.py",
            ext_counter.get(".md", 0) + ext_counter.get(".txt", 0) >= 2,
            "Criar skill `./skills/doc_synthesizer.py` para sintetizar resumos e mapas conceituais dos documentos Markdown/TXT indexados.",
        ),
        (
            "data_profiler.py",
            ext_counter.get(".csv", 0) + ext_counter.get(".json", 0) >= 1,
            "Criar skill `./skills/data_profiler.py` para gerar estatísticas automáticas de arquivos CSV e JSON encontrados no disco.",
        ),
        (
            "log_analyzer.py",
            True,
            "Criar skill `./skills/log_analyzer.py` para analisar logs locais, detectar padrões de erro e gerar resumos em linguagem humana.",
        ),
    ]

    sugestoes = [desc for nome, cond, desc in candidatas if cond and nome not in existentes]
    if not sugestoes:
        sugestoes.append(
            "Revisar e expandir os testes das skills atuais em `./skills/`, registrando as melhorias em linguagem humana no diário."
        )
    return sugestoes


def _gerar_modelfile(modelfile_path: Path, padroes: dict[str, Any]) -> None:
    """Gera um Ollama Modelfile destilando o prompt da ONIX + domínio aprendido do disco."""
    prompt_base = (
        SYSTEM_PROMPT_FILE.read_text(encoding="utf-8").strip()
        if SYSTEM_PROMPT_FILE.exists()
        else "Você é a ONIX, uma IA autônoma local-first."
    )
    termos = ", ".join(padroes.get("top_domain_terms", [])[:15]) or "python, automação, agentes"
    ext_resumo = json.dumps(padroes.get("extensions_distribution", {}), ensure_ascii=False)

    conteudo = (
        "# Gerado automaticamente por ONIX disk_trainer.py\n"
        "# Para criar o modelo personalizado no Ollama:\n"
        "#   ollama create onix-custom -f memory/Modelfile.onix\n\n"
        "FROM qwen2.5-coder:7b\n"
        "PARAMETER temperature 0.2\n"
        "PARAMETER num_ctx 32768\n\n"
        'SYSTEM """\n'
        f"{prompt_base}\n\n"
        "## Conhecimento Destilado do Disco Local\n"
        f"- Raiz analisada: {padroes.get('root_scanned')}\n"
        f"- Arquivos indexados: {padroes.get('files_total_indexed')} "
        f"({padroes.get('chunks_total_indexed')} chunks)\n"
        f"- Distribuição de materiais: {ext_resumo}\n"
        f"- Termos-chave do domínio: {termos}\n"
        '"""\n'
    )
    modelfile_path.parent.mkdir(parents=True, exist_ok=True)
    modelfile_path.write_text(conteudo, encoding="utf-8")


def buscar_conhecimento(
    consulta: str,
    top_k: int = 4,
    db_path: Path = DEFAULT_KB_PATH,
) -> list[dict[str, Any]]:
    """Busca os trechos mais relevantes do disco usando TF-IDF + similaridade de cosseno."""
    if not db_path.exists():
        return []

    toks_q = tokenizar(consulta)
    if not toks_q:
        return []

    termos_unicos = list(dict.fromkeys(toks_q))[:6]
    condicoes = " OR ".join("tokens_json LIKE ?" for _ in termos_unicos)
    parametros: list[Any] = [f'%"{t}"%' for t in termos_unicos]
    parametros.append(250)

    with _conectar(db_path) as conn:
        linhas = conn.execute(
            f"SELECT file_path, chunk_index, ext, content, tokens_json FROM knowledge_chunks WHERE {condicoes} LIMIT ?",
            parametros,
        ).fetchall()

    if not linhas:
        return []

    n_docs = len(linhas)
    df: Counter[str] = Counter()
    docs_freq: list[dict[str, int]] = []
    for row in linhas:
        freq = json.loads(row[4])
        docs_freq.append(freq)
        for termo in freq:
            df[termo] += 1

    q_tf = Counter(toks_q)
    q_total = max(len(toks_q), 1)
    vec_q = {
        t: (cnt / q_total) * (math.log((n_docs + 1) / (df[t] + 1)) + 1.0)
        for t, cnt in q_tf.items()
    }
    norm_q = math.sqrt(sum(v * v for v in vec_q.values()))
    if norm_q == 0.0:
        return []

    resultados: list[dict[str, Any]] = []
    for (file_path, chunk_idx, ext, content, _), freq in zip(linhas, docs_freq):
        comuns = set(vec_q).intersection(freq)
        if not comuns:
            continue
        total_doc = max(sum(freq.values()), 1)
        vec_d = {
            t: (cnt / total_doc) * (math.log((n_docs + 1) / (df[t] + 1)) + 1.0)
            for t, cnt in freq.items()
        }
        dot = sum(vec_q[t] * vec_d[t] for t in comuns)
        norm_d = math.sqrt(sum(v * v for v in vec_d.values()))
        if norm_d == 0.0:
            continue
        score = dot / (norm_q * norm_d)
        resultados.append(
            {
                "file_path": file_path,
                "chunk_index": chunk_idx,
                "ext": ext,
                "score": round(score, 4),
                "excerpt": content[:500],
            }
        )

    resultados.sort(key=lambda r: r["score"], reverse=True)
    return resultados[: max(1, top_k)]


def obter_estatisticas(db_path: Path = DEFAULT_KB_PATH) -> dict[str, Any]:
    """Retorna estatísticas da base de conhecimento treinada."""
    if not db_path.exists():
        return {"indexed_files": 0, "indexed_chunks": 0, "db_exists": False}
    with _conectar(db_path) as conn:
        f_cnt = int(conn.execute("SELECT COUNT(*) FROM indexed_files").fetchone()[0])
        c_cnt = int(conn.execute("SELECT COUNT(*) FROM knowledge_chunks").fetchone()[0])
    return {"indexed_files": f_cnt, "indexed_chunks": c_cnt, "db_exists": True}


def self_test() -> bool:
    """Valida varredura incremental, dataset JSONL, Modelfile e busca TF-IDF."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        docs = tdp / "material"
        docs.mkdir()
        (docs / "guia.md").write_text(
            "# Arquitetura Neural Local\nA ONIX usa memória vetorial e busca TF-IDF no disco.\n",
            encoding="utf-8",
        )
        (docs / "exemplo.py").write_text(
            'def calcular_media(valores: list[float]) -> float:\n'
            '    """Calcula a média aritmética de uma lista de números."""\n'
            '    return sum(valores) / len(valores) if valores else 0.0\n',
            encoding="utf-8",
        )
        (docs / ".env").write_text("SECRET_KEY=nao_ingerir\n", encoding="utf-8")

        db = tdp / "kb.db"
        pat = tdp / "patterns.json"
        ds = tdp / "dataset.jsonl"
        mf = tdp / "Modelfile.onix"

        r1 = treinar_com_disco(docs, db_path=db, patterns_path=pat, dataset_path=ds, modelfile_path=mf)
        assert r1["files_new_or_updated"] == 2  # .env ignorado!
        assert r1["dataset_examples"] >= 2
        assert mf.exists() and pat.exists() and ds.exists()

        # Segunda execução incremental: 0 novos arquivos
        r2 = treinar_com_disco(docs, db_path=db, patterns_path=pat, dataset_path=ds, modelfile_path=mf)
        assert r2["files_new_or_updated"] == 0 and r2["files_unchanged"] == 2

        achados = buscar_conhecimento("memória vetorial disco", top_k=2, db_path=db)
        assert len(achados) >= 1 and "guia.md" in achados[0]["file_path"]
    return True


def formatar_relatorio_humano(padroes: dict[str, Any]) -> str:
    """Traduz o relatório de auto-treinamento para linguagem humana clara em português."""
    novos = padroes.get("files_new_or_updated", 0)
    inalterados = padroes.get("files_unchanged", 0)
    total = padroes.get("files_total_indexed", 0)
    chunks = padroes.get("chunks_total_indexed", 0)
    exemplos = padroes.get("dataset_examples", 0)
    termos = ", ".join(padroes.get("top_domain_terms", [])[:8]) or "conceitos gerais"
    sugestoes = padroes.get("suggested_improvements", [])

    linhas = [
        "=== Relatório de Auto-Treinamento e Evolução da ONIX ===",
        f"Acabei de estudar o material disponível em: {padroes.get('root_scanned')}",
        f"- Novidades assimiladas agora: {novos} arquivo(s) novo(s) ou atualizado(s) ({inalterados} já conhecidos).",
        f"- Base total de conhecimento: {total} arquivo(s) organizados em {chunks} trechos de estudo.",
        f"- Exemplos gerados para meu aprimoramento contínuo: {exemplos} registros de treino.",
        f"- Principais assuntos que identifiquei nesse material: {termos}.",
    ]
    if sugestoes:
        linhas.append("\nPróximos passos que proponho para minha própria evolução:")
        for idx, sug in enumerate(sugestoes, start=1):
            linhas.append(f"  {idx}. {sug}")
    return "\n".join(linhas)


def formatar_busca_humana(consulta: str, resultados: list[dict[str, Any]]) -> str:
    """Apresenta os trechos recuperados do disco em linguagem natural."""
    if not resultados:
        return f"Ainda não encontrei nada sobre '{consulta}' no material que estudei. Posso fazer um novo auto-treino se você quiser."
    linhas = [f"Encontrei {len(resultados)} referência(s) útil(eis) sobre '{consulta}':"]
    for idx, r in enumerate(resultados, start=1):
        nome = Path(r["file_path"]).name
        trecho = " ".join(r["excerpt"].split())[:220]
        linhas.append(f"  {idx}. Em '{nome}' (relevância {r['score']:.2f}): \"{trecho}...\"")
    return "\n".join(linhas)


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-treinamento da ONIX sobre material do disco.")
    parser.add_argument("--json", action="store_true", help="Retorna saída técnica em JSON.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_train = sub.add_parser("train", help="Escaneia e treina com material do disco/diretório.")
    p_train.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Raiz de varredura (padrão: disco onde a ONIX está alocada).",
    )
    p_train.add_argument("--max-files", type=int, default=2000)

    p_search = sub.add_parser("search", help="Consulta conhecimento aprendido do disco.")
    p_search.add_argument("query", help="Texto de busca.")
    p_search.add_argument("--top-k", type=int, default=4)

    sub.add_parser("stats", help="Mostra estatísticas da base treinada.")
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("disk_trainer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    if args.cmd == "stats":
        st = obter_estatisticas()
        if args.json:
            print(json.dumps(st, ensure_ascii=False, indent=2))
        else:
            print(
                f"Minha base de conhecimento atual tem {st['indexed_files']} arquivo(s) "
                f"estudado(s) e {st['indexed_chunks']} trecho(s) memorizado(s)."
            )
        return 0

    if args.cmd == "search":
        res = buscar_conhecimento(args.query, top_k=args.top_k)
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else formatar_busca_humana(args.query, res))
        return 0

    if args.cmd == "train":
        raiz = args.root if args.root is not None else detectar_raiz_disco()
        rel = treinar_com_disco(raiz=raiz, max_files=args.max_files)
        print(json.dumps(rel, ensure_ascii=False, indent=2) if args.json else formatar_relatorio_humano(rel))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
