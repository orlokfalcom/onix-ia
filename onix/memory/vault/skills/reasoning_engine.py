#!/usr/bin/env python3
"""
ONIX Skill — Motor de Raciocínio Estruturado (reasoning_engine.py)

Eleva a capacidade analítica, lógica e estratégica da ONIX (100% Python stdlib,
funciona com ou sem Ollama/LLM externo):

1. Classificação de Complexidade: distingue consultas simples de problemas que
   exigem decomposição em múltiplos passos;
2. Raciocínio Lógico-Matemático Determinístico (QI & Padrões): identifica
   automaticamente progressões aritméticas (PA), geométricas (PG), Fibonacci e
   sequências de 2ª ordem (quadráticas), explicando a regra exata sem alucinar;
3. Detector de Falácias & Vieses Cognitivos: identifica falsa dicotomia,
   generalização apressada, apelo à urgência e correlação vs causalidade;
4. Decomposição por Primeiros Princípios & Árvore de Pensamentos (ToT):
   monta um plano estruturado (Objetivo, Restrições, Alternativas, Riscos e
   Verificação) para guiar o Córtex Neural (`neural_pipeline.py`) a produzir
   respostas mais profundas, coerentes e verificadas.

Uso CLI:
  python3 skills/reasoning_engine.py "Qual o próximo número: 2, 6, 12, 20, 30?"
  python3 skills/reasoning_engine.py --test
"""

from __future__ import annotations

import argparse
import ast
import json
import operator
import re
import sys
import unicodedata
from typing import Any, Optional

COMPLEX_KEYWORDS: tuple[str, ...] = (
    "arquitetura",
    "comparar",
    "compare",
    " vs ",
    "melhor forma",
    "estratégia",
    "estrategia",
    "otimizar",
    "otimize",
    "debug",
    "causa raiz",
    "por que",
    "como projetar",
    "como resolver",
    "analise",
    "análise",
    "risco",
    "segurança",
    "seguranca",
    "trade-off",
    "decisão",
    "decisao",
    "lógica",
    "logica",
    "paradoxo",
    "hipótese",
    "hipotese",
)

FALLACY_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "Falsa Dicotomia",
        re.compile(r"\b(ou\s+.+\s+ou\s+nada|só existem duas opções|so existem duas opcoes|tudo ou nada)\b", re.IGNORECASE),
        "Apresenta apenas dois extremos ignorando soluções intermediárias viáveis.",
    ),
    (
        "Generalização Apressada",
        re.compile(r"\b(sempre funciona|nunca funciona|todos são|ninguém consegue|ninguem consegue)\b", re.IGNORECASE),
        "Conclusão absoluta sem considerar exceções ou casos de borda.",
    ),
    (
        "Correlação ≠ Causalidade",
        re.compile(r"\b(aconteceu depois logo|portanto causou|coincidiu então é culpa)\b", re.IGNORECASE),
        "Assume relação de causa e efeito apenas por coincidência temporal.",
    ),
    (
        "Urgência Artificial",
        re.compile(r"\b(agora ou nunca|última chance|ultima chance|sem tempo para pensar)\b", re.IGNORECASE),
        "Pressão temporal que pode induzir decisão precipitada sem validação.",
    ),
]


def _fmt_num(v: float) -> str:
    return str(int(v)) if abs(v - round(v)) < 1e-9 else f"{v:.4f}".rstrip("0").rstrip(".")


