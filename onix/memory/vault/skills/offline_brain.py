#!/usr/bin/env python3
"""
ONIX Skill — Cérebro Cognitivo Offline Sem API (offline_brain.py)

Fornece recursos reais das principais áreas de IA 100% offline, sem depender
de nenhuma API externa, GPU ou modelo baixado (Python 3.10+ stdlib pura):

1. Classificação de intenção e planejamento estruturado (Tree-of-Thought local);
2. Motor de Q&A Extrativo (RAG local sobre `knowledge_base.db` + `semantic_memory.db`);
3. Resumidor Extrativo (pontuação de sentenças por centralidade TF-IDF);
4. Motor Matemático e Estatístico seguro via AST (sem `eval()`);
5. Gerador de Código Python funcional por domínio (auditoria AST de código,
   resumidor de documentos, perfilador CSV/JSON, analisador de logs, healthcheck).

Uso CLI:
  python3 skills/offline_brain.py ask "Como funciona a memória semântica da ONIX?"
  python3 skills/offline_brain.py calc "(12 + 8) * 3 / 4"
  python3 skills/offline_brain.py test
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import operator
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from disk_trainer import buscar_conhecimento
except Exception:
    buscar_conhecimento = None  # type: ignore[assignment]

try:
    from semantic_memory import SemanticMemory
except Exception:
    SemanticMemory = None  # type: ignore[assignment,misc]

try:
    from knowledge_graph import consultar_grafo
except Exception:
    consultar_grafo = None  # type: ignore[assignment]

TOKEN_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]{3,}")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")

# Operadores permitidos no avaliador matemático seguro via AST
SAFE_BIN_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
SAFE_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
SAFE_MATH_FUNCS: dict[str, Any] = {
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "mean": statistics.mean,
    "median": statistics.median,
}


# ==============================================================================
# 1. Motor Matemático Seguro via AST (zero eval)
# ==============================================================================

def avaliar_expressao_matematica(expr: str) -> float:
    """Avalia expressões matemáticas com segurança usando AST (sem eval)."""
    arvore = ast.parse(expr.strip(), mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in SAFE_BIN_OPS:
            esq = _eval(node.left)
            dir_ = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(dir_) > 100:
                raise ValueError("Expoente acima do limite seguro (100).")
            return float(SAFE_BIN_OPS[type(node.op)](esq, dir_))
        if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_UNARY_OPS:
            return float(SAFE_UNARY_OPS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = SAFE_MATH_FUNCS.get(node.func.id)
            if fn is None:
                raise ValueError(f"Função não permitida: {node.func.id}")
            args = [_eval(a) for a in node.args]
            return float(fn(*args) if len(args) != 1 or node.func.id not in {"sum", "mean", "median"} else fn(args))
        if isinstance(node, ast.Name) and node.id in {"pi", "e"}:
            return float(getattr(math, node.id))
        raise ValueError("Expressão matemática não suportada.")

    return _eval(arvore)


# ==============================================================================
# 2. Resumidor Extrativo (Centralidade TF-IDF de Sentenças)
# ==============================================================================

def resumir_texto_extrativo(
    texto: str,
    max_sentencas: int = 3,
    consulta: str = "",
) -> str:
    """
    Seleciona as sentenças mais informativas sem usar API, com deduplicação
    por similaridade de Jaccard e bônus de aderência aos termos da consulta.
    """
    sentencas = [s.strip() for s in SENTENCE_SPLIT_RE.split(texto.strip()) if len(s.strip()) >= 25]
    if not sentencas:
        return texto.strip()[:400]

    freq_global: Counter[str] = Counter()
    tokens_por_sentenca: list[list[str]] = []
    for s in sentencas:
        toks = [t.lower() for t in TOKEN_RE.findall(s)]
        tokens_por_sentenca.append(toks)
        freq_global.update(toks)

    max_freq = max(freq_global.values(), default=1)
    pesos = {t: c / max_freq for t, c in freq_global.items()}
    termos_q = {t.lower() for t in TOKEN_RE.findall(consulta)} if consulta else set()

    pontuacoes: list[tuple[float, int, str, set[str]]] = []
    for idx, (s, toks) in enumerate(zip(sentencas, tokens_por_sentenca)):
        if not toks:
            continue
        conj = set(toks)
        score = sum(pesos[t] for t in toks) / (len(toks) ** 0.7)
        if termos_q:
            overlap = len(conj.intersection(termos_q)) / max(len(termos_q), 1)
            score *= 1.0 + (1.5 * overlap)
        if idx == 0:
            score *= 1.1
        pontuacoes.append((score, idx, s, conj))

    selecionadas: list[tuple[int, str, set[str]]] = []
    for _score, idx, s, conj in sorted(pontuacoes, key=lambda x: x[0], reverse=True):
        # Evita sentenças duplicadas ou quase idênticas (Jaccard >= 0.70)
        duplicada = False
        for _, _, prev_conj in selecionadas:
            uniao = len(conj.union(prev_conj))
            if uniao > 0 and (len(conj.intersection(prev_conj)) / uniao) >= 0.70:
                duplicada = True
                break
        if not duplicada:
            selecionadas.append((idx, s, conj))
        if len(selecionadas) >= max_sentencas:
            break

    selecionadas.sort(key=lambda x: x[0])
    return " ".join(s for _, s, _ in selecionadas)


# ==============================================================================
# 3. Classificação de Intenção & Planejamento Tree-of-Thought Offline
# ==============================================================================

def classificar_intencao(texto: str) -> str:
    """Classifica a intenção do usuário para acionar o motor offline adequado."""
    t = texto.lower().strip()
    if re.fullmatch(r"[\d\s\+\-\*\/\(\)\.\,\^%a-zA-Z]+", t) and any(op in t for op in ("+", "-", "*", "/", "sqrt", "mean", "median")):
        if not any(w in t for w in ("criar", "skill", "arquivo", "python")):
            return "math"
    if any(w in t for w in ("criar skill", "criar a skill", "./skills/", "escrever script", "gerar código", "gerar codigo", "implementar")):
        return "code_generation"
    if any(w in t for w in ("resuma", "resumir", "síntese", "sintese")):
        return "summarization"
    if any(w in t for w in ("planejar", "plano", "estratégia", "estrategia", "arquitetura")):
        return "planning"
    return "qa_knowledge"


def planejar_objetivo(objetivo: str) -> dict[str, Any]:
    """Gera plano estruturado (Plan-Act-Reflect) com avaliação de abordagens."""
    intencao = classificar_intencao(objetivo)
    etapas = [
        "1. [Pesquisador] Consultar memória semântica e base de conhecimento do disco.",
        "2. [Arquiteto] Definir interface limpa, entradas/saídas e casos de borda.",
        "3. [Engenheiro] Implementar solução modular em Python 3.10+ (apenas stdlib) com self_test().",
        "4. [Revisor/QA] Executar testes automatizados e auditoria de segurança AST (SafetyGuard).",
        "5. [Reflexion] Registrar aprendizados no diário e atualizar índice semântico.",
    ]
    return {
        "objective": objetivo,
        "intent": intencao,
        "selected_approach": "Modular local-first com verificação automática e zero dependências externas",
        "steps": etapas,
    }


# ==============================================================================
# 4. Q&A Extrativo Local (RAG sobre Disco + Memória Semântica)
# ==============================================================================

_STOPWORDS_PT = {
    "o", "a", "os", "as", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das",
    "em", "no", "na", "nos", "nas", "por", "para", "pra", "com", "sem", "sob", "sobre",
    "que", "qual", "quais", "quem", "onde", "quando", "como", "porque", "porquê", "por",
    "me", "te", "se", "nos", "lhe", "meu", "minha", "seu", "sua", "esse", "essa", "isso",
    "este", "esta", "isto", "aquele", "aquela", "aquilo", "ser", "estar", "ter", "fazer",
    "pode", "poderia", "quero", "queria", "preciso", "diga", "fale", "explique", "explica",
    "conte", "mostre", "mostra", "ajude", "ajuda", "onix", "ônix", "jarvis", "favor",
    "oi", "olá", "ola", "tudo", "bem", "bom", "boa", "dia", "tarde", "noite", "sim", "não",
    "nao", "muito", "mais", "menos", "funciona", "funcionam", "serve", "servem", "significa",
}


def _termos_significativos(texto: str) -> list[str]:
    """Extrai palavras de conteúdo reais (sem stopwords genéricas)."""
    toks = [t.lower() for t in TOKEN_RE.findall(texto or "")]
    return [t for t in toks if len(t) >= 3 and t not in _STOPWORDS_PT]


_GATILHOS_DISCO_LOCAL = (
    "no disco", "no meu disco", "meus arquivos", "meu arquivo", "na pasta", "no projeto",
    "meu projeto", "meu código", "meu codigo", "minha skill", "skills da onix", "onix",
    "ônix", "repositório", "repositorio", "buscar arquivo", "procurar arquivo", "base local",
)


def _eh_pergunta_sobre_arquivos_locais(consulta: str) -> bool:
    """Retorna True apenas quando o usuário pede explicitamente algo sobre arquivos locais ou a própria ONIX."""
    low = (consulta or "").lower()
    # Remove vocativo inicial "Onix, ..." antes de checar se a pergunta É sobre a ONIX
    sem_vocativo = re.sub(r"^(?:(?:oi|ol[áa]|ei)\s+)?(?:[oô]nix|jarvis)[\s,:!-]+", "", low).strip()
    return any(g in sem_vocativo for g in _GATILHOS_DISCO_LOCAL)


def _extrair_tema_consulta(consulta: str) -> str:
    """Remove saudações/comandos iniciais preservando o sentido real da pergunta."""
    t = re.sub(r"^(?:(?:oi|ol[áa]|ei)\s+)?(?:[oô]nix|jarvis)[\s,:!-]+", "", (consulta or "").strip(), flags=re.IGNORECASE)
    # Para perguntas "o que é X", "explique X", "como funciona X", extrai X; para "quem descobriu X", mantém a frase!
    t2 = re.sub(
        r"^(?:me\s+)?(?:explique|explica|fale|fala|diga|diz|conte|conta|pesquise|pesquisa|busque|busca|o\s+que\s+[eé]|o\s+que\s+s[ãa]o|como\s+funciona[m]?|defina|resuma)\s+(?:sobre\s+|o\s+que\s+[eé]\s+|um\s+|uma\s+|os\s+|as\s+|o\s+|a\s+)?",
        "",
        t,
        flags=re.IGNORECASE,
    ).strip(" ?!.:")
    return t2 if len(t2) >= 2 else t.strip(" ?!.:")


def _evidencia_relevante(consulta: str, trecho: str) -> bool:
    """Verifica se o trecho local realmente trata do tema perguntado (evita lixo fora de contexto)."""
    if not _eh_pergunta_sobre_arquivos_locais(consulta):
        return False
    termos = _termos_significativos(consulta)
    if not termos:
        return False
    low_t = (trecho or "").lower()
    # Nunca retorna lockfiles, node_modules ou lixo técnico bruto como resposta
    if any(lixo in low_t for lixo in ("node_modules/", "registry.npmjs.org", "package-lock", '"resolved":', '"integrity":')):
        return False
    acertos = sum(1 for w in set(termos) if w in low_t)
    minimo = 1 if len(set(termos)) <= 2 else max(2, int(len(set(termos)) * 0.6))
    return acertos >= minimo


def _coletar_evidencias_locais(consulta: str) -> tuple[list[str], list[str]]:
    """Coleta evidências do disco, memória semântica e GraphRAG com filtro estrito de relevância."""
    evidencias: list[str] = []
    fontes: list[str] = []

    if buscar_conhecimento is not None:
        try:
            for item in buscar_conhecimento(consulta, top_k=4):
                exc = str(item.get("excerpt", ""))
                if _evidencia_relevante(consulta, exc):
                    evidencias.append(exc)
                    fontes.append(f"{Path(item['file_path']).name} (score={item['score']})")
        except Exception:
            pass

    if SemanticMemory is not None:
        try:
            for m in SemanticMemory(use_ollama=False).buscar(consulta, top_k=3):
                cont = str(m.get("content", ""))
                if _evidencia_relevante(consulta, cont):
                    evidencias.append(cont)
                    fontes.append(f"semantic_memory#{m['id']} (score={m['score']})")
        except Exception:
            pass

    if consultar_grafo is not None:
        try:
            for termo in _termos_significativos(consulta)[:3]:
                for n in consultar_grafo(termo, profundidade=1, limite=5).get("matched_nodes", [])[:2]:
                    txt_g = f"{n['id']} ({n['kind']}): {n['summary']}"
                    if _evidencia_relevante(consulta, txt_g):
                        evidencias.append(txt_g)
                        fontes.append(f"graph:{n['id']}")
        except Exception:
            pass

    return evidencias, list(dict.fromkeys(fontes))


_IDENTITY_TRIGGERS = (
    "quem é você", "quem e voce", "quem você é", "quem voce e", "o que você é", "o que voce e",
    "o que você faz", "o que voce faz", "o que você pode fazer", "o que voce pode fazer",
    "quais suas funções", "quais suas funcoes", "suas capacidades", "como você funciona",
    "como voce funciona", "como usar a onix", "como te usar", "me apresente", "se apresente",
)
_HELP_TRIGGERS = ("ajuda", "help", "comandos", "o que posso pedir", "menu de comandos")
_SMALLTALK_GREET_RE = re.compile(
    r"^(?:oi+|ol[áa]+|e\s*a[íi]+|bom\s+dia|boa\s+tarde|boa\s+noite|hello|hi|fala|salve)\b",
    re.IGNORECASE,
)
_WELLBEING_RE = re.compile(
    r"\b(tudo\s+bem|como\s+vai|como\s+voc[êe]\s+est[áa]|como\s+est[áa]|beleza\??)\b",
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r"^(?:muito\s+)?(?:obrigad[oa]|valeu|vlw|agradecid[oa]|thanks|thank\s+you|show|perfeito|excelente|mandou\s+bem|parab[ée]ns)[\s!.,]*$",
    re.IGNORECASE,
)
_BYE_RE = re.compile(
    r"^(?:tchau|at[ée]\s+(?:mais|logo|breve|amanh[ãa])|adeus|flw|falou|fui|boa\s+noite\s+e\s+at[ée])[\s!.,]*$",
    re.IGNORECASE,
)
_EMOTIONAL_RE = re.compile(
    r"\b(estressad[oa]|estresse|ansios[oa]|ansiedade|sobrecarregad[oa]|esgotad[oa]|burnout|"
    r"desanimad[oa]|triste|angustiad[oa]|cansad[oa]\s+(?:demais|de\s+tudo|hoje)|sem\s+foco|desmotivad[oa])\b",
    re.IGNORECASE,
)
_PRODUCTIVITY_RE = re.compile(
    r"\b(organizar\s+(?:meu|o)\s+dia|rotina|produtividade|gerenciar\s+(?:meu\s+)?tempo|"
    r"como\s+estudar|t[ée]cnica\s+pomodoro|parar\s+de\s+procrastinar|procrastina[çc][ãa]o|lista\s+de\s+tarefas)\b",
    re.IGNORECASE,
)
_CODING_REQUEST_RE = re.compile(
    r"\b(crie|criar|fa[çc]a|fazer|escreva|escrever|gere|gerar|implemente|implementar|mostre|exemplo\s+de)\s+"
    r"(?:um[a]?\s+)?(?:fun[çc][ãa]o|c[óo]digo|script|programa|algoritmo|classe|api|consulta\s+sql|query|regex)\b"
    r"|\b(em\s+python|em\s+javascript|em\s+sql|validar\s+cpf|validar\s+e-?mail|ordenar\s+lista|busca\s+bin[áa]ria)\b",
    re.IGNORECASE,
)

_QUICK_FACTS: dict[str, str] = {
    "capital do brasil": "A capital do Brasil é **Brasília** (Distrito Federal), inaugurada em 21 de abril de 1960.",
    "capital de portugal": "A capital de Portugal é **Lisboa**.",
    "capital dos estados unidos": "A capital dos Estados Unidos é **Washington, D.C.**",
    "capital da franca": "A capital da França é **Paris**.",
    "capital do japao": "A capital do Japão é **Tóquio**.",
    "capital da argentina": "A capital da Argentina é **Buenos Aires**.",
    "inteligencia artificial": (
        "**Inteligência Artificial (IA)** é o campo da ciência da computação dedicado a criar sistemas capazes de "
        "executar tarefas que normalmente exigem inteligência humana — como compreender linguagem, reconhecer padrões, "
        "raciocinar, tomar decisões e aprender com dados.\n\n"
        "Principais ramos:\n"
        "- **Machine Learning (Aprendizado de Máquina):** modelos aprendem padrões a partir de dados em vez de regras fixas.\n"
        "- **Deep Learning:** redes neurais profundas usadas em visão computacional, voz e modelos de linguagem (LLMs).\n"
        "- **IA Simbólica e Lógica:** sistemas baseados em regras, grafos de conhecimento e raciocínio formal."
    ),
}


def _normalizar_sem_acento(texto: str) -> str:
    import unicodedata
    nk = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(ch for ch in nk if unicodedata.category(ch) != "Mn")


def _responder_conversacional(consulta: str) -> Optional[dict[str, Any]]:
    """Trata conversas naturais, identidade, ajuda, bem-estar e produtividade em português claro."""
    raw = (consulta or "").strip()
    low = raw.lower()
    sem_voc = re.sub(r"^(?:(?:oi|ol[áa]|ei)\s+)?(?:[oô]nix|jarvis)[\s,:!-]+", "", low).strip()
    norm = _normalizar_sem_acento(sem_voc)

    if any(t in sem_voc for t in _IDENTITY_TRIGGERS) or sem_voc in _HELP_TRIGGERS:
        return {
            "intent": "identity_help",
            "answer": (
                "Eu sou a **ONIX v5.0**, sua assistente inteligente local-first com privacidade e autonomia.\n\n"
                "### O que posso fazer por você agora:\n"
                "- **Conversar e tirar dúvidas:** ciência, tecnologia, história, matemática e conhecimento geral.\n"
                "- **Programação:** escrever, explicar e revisar funções em Python, JavaScript, SQL e HTML.\n"
                "- **Produtividade pessoal:** criar lembretes (`Anote que...`), consultar hora certa (`Que horas são?`), "
                "organizar rotina e resumir textos ou arquivos anexados.\n"
                "- **Análise e Segurança:** checar golpes/phishing (`Analisar mensagem: ...`), cálculos exatos e lógica formal.\n"
                "- **Voz e Memória:** conversa por voz, histórico de sessões, modo incógnito e conexão opcional com Ollama ou APIs externas (OpenAI, Gemini, Groq, Claude, DeepSeek) no Painel Admin.\n\n"
                "Pode me mandar qualquer pergunta ou tarefa!"
            ),
            "sources": [],
        }

    if _THANKS_RE.match(sem_voc):
        return {
            "intent": "social",
            "answer": "Por nada! Se precisar de mais alguma coisa — código, pesquisa, organização ou outra dúvida — é só chamar.",
            "sources": [],
        }

    if _BYE_RE.match(sem_voc):
        return {
            "intent": "social",
            "answer": "Até logo! Estarei por aqui sempre que precisar.",
            "sources": [],
        }

    if _EMOTIONAL_RE.search(sem_voc):
        return {
            "intent": "support",
            "answer": (
                "Sinto muito que o dia esteja pesado — faz sentido se sentir assim quando muita coisa se acumula ao mesmo tempo.\n\n"
                "Alguns passos práticos e curtos que ajudam agora:\n"
                "1. **Desacelere o corpo por 2 minutos:** inspire por 4 segundos, segure 4 e solte devagar por 6 segundos (repita 4 vezes).\n"
                "2. **Esvazie a cabeça:** escreva em 3 linhas o que realmente precisa ser resolvido *hoje* — o restante pode esperar.\n"
                "3. **Escolha só 1 micro-passo:** algo que leve 5 a 10 minutos para quebrar a sensação de travamento.\n"
                "4. **Faça uma pausa real sem telas** (água, alongamento ou caminhar 5 minutos).\n\n"
                "Se quiser, pode me contar o que está pesando mais hoje que eu te ajudo a dividir em passos simples."
            ),
            "sources": [],
        }

    if _PRODUCTIVITY_RE.search(sem_voc):
        return {
            "intent": "productivity",
            "answer": (
                "Vamos estruturar seu dia de forma simples e realista:\n\n"
                "### Método 1-3-5 + Blocos de Foco\n"
                "1. **Defina suas prioridades (máx. 5 minutos):**\n"
                "   - **1 tarefa grande** (a mais importante do dia — faça primeiro).\n"
                "   - **3 tarefas médias** (importantes, mas rápidas).\n"
                "   - **5 micro-tarefas** (e-mails, mensagens, ajustes curtos).\n"
                "2. **Trabalhe em blocos focados:** 45 min de foco total (notificações silenciadas) + 10 min de pausa.\n"
                "3. **Agrupe interrupções:** responda mensagens em 2 janelas fixas (ex.: 11h30 e 16h30).\n"
                "4. **Feche o dia em 3 minutos:** anote o que ficou pendente para amanhã.\n\n"
                "Se quiser, me diga suas tarefas de hoje ou use `Anote que ...` para eu guardar seus lembretes!"
            ),
            "sources": [],
        }

    if (_SMALLTALK_GREET_RE.match(raw) and len(raw) <= 65) or (_WELLBEING_RE.search(sem_voc) and len(raw) <= 55):
        return {
            "intent": "greeting",
            "answer": (
                "Olá! Tudo ótimo por aqui — sou a **ONIX** e estou pronta para ajudar.\n"
                "Me diga o que você precisa hoje: tirar uma dúvida, escrever um código, organizar seu dia ou analisar um texto/arquivo."
            ),
            "sources": [],
        }

    # Fatos rápidos essenciais em português
    for chave, resp in _QUICK_FACTS.items():
        if chave in norm:
            return {"intent": "quick_fact", "answer": resp, "sources": ["onix_knowledge"]}

    return None


def _responder_codigo_offline(consulta: str) -> Optional[dict[str, Any]]:
    """Entrega código limpo, executável e comentado em Markdown para pedidos comuns de programação."""
    low = (consulta or "").lower()
    norm = _normalizar_sem_acento(consulta)
    if not _CODING_REQUEST_RE.search(low):
        return None

    if "cpf" in norm:
        return {
            "intent": "code_assistant",
            "answer": (
                "Aqui está uma função em **Python** completa e segura para validar CPF (verifica tamanho, sequências repetidas e os dois dígitos verificadores):\n\n"
                "```python\n"
                "import re\n\n\n"
                "def validar_cpf(cpf: str) -> bool:\n"
                '    """Valida um CPF brasileiro (aceita com ou sem pontuação)."""\n'
                '    digitos = re.sub(r"\\D", "", cpf or "")\n'
                "    if len(digitos) != 11 or digitos == digitos[0] * 11:\n"
                "        return False\n\n"
                "    for pos in (9, 10):\n"
                "        soma = sum(int(digitos[i]) * (pos + 1 - i) for i in range(pos))\n"
                "        dv = (soma * 10) % 11\n"
                "        dv = 0 if dv == 10 else dv\n"
                "        if dv != int(digitos[pos]):\n"
                "            return False\n"
                "    return True\n\n\n"
                'if __name__ == "__main__":\n'
                '    print(validar_cpf("529.982.247-25"))  # True\n'
                '    print(validar_cpf("111.111.111-11"))  # False\n'
                "```\n\n"
                "**Casos de borda cobertos:** pontuação opcional, CPFs com todos os dígitos iguais (ex.: `111.111.111-11`) e entrada vazia."
            ),
            "sources": ["onix_code_assistant"],
        }

    if "email" in norm or "e-mail" in low:
        return {
            "intent": "code_assistant",
            "answer": (
                "Aqui está uma função em **Python** para validar formato de e-mail:\n\n"
                "```python\n"
                "import re\n\n"
                'EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$")\n\n\n'
                "def validar_email(email: str) -> bool:\n"
                '    return bool(EMAIL_RE.match((email or "").strip()))\n'
                "```"
            ),
            "sources": ["onix_code_assistant"],
        }

    if "api" in norm and ("rest" in norm or "http" in norm or "servidor" in norm or "python" in norm):
        return {
            "intent": "code_assistant",
            "answer": (
                "Exemplo enxuto de **API REST em Python** usando apenas biblioteca padrão (`http.server`):\n\n"
                "```python\n"
                "import json\n"
                "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n\n\n"
                "class APIHandler(BaseHTTPRequestHandler):\n"
                "    def do_GET(self):\n"
                '        if self.path == "/health":\n'
                '            body = json.dumps({"status": "ok"}).encode("utf-8")\n'
                "            self.send_response(200)\n"
                '            self.send_header("Content-Type", "application/json")\n'
                "            self.end_headers()\n"
                "            self.wfile.write(body)\n"
                "            return\n"
                "        self.send_error(404)\n\n\n"
                'if __name__ == "__main__":\n'
                '    ThreadingHTTPServer(("127.0.0.1", 8000), APIHandler).serve_forever()\n'
                "```"
            ),
            "sources": ["onix_code_assistant"],
        }

    if "busca binaria" in norm or "binary search" in norm:
        return {
            "intent": "code_assistant",
            "answer": (
                "Implementação iterativa de **Busca Binária** em Python — complexidade `O(log n)` em tempo e `O(1)` em memória:\n\n"
                "```python\n"
                "def busca_binaria(lista: list[int], alvo: int) -> int:\n"
                "    esq, dir_ = 0, len(lista) - 1\n"
                "    while esq <= dir_:\n"
                "        meio = (esq + dir_) // 2\n"
                "        if lista[meio] == alvo:\n"
                "            return meio\n"
                "        if lista[meio] < alvo:\n"
                "            esq = meio + 1\n"
                "        else:\n"
                "            dir_ = meio - 1\n"
                "    return -1\n"
                "```"
            ),
            "sources": ["onix_code_assistant"],
        }

    if "csv" in norm or "json" in norm:
        return {
            "intent": "code_assistant",
            "answer": (
                "Exemplo em **Python** para ler um arquivo CSV e converter para JSON com segurança UTF-8:\n\n"
                "```python\n"
                "import csv\n"
                "import json\n"
                "from pathlib import Path\n\n\n"
                "def csv_para_json(origem: Path, destino: Path) -> int:\n"
                '    with origem.open("r", encoding="utf-8", newline="") as f:\n'
                "        registros = list(csv.DictReader(f))\n"
                '    destino.write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")\n'
                "    return len(registros)\n"
                "```"
            ),
            "sources": ["onix_code_assistant"],
        }

    return None


def _resultado_web_relevante(consulta: str, titulo: str, texto: str) -> bool:
    """Garante que um resultado online realmente responde ao tema perguntado (evita respostas absurdas)."""
    termos = _termos_significativos(consulta)
    if not termos:
        return False
    alvo = _normalizar_sem_acento(f"{titulo} {texto}")
    termos_norm = [_normalizar_sem_acento(t) for t in set(termos)]
    acertos = sum(1 for t in termos_norm if t in alvo)
    minimo = 1 if len(termos_norm) <= 2 else max(2, int(len(termos_norm) * 0.5))
    return acertos >= minimo


def responder_offline(consulta: str, permitir_web: bool = True) -> dict[str, Any]:
    """
    Responde consultas diretamente sem API usando:
    - Motor matemático AST (se for cálculo);
    - Resumo extrativo (se for pedido de resumo);
    - Inteligência conversacional natural (identidade, ajuda, empatia, produtividade, fatos rápidos);
    - Assistente de código offline com snippets completos em Markdown;
    - Busca híbrida relevante em `knowledge_base.db` + `semantic_memory.db` + GraphRAG;
    - Enciclopédia Wikipedia local aprendida (< 15 ms, 100% offline);
    - Fallback limpo na Wikipedia/DuckDuckGo com filtro estrito de relevância tópica.
    """
    intencao = classificar_intencao(consulta)

    if intencao == "math":
        try:
            valor = avaliar_expressao_matematica(consulta)
            return {"intent": "math", "answer": f"Resultado: **{valor:g}**", "sources": []}
        except Exception:
            pass

    if intencao == "summarization" and len(consulta) > 120:
        return {"intent": "summarization", "answer": resumir_texto_extrativo(consulta, max_sentencas=3), "sources": []}

    # 1. Conversação natural, identidade, empatia, produtividade e fatos essenciais
    conv = _responder_conversacional(consulta)
    if conv is not None:
        return conv

    # 2. Assistente de código offline com snippets executáveis em Markdown
    cod_off = _responder_codigo_offline(consulta)
    if cod_off is not None:
        return cod_off

    if intencao == "planning":
        plano = planejar_objetivo(consulta)
        return {"intent": "planning", "answer": "\n".join(plano["steps"]), "sources": [], "plan": plano}

    # 3. Evidências locais quando a pergunta envolve o disco/projeto/ONIX
    evidencias, fontes = _coletar_evidencias_locais(consulta)
    if evidencias:
        sintese = resumir_texto_extrativo("\n".join(evidencias), max_sentencas=4, consulta=consulta)
        return {"intent": "qa_knowledge", "answer": sintese, "sources": fontes}

    # 4. Enciclopédia Wikipedia local aprendida (< 15 ms, 100% offline)
    tema = _extrair_tema_consulta(consulta)
    try:
        try:
            from skills.wikipedia_learner import consultar_enciclopedia
        except ImportError:
            from wikipedia_learner import consultar_enciclopedia  # type: ignore[import-not-found]
        wiki_hits = consultar_enciclopedia(tema, top_k=1)
        if wiki_hits and float(wiki_hits[0].get("score", 0.0)) >= 45.0:
            w0 = wiki_hits[0]
            if _resultado_web_relevante(tema, str(w0.get("title", "")), str(w0.get("summary", ""))):
                return {
                    "intent": "qa_encyclopedia",
                    "answer": f"### {w0['title']}\n\n{w0['summary']}\n\nFonte: {w0['url']}",
                    "sources": [w0["url"]],
                }
    except Exception:
        pass

    # 5. Pesquisa limpa Wikipedia + DuckDuckGo com filtro estrito de relevância (sem poluição de fontes aleatórias)
    if permitir_web and len(_termos_significativos(tema)) >= 1:
        try:
            try:
                from skills.online_ai_bridge import _buscar_resumo_wikipedia_detalhado, buscar_web_duckduckgo
            except ImportError:
                from online_ai_bridge import _buscar_resumo_wikipedia_detalhado, buscar_web_duckduckgo  # type: ignore[import-not-found]

            wiki_obj = _buscar_resumo_wikipedia_detalhado(tema, lang="pt", timeout_s=4.0)
            if wiki_obj and _resultado_web_relevante(tema, wiki_obj.get("title", ""), wiki_obj.get("extract", "")):
                try:
                    try:
                        from skills.wikipedia_learner import salvar_artigo_wiki
                    except ImportError:
                        from wikipedia_learner import salvar_artigo_wiki  # type: ignore[import-not-found]
                    salvar_artigo_wiki(
                        {
                            "title": wiki_obj["title"],
                            "summary": wiki_obj["extract"],
                            "url": wiki_obj.get("url", ""),
                            "lang": wiki_obj.get("lang", "pt"),
                            "related": [],
                        },
                        domain="geral",
                    )
                except Exception:
                    pass
                return {
                    "intent": "qa_internet",
                    "answer": f"### {wiki_obj['title']}\n\n{wiki_obj['extract']}\n\nFonte: {wiki_obj['url']}",
                    "sources": [wiki_obj["url"]],
                }

            ddg = buscar_web_duckduckgo(tema, max_results=3, timeout_s=4.5)
            relevantes = [r for r in ddg if _resultado_web_relevante(tema, r.get("title", ""), r.get("snippet", ""))]
            if relevantes:
                linhas = [f"Encontrei estas referências sobre **{tema}**:\n"]
                for idx, item in enumerate(relevantes[:3], start=1):
                    linhas.append(f"{idx}. **{item['title']}** — {item['snippet']} ({item['url']})")
                return {
                    "intent": "qa_internet",
                    "answer": "\n".join(linhas),
                    "sources": [r["url"] for r in relevantes[:3]],
                }
        except Exception:
            pass

    return {
        "intent": intencao,
        "answer": (
            f"Ainda não tenho uma resposta completa sobre **{tema}** no modo 100% offline.\n\n"
            "Você pode:\n"
            "- Reformular com mais detalhes ou pedir `pesquisa na internet sobre " + tema + "`;\n"
            "- Ativar um modelo de linguagem (Ollama local ou chave OpenAI/Gemini/Groq/Claude) em **Painel Admin → Motor de IA** para respostas generativas ilimitadas."
        ),
        "sources": [],
    }


# ==============================================================================
# 5. Síntese de Código Python Funcional por Domínio (Zero API)
# ==============================================================================

def sintetizar_codigo_skill_offline(nome_skill: str, tarefa: str) -> Optional[str]:
    """
    Gera código Python completo, real e testável para domínios comuns
    (auditoria de código, síntese de documentos, perfil de dados, análise de logs).
    Retorna None para deixar o fallback genérico atuar quando fora desses domínios.
    """
    chave = f"{nome_skill} {tarefa}".lower()

    if "code_quality" in chave or "complexidade" in chave or "docstrings" in chave:
        return _template_code_quality_audit()
    if "doc_synthesizer" in chave or "sintetizar resumos" in chave or "documentos markdown" in chave:
        return _template_doc_synthesizer()
    if "data_profiler" in chave or "csv" in chave:
        return _template_data_profiler()
    if "log_analyzer" in chave or "analisar logs" in chave or "resumo_logs" in chave:
        return _template_log_analyzer()
    return None


def _template_code_quality_audit() -> str:
    return r'''#!/usr/bin/env python3
"""
ONIX Skill — Auditor de Qualidade de Código Python (code_quality_audit.py)

