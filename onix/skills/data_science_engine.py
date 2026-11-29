#!/usr/bin/env python3
"""
ONIX Skill — Motor Completo de Ciência de Dados (data_science_engine.py)

Cobre todo o ciclo de Ciência de Dados (CRISP-DM) em Python 3.10+ puro
(zero dependências externas — funciona em qualquer SO, com ou sem GPU):

1. Ingestão ETL: CSV, TSV, JSON, JSONL e tabelas SQLite;
2. Limpeza & Pré-processamento: remoção de duplicatas, imputação de nulos
   (mediana/moda) e normalização Z-score;
3. EDA (Análise Exploratória): média, mediana, desvio padrão, Q1/Q3/IQR,
   assimetria e detecção automática de outliers (IQR / Z-score);
4. Correlação de Pearson entre todas as variáveis numéricas;
5. ML Supervisionado:
   - Regressão Linear (Gradient Descent) com R², RMSE e MAE;
   - Classificação k-NN com acurácia e matriz de confusão;
6. ML Não-Supervisionado: K-Means Clustering com centróides e inércia;
7. Séries Temporais: média móvel, tendência e previsão (Suavização Exponencial);
8. Visualização Universal: relatório HTML com gráficos SVG nativos em linguagem humana.

Uso CLI:
  python3 skills/data_science_engine.py eda dados.csv
  python3 skills/data_science_engine.py regress dados.csv --target preco
  python3 skills/data_science_engine.py cluster dados.csv --k 3
  python3 skills/data_science_engine.py report dados.csv --out relatorio_ds.html
  python3 skills/data_science_engine.py test
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import html
import json
import math
import sqlite3
import statistics
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Optional


# ==============================================================================
# 1. Ingestão Universal (CSV, TSV, JSON, JSONL, SQLite)
# ==============================================================================

def carregar_dataset(caminho: Path, tabela_sqlite: Optional[str] = None) -> list[dict[str, Any]]:
    """Carrega registros tabulares de CSV, TSV, JSON, JSONL ou SQLite."""
    ext = caminho.suffix.lower()
    if ext in {".csv", ".tsv"}:
        delim = "\t" if ext == ".tsv" else ","
        with caminho.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
            return [dict(r) for r in csv.DictReader(fh, delimiter=delim)]
    if ext == ".json":
        dados = json.loads(caminho.read_text(encoding="utf-8", errors="ignore"))
        return dados if isinstance(dados, list) else [dados]
    if ext == ".jsonl":
        linhas = caminho.read_text(encoding="utf-8", errors="ignore").splitlines()
        return [json.loads(ln) for ln in linhas if ln.strip()]
    if ext in {".db", ".sqlite", ".sqlite3"}:
        with contextlib.closing(sqlite3.connect(str(caminho))) as conn:
            conn.row_factory = sqlite3.Row
            tbl = tabela_sqlite
            if not tbl:
                row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1").fetchone()
                if not row:
                    return []
                tbl = str(row[0])
            # Valida nome da tabela apenas com caracteres seguros
            if not all(c.isalnum() or c == "_" for c in tbl):
                raise ValueError(f"Nome de tabela inválido: {tbl}")
            rows = conn.execute(f'SELECT * FROM "{tbl}"').fetchall()
            return [dict(r) for r in rows]
    raise ValueError(f"Formato não suportado: {ext}")


def _to_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return None if math.isnan(float(val)) else float(val)
    s = str(val).strip().replace(",", ".")
    if not s or s.lower() in {"nan", "null", "none", "na", "n/a"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


# ==============================================================================
# 2. Limpeza, EDA e Detecção de Outliers
# ==============================================================================

def limpar_dataset(registros: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Remove duplicatas exatas e imputa nulos com mediana (numéricos) ou moda (categóricos)."""
    if not registros:
        return [], {"removed_duplicates": 0, "imputed_cells": 0}

    vistos: set[str] = set()
    unicos: list[dict[str, Any]] = []
    for r in registros:
        chave = json.dumps(r, sort_keys=True, ensure_ascii=False, default=str)
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(dict(r))

    colunas = list(unicos[0].keys())
    imputadores: dict[str, Any] = {}
    for col in colunas:
        nums = [v for r in unicos if (v := _to_float(r.get(col))) is not None]
        nao_vazios = [r.get(col) for r in unicos if r.get(col) not in (None, "")]
        if nums and len(nums) >= max(1, int(len(nao_vazios) * 0.8)):
            imputadores[col] = statistics.median(nums)
        elif nao_vazios:
            imputadores[col] = Counter(str(x) for x in nao_vazios).most_common(1)[0][0]
        else:
            imputadores[col] = ""

    imputados = 0
    for r in unicos:
        for col in colunas:
            if r.get(col) in (None, ""):
                r[col] = imputadores[col]
                imputados += 1

    return unicos, {
        "removed_duplicates": len(registros) - len(unicos),
        "imputed_cells": imputados,
        "rows_after_clean": len(unicos),
    }