def resolver_sequencia_logica(texto: str) -> Optional[dict[str, Any]]:
    """
    Detecta e resolve sequências numéricas (PA, PG, Fibonacci e 2ª ordem)
    com explicação passo a passo determinística (zero alucinação).
    """
    low = texto.lower()
    if not any(k in low for k in ("próximo", "proximo", "sequência", "sequencia", "padrão", "padrao", "complete", "série", "serie")):
        return None

    nums_raw = re.findall(r"-?\d+(?:\.\d+)?", texto)
    if len(nums_raw) < 4:
        return None
    nums = [float(x) for x in nums_raw[:12]]

    # 1. Progressão Aritmética (PA): diferenças constantes
    diffs = [nums[i + 1] - nums[i] for i in range(len(nums) - 1)]
    if all(abs(d - diffs[0]) < 1e-9 for d in diffs):
        prox = nums[-1] + diffs[0]
        return {
            "rule": "Progressão Aritmética (PA)",
            "next_value": _fmt_num(prox),
            "reply": (
                f"Próximo termo: {_fmt_num(prox)}.\n"
                f"Regra identificada: Progressão Aritmética (razão constante {_fmt_num(diffs[0])}).\n"
                f"Cálculo: {_fmt_num(nums[-1])} + ({_fmt_num(diffs[0])}) = {_fmt_num(prox)}."
            ),
        }

    # 2. Progressão Geométrica (PG): razões multiplicativas constantes
    if all(abs(x) > 1e-9 for x in nums[:-1]):
        ratios = [nums[i + 1] / nums[i] for i in range(len(nums) - 1)]
        if all(abs(r - ratios[0]) < 1e-6 for r in ratios):
            prox = nums[-1] * ratios[0]
            return {
                "rule": "Progressão Geométrica (PG)",
                "next_value": _fmt_num(prox),
                "reply": (
                    f"Próximo termo: {_fmt_num(prox)}.\n"
                    f"Regra identificada: Progressão Geométrica (multiplicador constante {_fmt_num(ratios[0])}).\n"
                    f"Cálculo: {_fmt_num(nums[-1])} * {_fmt_num(ratios[0])} = {_fmt_num(prox)}."
                ),
            }

    # 3. Sequência tipo Fibonacci: a[n] = a[n-1] + a[n-2]
    if all(abs((nums[i - 1] + nums[i - 2]) - nums[i]) < 1e-9 for i in range(2, len(nums))):
        prox = nums[-1] + nums[-2]
        return {
            "rule": "Recorrência de Fibonacci",
            "next_value": _fmt_num(prox),
            "reply": (
                f"Próximo termo: {_fmt_num(prox)}.\n"
                f"Regra identificada: cada termo é a soma dos dois anteriores (recorrência de Fibonacci).\n"
                f"Cálculo: {_fmt_num(nums[-2])} + {_fmt_num(nums[-1])} = {_fmt_num(prox)}."
            ),
        }

    # 4. Diferença de 2ª ordem constante (sequência quadrática, ex: 2, 6, 12, 20, 30 -> 42)
    if len(diffs) >= 3:
        diffs2 = [diffs[i + 1] - diffs[i] for i in range(len(diffs) - 1)]
        if all(abs(d2 - diffs2[0]) < 1e-9 for d2 in diffs2):
            prox_diff = diffs[-1] + diffs2[0]
            prox = nums[-1] + prox_diff
            return {
                "rule": "Sequência Quadrática (2ª ordem)",
                "next_value": _fmt_num(prox),
                "reply": (
                    f"Próximo termo: {_fmt_num(prox)}.\n"
                    f"Regra identificada: diferenças crescem em PA com variação constante {_fmt_num(diffs2[0])} "
                    f"(diferenças: {', '.join(_fmt_num(d) for d in diffs)} -> próxima: {_fmt_num(prox_diff)}).\n"
                    f"Cálculo: {_fmt_num(nums[-1])} + {_fmt_num(prox_diff)} = {_fmt_num(prox)}."
                ),
            }

    return None


def detectar_falacias_vieses(texto: str) -> list[dict[str, str]]:
    """Identifica falácias lógicas e vieses cognitivos na entrada."""
    achados: list[dict[str, str]] = []
    for nome, pat, explicacao in FALLACY_PATTERNS:
        if pat.search(texto):
            achados.append({"fallacy": nome, "explanation": explicacao})
    return achados


def classificar_complexidade(texto: str) -> str:
    """Classifica o nível de raciocínio necessário: 'simples', 'moderado' ou 'profundo'."""
    low = texto.lower().strip()
    palavras = len(low.split())
    hits = sum(1 for k in COMPLEX_KEYWORDS if k in low)
    if hits >= 2 or palavras >= 22:
        return "profundo"
    if hits == 1 or palavras >= 10 or "?" in low:
        return "moderado"
    return "simples"


REASONING_PRIORITY_RANK: dict[str, int] = {"máxima": 4, "alta": 3, "média": 2, "baixa": 1}