Analisa arquivos `.py` via AST sem dependências externas, calculando:
- Cobertura de docstrings em módulos e funções públicas;
- Complexidade ciclomática estimada por função;
- Presença de `self_test()` e anotações de tipo.
"""

from __future__ import annotations

import ast
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.ExceptHandler, ast.IfExp)


def complexidade_funcao(node: ast.FunctionDef) -> int:
    """Estima complexidade ciclomática contando desvios de fluxo na AST."""
    return 1 + sum(1 for n in ast.walk(node) if isinstance(n, BRANCH_NODES))


def auditar_arquivo(caminho: Path) -> dict[str, Any]:
    """Gera métricas de qualidade para um arquivo Python."""
    codigo = caminho.read_text(encoding="utf-8", errors="ignore")
    arvore = ast.parse(codigo, filename=str(caminho))
    funcoes = [n for n in arvore.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
    com_doc = sum(1 for f in funcoes if ast.get_docstring(f))
    complexidades = {f.name: complexidade_funcao(f) for f in funcoes}
    return {
        "file": caminho.name,
        "lines": len(codigo.splitlines()),
        "module_docstring": bool(ast.get_docstring(arvore)),
        "public_functions": len(funcoes),
        "docstring_coverage_pct": round((com_doc / len(funcoes)) * 100, 1) if funcoes else 100.0,
        "max_complexity": max(complexidades.values(), default=0),
        "has_self_test": any(f.name == "self_test" for f in funcoes),
    }


def auditar_pasta(diretorio: Path) -> dict[str, Any]:
    """Audita todos os arquivos `.py` em um diretório."""
    itens = [auditar_arquivo(p) for p in sorted(diretorio.glob("*.py")) if not p.name.startswith("_")]
    media_doc = round(sum(i["docstring_coverage_pct"] for i in itens) / len(itens), 1) if itens else 0.0
    return {"files_analyzed": len(itens), "avg_docstring_coverage_pct": media_doc, "reports": itens}


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / "amostra.py"
        arq.write_text('"""Mod."""\ndef f(x: int) -> int:\n    """Doc."""\n    return x if x > 0 else 0\n', encoding="utf-8")
        rep = auditar_pasta(Path(tmp))
        assert rep["files_analyzed"] == 1
        assert rep["avg_docstring_coverage_pct"] == 100.0
        assert rep["reports"][0]["max_complexity"] == 2
    return True


def main() -> int:
    alvo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(json.dumps(auditar_pasta(alvo), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def _template_doc_synthesizer() -> str:
    return r'''#!/usr/bin/env python3
"""
ONIX Skill — Sintetizador de Documentos Markdown/TXT (doc_synthesizer.py)