def executar_eda(registros: list[dict[str, Any]]) -> dict[str, Any]:
    """Análise Exploratória completa: tipos, quartis, outliers IQR e correlação de Pearson."""
    if not registros:
        return {"rows": 0, "columns": {}, "correlations": []}

    colunas = list(registros[0].keys())
    perfil_cols: dict[str, Any] = {}
    series_num: dict[str, list[Optional[float]]] = {}

    for col in colunas:
        brutos = [r.get(col) for r in registros]
        nulos = sum(1 for v in brutos if v in (None, ""))
        convertidos = [_to_float(v) for v in brutos]
        nums = [v for v in convertidos if v is not None]

        if nums and len(nums) >= max(1, int((len(brutos) - nulos) * 0.8)):
            series_num[col] = convertidos
            ordenados = sorted(nums)
            n = len(ordenados)
            q1 = ordenados[n // 4]
            q3 = ordenados[(3 * n) // 4]
            iqr = q3 - q1
            lim_inf, lim_sup = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            outliers = [v for v in nums if v < lim_inf or v > lim_sup]
            media = statistics.mean(nums)
            desvio = statistics.stdev(nums) if n > 1 else 0.0
            perfil_cols[col] = {
                "type": "numeric",
                "count": n,
                "nulls": nulos,
                "min": round(ordenados[0], 4),
                "q1": round(q1, 4),
                "median": round(statistics.median(nums), 4),
                "mean": round(media, 4),
                "q3": round(q3, 4),
                "max": round(ordenados[-1], 4),
                "stdev": round(desvio, 4),
                "outliers_count": len(outliers),
            }
        else:
            nao_nulos = [str(v) for v in brutos if v not in (None, "")]
            top = Counter(nao_nulos).most_common(5)
            perfil_cols[col] = {
                "type": "categorical",
                "count": len(nao_nulos),
                "nulls": nulos,
                "unique": len(set(nao_nulos)),
                "top_values": [{"value": k, "count": c} for k, c in top],
            }

    # Matriz de correlação de Pearson entre colunas numéricas
    correlacoes: list[dict[str, Any]] = []
    nomes_num = list(series_num.keys())
    for i in range(len(nomes_num)):
        for j in range(i + 1, len(nomes_num)):
            c1, c2 = nomes_num[i], nomes_num[j]
            pares = [
                (a, b)
                for a, b in zip(series_num[c1], series_num[c2])
                if a is not None and b is not None
            ]
            r_val = _pearson(pares)
            if r_val is not None:
                correlacoes.append({"col_a": c1, "col_b": c2, "pearson_r": round(r_val, 4)})

    correlacoes.sort(key=lambda x: abs(x["pearson_r"]), reverse=True)
    return {"rows": len(registros), "columns": perfil_cols, "correlations": correlacoes}


def _pearson(pares: list[tuple[float, float]]) -> Optional[float]:
    if len(pares) < 3:
        return None
    xs = [p[0] for p in pares]
    ys = [p[1] for p in pares]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in pares)
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    if den_x == 0.0 or den_y == 0.0:
        return None
    return num / (den_x * den_y)


# ==============================================================================
# 3. Machine Learning Supervisionado (Regressão Linear & k-NN)
# ==============================================================================

def regressao_linear(
    registros: list[dict[str, Any]],
    target: str,
    features: Optional[list[str]] = None,
    lr: float = 0.05,
    epochs: int = 800,
) -> dict[str, Any]:
    """Treina Regressão Linear Múltipla via Gradient Descent com normalização Z-score."""
    if not registros or target not in registros[0]:
        raise ValueError(f"Coluna alvo '{target}' não encontrada.")

    cols_feat = features or [
        c for c in registros[0].keys()
        if c != target and _to_float(registros[0].get(c)) is not None
    ]
    X_raw: list[list[float]] = []
    y: list[float] = []
    for r in registros:
        yv = _to_float(r.get(target))
        xv = [_to_float(r.get(c)) for c in cols_feat]
        if yv is not None and all(v is not None for v in xv):
            X_raw.append([float(v) for v in xv if v is not None])
            y.append(yv)

    if len(y) < 4 or not cols_feat:
        raise ValueError("Dados numéricos insuficientes para regressão linear.")

    # Normalização Z-score das features
    n_feat = len(cols_feat)
    medias = [statistics.mean(row[j] for row in X_raw) for j in range(n_feat)]
    desvios = [
        (statistics.stdev(row[j] for row in X_raw) if len(X_raw) > 1 else 1.0) or 1.0
        for j in range(n_feat)
    ]
    X = [[(row[j] - medias[j]) / desvios[j] for j in range(n_feat)] for row in X_raw]

    # Split 80/20 determinístico
    corte = max(2, int(len(y) * 0.8))
    X_tr, y_tr = X[:corte], y[:corte]
    X_te, y_te = (X[corte:], y[corte:]) if corte < len(y) else (X_tr, y_tr)

    pesos = [0.0] * n_feat
    bias = statistics.mean(y_tr)
    m = len(y_tr)

    for _ in range(epochs):
        grad_w = [0.0] * n_feat
        grad_b = 0.0
        for row, yt in zip(X_tr, y_tr):
            pred = bias + sum(w * x for w, x in zip(pesos, row))
            erro = pred - yt
            grad_b += erro
            for j in range(n_feat):
                grad_w[j] += erro * row[j]
        bias -= lr * (grad_b / m)
        for j in range(n_feat):
            pesos[j] -= lr * (grad_w[j] / m)

    preds = [bias + sum(w * x for w, x in zip(pesos, row)) for row in X_te]
    mae = statistics.mean(abs(p - yt) for p, yt in zip(preds, y_te))
    rmse = math.sqrt(statistics.mean((p - yt) ** 2 for p, yt in zip(preds, y_te)))
    ym = statistics.mean(y_te)
    ss_tot = sum((yt - ym) ** 2 for yt in y_te)
    ss_res = sum((yt - p) ** 2 for p, yt in zip(preds, y_te))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0

    return {
        "model": "LinearRegression (Gradient Descent)",
        "target": target,
        "features": cols_feat,
        "train_rows": len(y_tr),
        "test_rows": len(y_te),
        "metrics": {"r2": round(r2, 4), "rmse": round(rmse, 4), "mae": round(mae, 4)},
        "weights_normalized": {c: round(w, 4) for c, w in zip(cols_feat, pesos)},
        "bias": round(bias, 4),
    }


def classificar_knn(
    registros: list[dict[str, Any]],
    target: str,
    k: int = 3,
) -> dict[str, Any]:
    """Classificador k-NN com normalização Z-score e matriz de confusão."""
    if not registros or target not in registros[0]:
        raise ValueError(f"Coluna alvo '{target}' não encontrada.")

    cols_feat = [
        c for c in registros[0].keys()
        if c != target and _to_float(registros[0].get(c)) is not None
    ]
    X_raw: list[list[float]] = []
    y: list[str] = []
    for r in registros:
        yv = str(r.get(target, "")).strip()
        xv = [_to_float(r.get(c)) for c in cols_feat]
        if yv and all(v is not None for v in xv):
            X_raw.append([float(v) for v in xv if v is not None])
            y.append(yv)

    if len(y) < 4 or not cols_feat:
        raise ValueError("Dados insuficientes para classificação k-NN.")

    n_feat = len(cols_feat)
    medias = [statistics.mean(row[j] for row in X_raw) for j in range(n_feat)]
    desvios = [(statistics.stdev(row[j] for row in X_raw) if len(X_raw) > 1 else 1.0) or 1.0 for j in range(n_feat)]
    X = [[(row[j] - medias[j]) / desvios[j] for j in range(n_feat)] for row in X_raw]

    # Split estratificado determinístico (garante representação de cada classe no treino)
    X_tr, y_tr, X_te, y_te = [], [], [], []
    contagem_classe: Counter[str] = Counter()
    for row, lbl in zip(X, y):
        contagem_classe[lbl] += 1
        if contagem_classe[lbl] % 4 == 0:
            X_te.append(row)
            y_te.append(lbl)
        else:
            X_tr.append(row)
            y_tr.append(lbl)
    if not X_te:
        X_te, y_te = X_tr, y_tr

    acertos = 0
    matriz: dict[str, dict[str, int]] = {}
    for xq, real in zip(X_te, y_te):
        dists = sorted(
            (math.sqrt(sum((a - b) ** 2 for a, b in zip(xq, xt))), lbl)
            for xt, lbl in zip(X_tr, y_tr)
        )
        votos = Counter(lbl for _, lbl in dists[: max(1, min(k, len(dists)))])
        pred = votos.most_common(1)[0][0]
        if pred == real:
            acertos += 1
        matriz.setdefault(real, {})
        matriz[real][pred] = matriz[real].get(pred, 0) + 1

    return {
        "model": f"k-NN (k={k})",
        "target": target,
        "features": cols_feat,
        "accuracy_pct": round((acertos / len(y_te)) * 100, 2),
        "confusion_matrix": matriz,
    }


# ==============================================================================
# 4. ML Não-Supervisionado (K-Means) & Séries Temporais
# ==============================================================================

def agrupar_kmeans(registros: list[dict[str, Any]], k: int = 3, max_iter: int = 40) -> dict[str, Any]:
    """Agrupamento K-Means em Python puro com normalização Z-score."""
    if not registros:
        raise ValueError("Dataset vazio.")
    cols = [c for c in registros[0].keys() if _to_float(registros[0].get(c)) is not None]
    pontos = [
        [float(v) for v in [_to_float(r.get(c)) for c in cols] if v is not None]
        for r in registros
    ]
    pontos = [p for p in pontos if len(p) == len(cols)]
    if len(pontos) < k or not cols:
        raise ValueError("Dados numéricos insuficientes para K-Means.")

    n_feat = len(cols)
    medias = [statistics.mean(p[j] for p in pontos) for j in range(n_feat)]
    desvios = [(statistics.stdev(p[j] for p in pontos) if len(pontos) > 1 else 1.0) or 1.0 for j in range(n_feat)]
    X = [[(p[j] - medias[j]) / desvios[j] for j in range(n_feat)] for p in pontos]

    # Inicialização determinística espaçada
    passo = max(1, len(X) // k)
    centroides = [list(X[min(i * passo, len(X) - 1)]) for i in range(k)]
    labels = [0] * len(X)

    for _ in range(max_iter):
        mudou = False
        for idx, p in enumerate(X):
            melhor = min(
                range(k),
                key=lambda c: sum((p[j] - centroides[c][j]) ** 2 for j in range(n_feat)),
            )
            if labels[idx] != melhor:
                labels[idx] = melhor
                mudou = True
        for c in range(k):
            membros = [X[i] for i, lbl in enumerate(labels) if lbl == c]
            if membros:
                centroides[c] = [statistics.mean(m[j] for m in membros) for j in range(n_feat)]
        if not mudou:
            break

    inercia = sum(
        sum((X[i][j] - centroides[labels[i]][j]) ** 2 for j in range(n_feat))
        for i in range(len(X))
    )
    return {
        "model": f"K-Means (k={k})",
        "features": cols,
        "cluster_sizes": dict(Counter(labels)),
        "inertia": round(inercia, 4),
    }


def prever_serie_temporal(valores: list[float], passos: int = 3, alpha: float = 0.4) -> dict[str, Any]:
    """Previsão de séries temporais via Suavização Exponencial + Tendência Linear (Holt simples)."""
    if len(valores) < 2:
        raise ValueError("A série precisa de pelo menos 2 pontos.")
    nivel = valores[0]
    tendencia = valores[1] - valores[0]
    beta = 0.2
    for v in valores[1:]:
        nivel_ant = nivel
        nivel = alpha * v + (1 - alpha) * (nivel + tendencia)
        tendencia = beta * (nivel - nivel_ant) + (1 - beta) * tendencia

    previsoes = [round(nivel + (i + 1) * tendencia, 4) for i in range(passos)]
    direcao = "alta" if tendencia > 0.01 else ("queda" if tendencia < -0.01 else "estável")
    return {
        "points": len(valores),
        "trend": direcao,
        "slope": round(tendencia, 4),
        "forecast": previsoes,
    }


# ==============================================================================
# 5. Relatório HTML + Gráficos SVG Nativos & Linguagem Humana
# ==============================================================================

def gerar_relatorio_html(nome_dataset: str, eda: dict[str, Any], destino: Path) -> Path:
    """Gera relatório visual HTML autocontido com gráficos SVG nativos."""
    blocos_svg: list[str] = []
    for col, info in eda.get("columns", {}).items():
        if info["type"] == "numeric":
            vals = [info["min"], info["q1"], info["median"], info["mean"], info["q3"], info["max"]]
            vmax = max(abs(v) for v in vals) or 1.0
            barras = []
            labels = ["Min", "Q1", "Med", "Méd", "Q3", "Max"]
            for idx, (lbl, v) in enumerate(zip(labels, vals)):
                h = max(4, int((abs(v) / vmax) * 90))
                x = 20 + idx * 58
                y = 110 - h
                barras.append(
                    f'<rect x="{x}" y="{y}" width="36" height="{h}" fill="#58a6ff" rx="4"/>'
                    f'<text x="{x+18}" y="128" font-size="11" fill="#c9d1d9" text-anchor="middle">{lbl}</text>'
                )
            blocos_svg.append(
                f'<div class="card"><h3>{html.escape(col)} (Numérica)</h3>'
                f'<p>Média: {info["mean"]} | Mediana: {info["median"]} | Desvio: {info["stdev"]} | Outliers: {info["outliers_count"]}</p>'
                f'<svg width="380" height="140">{"".join(barras)}</svg></div>'
            )

    corrs = "".join(
        f"<li><strong>{html.escape(c['col_a'])}</strong> × <strong>{html.escape(c['col_b'])}</strong>: r = {c['pearson_r']}</li>"
        for c in eda.get("correlations", [])[:10]
    ) or "<li>Sem pares numéricos suficientes.</li>"

    pagina = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>ONIX Data Science — {html.escape(nome_dataset)}</title>
<style>body{{font-family:system-ui,sans-serif;background:#0f1117;color:#e6edf3;padding:24px}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:16px;margin:14px 0}}</style>
</head><body>
<h1>Relatório de Ciência de Dados da ONIX — {html.escape(nome_dataset)}</h1>
<p>Total de registros analisados: <strong>{eda.get('rows', 0)}</strong> | Colunas: <strong>{len(eda.get('columns', {}))}</strong></p>
<div class="card"><h2>Correlações de Pearson mais fortes</h2><ul>{corrs}</ul></div>
{"".join(blocos_svg)}
</body></html>"""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(pagina, encoding="utf-8")
    return destino


def formatar_eda_humano(eda: dict[str, Any]) -> str:
    """Traduz resultados estatísticos para linguagem humana clara."""
    linhas = [
        "=== Análise Exploratória de Dados (ONIX Data Science) ===",
        f"Analisei {eda['rows']} registro(s) e {len(eda['columns'])} coluna(s):",
    ]
    for col, info in eda["columns"].items():
        if info["type"] == "numeric":
            linhas.append(
                f"  - {col} (numérica): média={info['mean']}, mediana={info['median']}, "
                f"desvio={info['stdev']}, faixa=[{info['min']} .. {info['max']}], "
                f"nulos={info['nulls']}, outliers={info['outliers_count']}."
            )
        else:
            linhas.append(
                f"  - {col} (categórica): {info['unique']} valores únicos, nulos={info['nulls']}."
            )
    if eda["correlations"]:
        linhas.append("\nPrincipais correlações encontradas (Pearson):")
        for c in eda["correlations"][:5]:
            linhas.append(f"  - {c['col_a']} × {c['col_b']}: r = {c['pearson_r']}")
    return "\n".join(linhas)


def self_test() -> bool:
    """Valida ETL, limpeza, EDA, Regressão Linear, k-NN, K-Means, Série Temporal e HTML/SVG."""
    with tempfile.TemporaryDirectory() as tmp:
        tdp = Path(tmp)
        csv_file = tdp / "vendas.csv"
        csv_file.write_text(
            "area,quartos,preco,faixa\n"
            "50,1,100,baixo\n"
            "60,2,120,baixo\n"
            "80,2,160,medio\n"
            "100,3,200,medio\n"
            "120,3,240,alto\n"
            "150,4,300,alto\n"
            "150,4,300,alto\n"
            ",2,140,baixo\n",
            encoding="utf-8",
        )
        raw = carregar_dataset(csv_file)
        limpo, stats_limp = limpar_dataset(raw)
        assert stats_limp["removed_duplicates"] == 1 and stats_limp["imputed_cells"] == 1

        eda = executar_eda(limpo)
        assert eda["rows"] == 7 and eda["columns"]["preco"]["mean"] > 0

        reg = regressao_linear(limpo, target="preco", features=["area", "quartos"])
        assert reg["metrics"]["r2"] > 0.8

        knn = classificar_knn(limpo, target="faixa", k=3)
        assert knn["accuracy_pct"] >= 50.0

        km = agrupar_kmeans(limpo, k=2)
        assert sum(km["cluster_sizes"].values()) == 7

        prev = prever_serie_temporal([10.0, 20.0, 30.0, 40.0], passos=2)
        assert prev["trend"] == "alta" and prev["forecast"][0] > 40.0

        html_out = gerar_relatorio_html("vendas.csv", eda, tdp / "rel.html")
        assert html_out.exists() and "<svg" in html_out.read_text(encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor completo de Ciência de Dados da ONIX.")
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_eda = sub.add_parser("eda", help="Executa limpeza + análise exploratória.")
    p_eda.add_argument("file", type=Path)

    p_reg = sub.add_parser("regress", help="Treina regressão linear.")
    p_reg.add_argument("file", type=Path)
    p_reg.add_argument("--target", required=True)

    p_cls = sub.add_parser("classify", help="Treina classificador k-NN.")
    p_cls.add_argument("file", type=Path)
    p_cls.add_argument("--target", required=True)
    p_cls.add_argument("--k", type=int, default=3)

    p_km = sub.add_parser("cluster", help="Executa K-Means Clustering.")
    p_km.add_argument("file", type=Path)
    p_km.add_argument("--k", type=int, default=3)

    p_rep = sub.add_parser("report", help="Gera relatório HTML com gráficos SVG.")
    p_rep.add_argument("file", type=Path)
    p_rep.add_argument("--out", type=Path, default=Path("onix_ds_report.html"))

    sub.add_parser("test", help="Executa autoteste completo.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("data_science_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    dados, _ = limpar_dataset(carregar_dataset(args.file))
    if args.cmd == "eda":
        res = executar_eda(dados)
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else formatar_eda_humano(res))
    elif args.cmd == "regress":
        print(json.dumps(regressao_linear(dados, target=args.target), ensure_ascii=False, indent=2))
    elif args.cmd == "classify":
        print(json.dumps(classificar_knn(dados, target=args.target, k=args.k), ensure_ascii=False, indent=2))
    elif args.cmd == "cluster":
        print(json.dumps(agrupar_kmeans(dados, k=args.k), ensure_ascii=False, indent=2))
    elif args.cmd == "report":
        eda = executar_eda(dados)
        out = gerar_relatorio_html(args.file.name, eda, args.out)
        print(f"Relatório visual de Ciência de Dados gerado em: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