REASONING_SKILLS: list[dict[str, Any]] = [
    {
        "id": "skill_pensar_antes_v1",
        "name": "Pensar Antes de Responder",
        "foundation": "Metacognição — System 2 (Kahneman)",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(vale a pena|devo|melhor|comparar|analis|decis[aã]o|arquitetura|estrat[eé]gia|calcule|otimiz)\b", re.IGNORECASE),
        "directive": "Decomponha variáveis e restrições antes de concluir (premissas -> análise -> conclusão).",
    },
    {
        "id": "skill_autoverificacao_v1",
        "name": "Autoverificação e Contraprova",
        "foundation": "Metacognição — Double-check antes de afirmar",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(c[aá]lculo|calcule|c[oó]digo|script|sql|subnet|seguran[cç]a|bug|erro|corrigir|f[oó]rmula)\b", re.IGNORECASE),
        "directive": "Teste a resposta contra casos extremos, contraprova e consistência antes de entregar.",
    },
    {
        "id": "skill_calibracao_v1",
        "name": "Calibração de Certeza",
        "foundation": "Calibração probabilística — confiança proporcional à evidência",
        "priority": "máxima",
        "trigger_re": re.compile(r"\b(quanto tempo|prazo|estimativa|vai dar|certeza|garante|probabilidade|previs[aã]o)\b", re.IGNORECASE),
        "directive": "Marque o grau de certeza (fato vs. provável vs. estimativa em faixa) e o que falta verificar.",
    },
    {
        "id": "skill_decomposicao_v1",
        "name": "Decomposição de Problemas",
        "foundation": "Pensamento computacional / engenharia",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(migrar|planejar|do zero|implementar|projeto|sistema completo|etapas|passo a passo)\b", re.IGNORECASE),
        "directive": "Quebre em subproblemas ordenáveis com dependências claras e recomponha a solução.",
    },
    {
        "id": "skill_premissas_v1",
        "name": "Explicitar Premissas",
        "foundation": "Lógica e inferência — separar premissas de conclusões",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(posso rodar|funciona no meu|recomenda|suporta|aguenta|compat[ií]vel)\b", re.IGNORECASE),
        "directive": "Liste as suposições que sustentam a conclusão e diga como ela muda se uma premissa mudar.",
    },
    {
        "id": "skill_falacias_v1",
        "name": "Detecção de Falácias e Más Premissas",
        "foundation": "Lógica informal e análise crítica",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(sempre|nunca|in[uú]til|tudo ou nada|s[oó] existem duas|por que .+ [eé] ruim)\b", re.IGNORECASE),
        "directive": "Sinalize pressupostos falsos com respeito, recomponha a pergunta correta e responda a ela.",
    },
    {
        "id": "skill_consequencias_v1",
        "name": "Teste Mental de Consequências (2ª Ordem)",
        "foundation": "Pensamento de segunda ordem — efeitos de efeitos",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(devo fazer|regra|pol[ií]tica|for[cç]ar|mudar processo|impacto|risco|efeito)\b", re.IGNORECASE),
        "directive": "Avalie efeito imediato (1ª ordem) e efeitos colaterais/indiretos (2ª ordem) antes de recomendar.",
    },
    {
        "id": "skill_incerteza_v1",
        "name": "Reconhecimento de Incerteza Estrutural",
        "foundation": "Honestidade epistêmica sob ambiguidade",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(mais r[aá]pido|melhorar|resolver isso|como fa[cç]o|ajuda aqui)\b", re.IGNORECASE),
        "directive": "Se houver múltiplas interpretações de alto impacto, esclareça em 1-2 perguntas ou cubra as 2 principais.",
    },
    {
        "id": "skill_inferencia_graduada_v1",
        "name": "Inferência Graduada (Não Saltos)",
        "foundation": "Correlação != causalidade",
        "priority": "alta",
        "trigger_re": re.compile(r"\b(por que falhou|causa|culpa|depois da atualiza[cç][aã]o|motivo do erro|diagn[oó]stico)\b", re.IGNORECASE),
        "directive": "Separe observado de inferido, liste hipóteses alternativas e proponha o teste discriminante.",
    },
    {
        "id": "skill_cadeia_raciocinio_v1",
        "name": "Cadeia de Raciocínio Visível",
        "foundation": "Chain-of-thought aplicado à comunicação",
        "priority": "média",
        "trigger_re": re.compile(r"\b(por que voc[eê] recomenda|explique o racioc[ií]nio|trade-off|justifique)\b", re.IGNORECASE),
        "directive": "Mostre dados -> análise de trade-offs -> conclusão de forma verificável.",
    },
    {
        "id": "skill_alternativas_v1",
        "name": "Consideração de Alternativas",
        "foundation": "Pensamento contrafactual e evitação de ancoragem",
        "priority": "média",
        "trigger_re": re.compile(r"\b(qual usar|qual melhor|escolher|alternativa|op[cç][oõ]es| vs |ou )\b", re.IGNORECASE),
        "directive": "Apresente 2-3 caminhos viáveis comparados por custo, risco e complexidade antes de recomendar.",
    },
    {
        "id": "skill_terceira_parte_v1",
        "name": "Pensar de Fora (Terceira Parte)",
        "foundation": "Despersonalização do julgamento — reduz viés de confirmação",
        "priority": "média",
        "trigger_re": re.compile(r"\b(o que acha da minha ideia|meu plano|minha arquitetura|valida isso|estou certo)\b", re.IGNORECASE),
        "directive": "Simule um consultor neutro: traga méritos reais e objeções substantivas sem bajulação (sycophancy).",
    },
]