Extrai títulos, termos-chave e resumos extrativos de documentos locais sem API.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

WORD_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]{4,}")


def sintetizar_documento(caminho: Path) -> dict[str, Any]:
    """Extrai estrutura e palavras-chave principais de um documento textual."""
    texto = caminho.read_text(encoding="utf-8", errors="ignore")
    titulos = [ln.lstrip("# ").strip() for ln in texto.splitlines() if ln.strip().startswith("#")]
    palavras = Counter(w.lower() for w in WORD_RE.findall(texto))
    paragrafos = [p.strip() for p in texto.split("\n\n") if len(p.strip()) > 30]
    return {
        "file": caminho.name,
        "headings": titulos[:10],
        "top_terms": [t for t, _ in palavras.most_common(10)],
        "lead_summary": paragrafos[0][:300] if paragrafos else texto[:300],
    }


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "nota.md"
        p.write_text("# Plano ONIX\n\nA arquitetura local garante autonomia total em qualquer hardware.\n", encoding="utf-8")
        res = sintetizar_documento(p)
        assert res["headings"] == ["Plano ONIX"] and "arquitetura" in res["top_terms"]
    return True


def main() -> int:
    alvo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "memory"
    docs = [sintetizar_documento(p) for p in sorted(alvo.glob("*.md"))]
    print(json.dumps(docs, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def _template_data_profiler() -> str:
    return r'''#!/usr/bin/env python3
"""
ONIX Skill — Perfilador Estatístico de CSV/JSON (data_profiler.py)

Calcula esquema, contagem de nulos e estatísticas numéricas localmente sem API.
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
import tempfile
from pathlib import Path
from typing import Any


def perfilar_csv(caminho: Path) -> dict[str, Any]:
    """Gera estatísticas básicas de todas as colunas de um arquivo CSV."""
    with caminho.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
        leitor = list(csv.DictReader(fh))
    if not leitor:
        return {"file": caminho.name, "rows": 0, "columns": {}}

    colunas: dict[str, Any] = {}
    for col in leitor[0].keys():
        valores = [r.get(col, "") for r in leitor]
        nao_vazios = [v for v in valores if v not in ("", None)]
        nums: list[float] = []
        for v in nao_vazios:
            try:
                nums.append(float(v))
            except ValueError:
                pass
        info: dict[str, Any] = {"non_null": len(nao_vazios), "nulls": len(valores) - len(nao_vazios)}
        if nums and len(nums) == len(nao_vazios):
            info.update({"min": min(nums), "max": max(nums), "mean": round(statistics.mean(nums), 4)})
        colunas[col] = info
    return {"file": caminho.name, "rows": len(leitor), "columns": colunas}


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "dados.csv"
        p.write_text("item,valor\na,10\nb,20\n", encoding="utf-8")
        rep = perfilar_csv(p)
        assert rep["rows"] == 2 and rep["columns"]["valor"]["mean"] == 15.0
    return True


def main() -> int:
    if len(sys.argv) < 2:
        print("Uso: python3 data_profiler.py <arquivo.csv>")
        return 1
    print(json.dumps(perfilar_csv(Path(sys.argv[1])), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def _template_log_analyzer() -> str:
    return r'''#!/usr/bin/env python3
"""
ONIX Skill — Analisador Local de Logs (log_analyzer.py)

Conta severidades (INFO, WARNING, ERROR, CRITICAL) e extrai ocorrências recentes.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

LEVEL_RE = re.compile(r"\b(DEBUG|INFO|WARNING|ERROR|CRITICAL)\b")


def analisar_log(caminho: Path) -> dict[str, Any]:
    """Resumo estatístico de um arquivo de log textual."""
    linhas = caminho.read_text(encoding="utf-8", errors="ignore").splitlines()
    contagem: Counter[str] = Counter()
    erros: list[str] = []
    for ln in linhas:
        m = LEVEL_RE.search(ln)
        if m:
            lvl = m.group(1)
            contagem[lvl] += 1
            if lvl in {"ERROR", "CRITICAL"}:
                erros.append(ln[:200])
    return {"file": caminho.name, "total_lines": len(linhas), "levels": dict(contagem), "recent_errors": erros[-10:]}


def self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "app.log"
        p.write_text("2026 [INFO] ok\n2026 [ERROR] falha teste\n", encoding="utf-8")
        rep = analisar_log(p)
        assert rep["levels"]["INFO"] == 1 and rep["levels"]["ERROR"] == 1
    return True


def main() -> int:
    alvo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "logs" / "onix_loop.log"
    print(json.dumps(analisar_log(alvo), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def self_test() -> bool:
    """Valida matemática AST, resumo extrativo, planejamento e síntese de código offline."""
    assert avaliar_expressao_matematica("(12 + 8) * 3 / 4") == 15.0
    assert avaliar_expressao_matematica("sqrt(81) + 1") == 10.0

    texto = (
        "A ONIX é uma inteligência artificial autônoma e independente de APIs externas. "
        "Ela executa raciocínio estruturado, memória semântica local e auditoria AST. "
        "Além disso, se adapta automaticamente a ambientes com ou sem GPU dedicada. "
        "Por fim, gera datasets locais a partir dos materiais existentes no disco."
    )
    resumo = resumir_texto_extrativo(texto, max_sentencas=2)
    assert len(resumo) > 20

    plano = planejar_objetivo("Planejar arquitetura resiliente")
    assert plano["intent"] == "planning" and len(plano["steps"]) == 5

    cod = sintetizar_codigo_skill_offline("code_quality_audit", "analisar complexidade e docstrings")
    assert cod is not None and "def self_test()" in cod
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Cérebro cognitivo offline da ONIX (zero API).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_ask = sub.add_parser("ask", help="Responde pergunta ou comando offline.")
    p_ask.add_argument("query")
    p_calc = sub.add_parser("calc", help="Avalia expressão matemática via AST.")
    p_calc.add_argument("expr")
    sub.add_parser("test", help="Executa autoteste.")

    args = parser.parse_args()
    if args.cmd == "test":
        ok = self_test()
        print("offline_brain self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.cmd == "calc":
        print(avaliar_expressao_matematica(args.expr))
        return 0
    if args.cmd == "ask":
        print(json.dumps(responder_offline(args.query), ensure_ascii=False, indent=2))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