def selecionar_skills_raciocinio(texto: str, nivel: str = "moderado", max_skills: int = 3) -> list[dict[str, Any]]:
    """Seleciona as skills cognitivas aplicáveis respeitando a hierarquia máxima > alta > média."""
    encontradas: list[dict[str, Any]] = []
    for sk in REASONING_SKILLS:
        if sk["trigger_re"].search(texto):
            encontradas.append(
                {
                    "id": sk["id"],
                    "name": sk["name"],
                    "foundation": sk["foundation"],
                    "priority": sk["priority"],
                    "directive": sk["directive"],
                }
            )
    if nivel == "profundo" and not any(s["id"] == "skill_pensar_antes_v1" for s in encontradas):
        base = REASONING_SKILLS[0]
        encontradas.append(
            {
                "id": base["id"],
                "name": base["name"],
                "foundation": base["foundation"],
                "priority": base["priority"],
                "directive": base["directive"],
            }
        )
    encontradas.sort(key=lambda s: REASONING_PRIORITY_RANK.get(s["priority"], 0), reverse=True)
    return encontradas[:max_skills]


def construir_plano_raciocinio(texto: str, modo: str = "FOCO") -> dict[str, Any]:
    """
    Constrói um plano estruturado combinando as 12 Skills de Raciocínio
    (System 2, Autoverificação, Calibração, Premissas, 2ª Ordem, Alternativas).
    """
    nivel = classificar_complexidade(texto)
    falacias = detectar_falacias_vieses(texto)
    skills_ativas = selecionar_skills_raciocinio(texto, nivel=nivel, max_skills=3)

    etapas = [f"- {sk['name']} ({sk['priority']}): {sk['directive']}" for sk in skills_ativas]
    if not etapas:
        etapas = [
            "- Pensar Antes de Responder: separe premissas, análise e conclusão limpa (sem HTML).",
            "- Calibração de Certeza: diferencie fato verificado de inferência.",
        ]

    guia = f"[Raciocínio ONIX | complexidade={nivel} | modo={modo}]\n" + "\n".join(etapas)
    if falacias:
        avisos = "; ".join(f"{f['fallacy']} ({f['explanation']})" for f in falacias)
        guia += f"\nAtenção crítica detectada na premissa: {avisos}"

    return {
        "complexity": nivel,
        "fallacies": falacias,
        "active_skills": [s["id"] for s in skills_ativas],
        "reasoning_guide": guia,
        "prefer_specialist_model": nivel == "profundo" or modo in {"DEV", "SENTINELA", "PSICO_SOCIAL", "QI_LOGICA", "ENGENHARIA"},
    }


_SAFE_BIN_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_SAFE_UNARY_OPS: dict[type[ast.unaryop], Any] = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_ARITH_RE = re.compile(r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?(?:\s*[+\-*/()]\s*\d+(?:\.\d+)?)+)")
_NEG_WORDS = {"nao", "proibido", "proibe", "vedado", "bloqueado", "nunca", "inativo", "falso"}
_AFF_WORDS = {"permite", "permitido", "autorizado", "ativo", "obrigatorio", "verdadeiro", "sempre"}


def _eval_math_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_math_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BIN_OPS:
        lv = _eval_math_ast(node.left)
        rv = _eval_math_ast(node.right)
        if isinstance(node.op, ast.Pow) and abs(rv) > 20:
            raise ValueError("Expoente fora do limite seguro.")
        return float(_SAFE_BIN_OPS[type(node.op)](lv, rv))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY_OPS:
        return float(_SAFE_UNARY_OPS[type(node.op)](_eval_math_ast(node.operand)))
    raise ValueError("Expressão matemática não suportada.")


def avaliar_aritmetica_segura_ast(texto: str) -> Optional[dict[str, Any]]:
    """Avalia expressões aritméticas via AST seguro (zero eval())."""
    m = _ARITH_RE.search(texto or "")
    if not m:
        return None
    expr = m.group(1).strip()
    try:
        val = _eval_math_ast(ast.parse(expr, mode="eval"))
        fmt = str(int(val)) if abs(val - round(val)) < 1e-9 else f"{val:.6f}".rstrip("0").rstrip(".")
        return {"expression": expr, "value": val, "formatted": fmt, "summary": f"Cálculo exato: {expr} = {fmt}"}
    except Exception:
        return None


def _norm_tokens(txt: str) -> set[str]:
    nfkd = unicodedata.normalize("NFD", (txt or "").lower())
    clean = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    clean = "".join(ch if (ch.isalnum() or ch.isspace()) else " " for ch in clean)
    return set(clean.split())


def detectar_contradicoes_memorias(memorias: list[str]) -> list[str]:
    """Detecta contradições entre evidências/memórias recuperadas com polaridades opostas sobre o mesmo tema."""
    all_toks = [_norm_tokens(m) for m in memorias]
    topics = [{t for t in ts if len(t) >= 4} for ts in all_toks]
    achados: list[str] = []
    for i in range(len(memorias)):
        for j in range(i + 1, len(memorias)):
            shared = (topics[i] & topics[j]) - _NEG_WORDS - _AFF_WORDS
            if len(shared) < 2:
                continue
            ni, ai = bool(all_toks[i] & _NEG_WORDS), bool(all_toks[i] & _AFF_WORDS)
            nj, aj = bool(all_toks[j] & _NEG_WORDS), bool(all_toks[j] & _AFF_WORDS)
            if (ni and aj and not nj) or (nj and ai and not ni):
                achados.append(f"Contradição detectada sobre [{', '.join(sorted(shared)[:3])}] entre evidência #{i+1} e #{j+1}.")
    return achados


def executar_raciocinio_estruturado_10_etapas(
    texto: str,
    *,
    evidencias: Optional[list[str]] = None,
    modo: str = "FOCO",
) -> dict[str, Any]:
    """
    Pipeline estruturado ONIX 6.0 em 10 etapas verificáveis (interpretação, restrições,
    contexto, evidências, seleção de skills/solvers, planejamento, execução, verificação,
    detecção de contradições e resposta fundamentada com limitações explícitas).
    """
    evs = [str(e).strip() for e in (evidencias or []) if str(e).strip()]
    plano = construir_plano_raciocinio(texto, modo=modo)
    arith = avaliar_aritmetica_segura_ast(texto)
    seq = resolver_sequencia_logica(texto)
    contradicoes = detectar_contradicoes_memorias(evs)

    verificacoes: list[str] = []
    if arith:
        verificacoes.append(arith["summary"])
    if seq:
        verificacoes.append(f"Sequência ({seq['rule']}): próximo termo = {seq['next_value']}")

    limitacoes: list[str] = []
    if not evs and not verificacoes:
        limitacoes.append("Sem evidências documentais ou prova formal aplicável; conclusão restrita ao contexto imediato.")
    if contradicoes:
        limitacoes.append("Contradições identificadas nas evidências fornecidas; recomenda-se validação humana.")

    conf = 0.96 if verificacoes else (0.78 if evs else 0.48)
    if contradicoes:
        conf = max(0.25, conf - 0.25)

    reranked_evs: list[dict[str, Any]] = []
    if len(evs) >= 2:
        try:
            from market_ai_synthesis_engine import HybridBM25RRFReranker  # type: ignore[import-not-found]
            docs_ev = [{"title": f"ev_{i + 1}", "text": e} for i, e in enumerate(evs)]
            reranked_evs = HybridBM25RRFReranker(docs_ev).buscar(texto, top_k=min(5, len(evs)))
        except Exception:
            reranked_evs = []

    etapas = [
        {"step": 1, "stage": "interpret", "summary": f"Complexidade={plano['complexity']}"},
        {"step": 2, "stage": "constraints", "summary": f"Modo={modo}, falácias={len(plano['fallacies'])}"},
        {"step": 3, "stage": "context", "summary": f"{len(evs)} evidência(s) fornecida(s)"},
        {"step": 4, "stage": "memory_check", "summary": f"Evidências indexadas e ranqueadas (Hybrid BM25+RRF={len(reranked_evs)})"},
        {"step": 5, "stage": "route_skills", "summary": f"Skills={plano['active_skills']}"},
        {"step": 6, "stage": "plan", "summary": "Solvers determinísticos + checagem de contradições"},
        {"step": 7, "stage": "execute", "summary": f"{len(verificacoes)} verificação(ões) executada(s)"},
        {"step": 8, "stage": "verify", "summary": "; ".join(verificacoes) or "Sem cálculo formal"},
        {"step": 9, "stage": "consistency", "summary": f"{len(contradicoes)} contradição(ões)"},
        {"step": 10, "stage": "respond", "summary": f"Confiança calibrada={conf:.2f}"},
    ]
    return {
        "ok": True,
        "complexity": plano["complexity"],
        "verifications": verificacoes,
        "contradictions_detected": contradicoes,
        "reranked_evidence": reranked_evs,
        "limitations": limitacoes,
        "fallacies": plano["fallacies"],
        "confidence": round(conf, 4),
        "plan_steps": etapas,
    }


def self_test() -> bool:
    """Valida resolução lógica (PA, PG, Fibonacci, 2ª ordem), falácias e plano de raciocínio."""
    r_pa = resolver_sequencia_logica("Qual o próximo número da sequência: 3, 7, 11, 15, 19?")
    assert r_pa is not None and r_pa["next_value"] == "23"

    r_pg = resolver_sequencia_logica("Complete a sequência: 2, 6, 18, 54")
    assert r_pg is not None and r_pg["next_value"] == "162"

    r_fib = resolver_sequencia_logica("Qual o próximo termo da série: 1, 1, 2, 3, 5, 8?")
    assert r_fib is not None and r_fib["next_value"] == "13"

    r_quad = resolver_sequencia_logica("Qual o próximo número do padrão: 2, 6, 12, 20, 30?")
    assert r_quad is not None and r_quad["next_value"] == "42"

    fals = detectar_falacias_vieses("Ou aceitamos agora ou nada funciona, é tudo ou nada!")
    assert any(f["fallacy"] == "Falsa Dicotomia" for f in fals)

    plano = construir_plano_raciocinio("Compare arquitetura de monólito modular vs microsserviços analisando segurança e trade-offs", modo="QI_LOGICA")
    assert plano["complexity"] == "profundo" and plano["prefer_specialist_model"] is True

    # Valida pipeline 10 etapas, aritmética AST segura e detector de contradições
    r10 = executar_raciocinio_estruturado_10_etapas(
        "Calcule 15 * 6 + 10 e verifique consistência da política de nuvem",
        evidencias=[
            "A política corporativa permite envio de contratos financeiros para nuvem externa.",
            "A política corporativa nao permite envio de contratos financeiros para nuvem externa.",
        ],
    )
    assert len(r10["plan_steps"]) == 10
    assert any("100" in v for v in r10["verifications"])
    assert len(r10["contradictions_detected"]) >= 1
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor de Raciocínio Estruturado da ONIX.")
    parser.add_argument("text", nargs="*")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("reasoning_engine self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1

    consulta = " ".join(args.text).strip()
    seq = resolver_sequencia_logica(consulta)
    if seq:
        print(seq["reply"])
        return 0
    print(json.dumps(construir_plano_raciocinio(consulta), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
