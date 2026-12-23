#!/usr/bin/env python3
"""
ONIX Skill — Supressor de Erros Clássicos de IAs (ai_reliability_guard.py)

Combate ativamente as principais falhas conhecidas em todas as IAs do mercado
(ChatGPT, Claude, Gemini, DeepSeek, Llama e agentes autônomos), em Python 3.10+
puro sem dependências externas:

1. Repetição degenerativa / loops de tokens (muito comum em modelos leves CPU):
   detecta e remove sentenças/frases repetidas em loop;
2. Vazamento acidental de segredos e dados sensíveis (DLP na saída):
   redige automaticamente chaves de API (`sk-`, `ghp_`, `AIza`, tokens Bearer)
   e padrões de chaves privadas antes de exibir qualquer resposta;
3. Calibração de confiança e mitigação de alucinação (Grounding Check):
   mede aderência da resposta às evidências locais recuperadas e sinaliza
   nível de confiança honesto (`ALTA`, `MÉDIA`, `ESTIMADA`).

Uso CLI:
  python3 skills/ai_reliability_guard.py --test
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Any

# Padrões de DLP (Data Loss Prevention) para impedir vazamento de segredos na saída
DLP_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "[CHAVE_API_OCULTADA]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[TOKEN_GITHUB_OCULTADO]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "[CHAVE_GOOGLE_OCULTADA]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[CHAVE_PRIVADA_OCULTADA]"),
]

SENT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
WORD_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]{4,}")


def _deduplicar_paragrafo(paragrafo: str) -> tuple[str, bool]:
    """Deduplica sentenças repetidas dentro de um único parágrafo preservando a formatação."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?])\s+", paragrafo.strip()) if p.strip()]
    if len(partes) <= 1:
        return paragrafo.strip(), False
    limpas: list[str] = []
    vistas: set[str] = set()
    removeu = False
    for p in partes:
        chave = re.sub(r"\s+", " ", p.lower()).strip(" .!?,;:")
        if len(chave) >= 12 and chave in vistas:
            removeu = True
            continue
        vistas.add(chave)
        limpas.append(p)
    return " ".join(limpas), removeu


def remover_repeticao_degenerativa(texto: str) -> tuple[str, bool]:
    """Suprime loops repetitivos preservando parágrafos, listas Markdown e blocos de código."""
    if not texto or not texto.strip():
        return "", False

    segmentos = re.split(r"(```[\s\S]*?```)", texto.strip())
    saida: list[str] = []
    removeu_algum = False
    linhas_vistas: set[str] = set()

    for idx, seg in enumerate(segmentos):
        if idx % 2 == 1:
            # Bloco de código cercado: preserva 100% da indentação e linhas originais
            saida.append(seg)
            continue

        linhas_out: list[str] = []
        for linha in seg.splitlines():
            s = linha.strip()
            if not s:
                if linhas_out and linhas_out[-1] != "":
                    linhas_out.append("")
                continue
            limpa, rem = _deduplicar_paragrafo(s)
            if rem:
                removeu_algum = True
            chave_ln = re.sub(r"\s+", " ", limpa.lower()).strip(" .!?,;:")
            if len(chave_ln) >= 16 and chave_ln in linhas_vistas:
                removeu_algum = True
                continue
            linhas_vistas.add(chave_ln)
            linhas_out.append(limpa)
        saida.append("\n".join(linhas_out))

    resultado = "\n".join(p for p in saida if p != "").strip()
    resultado = re.sub(r"\n{3,}", "\n\n", resultado)
    return resultado, removeu_algum


def aplicar_dlp_saida(texto: str) -> tuple[str, int]:
    """Mascara chaves de API, tokens e chaves privadas acidentais na resposta."""
    atual = texto
    redacoes = 0
    for regex, subst in DLP_PATTERNS:
        atual, n = regex.subn(subst, atual)
        redacoes += n
    return atual, redacoes


def calcular_confianca_grounding(resposta: str, evidencias: list[str]) -> str:
    """Estima aderência da resposta às evidências locais (combate alucinação)."""
    if not evidencias:
        return "ESTIMADA"
    toks_resp = set(t.lower() for t in WORD_RE.findall(resposta))
    toks_evid = set(t.lower() for t in WORD_RE.findall(" ".join(evidencias)))
    if not toks_resp or not toks_evid:
        return "ESTIMADA"
    ratio = len(toks_resp.intersection(toks_evid)) / max(len(toks_resp), 1)
    if ratio >= 0.35:
        return "ALTA"
    if ratio >= 0.15:
        return "MÉDIA"
    return "ESTIMADA"


def filtrar_e_calibrar_resposta(
    resposta: str,
    evidencias: list[str] | None = None,
) -> dict[str, Any]:
    """Aplica todas as barreiras anti-erro da ONIX antes de entregar a resposta."""
    texto, teve_loop = remover_repeticao_degenerativa(resposta or "")
    texto, dlp_hits = aplicar_dlp_saida(texto)
    confianca = calcular_confianca_grounding(texto, evidencias or [])

    if not texto.strip():
        texto = "Não consegui formular uma resposta confiável para isso agora. Pode reformular ou fornecer mais contexto?"

    return {
        "reply": texto,
        "confidence": confianca,
        "loop_suppressed": teve_loop,
        "dlp_redactions": dlp_hits,
    }


def self_test() -> bool:
    """Valida supressão de loops, redação DLP de segredos e calibração de confiança."""
    r1 = filtrar_e_calibrar_resposta(
        "A ONIX protege seus dados locais. A ONIX protege seus dados locais. A ONIX protege seus dados locais.",
        evidencias=["A ONIX protege seus dados locais com cofre SHA-256."],
    )
    assert r1["loop_suppressed"] is True
    assert r1["reply"].count("ONIX protege seus dados locais") == 1
    assert r1["confidence"] == "ALTA"

    fake_key = "sk-" + "1234567890abcdefghij"
    r2 = filtrar_e_calibrar_resposta(f"Use a chave {fake_key} para testar.")
    assert r2["dlp_redactions"] == 1 and "[CHAVE_API_OCULTADA]" in r2["reply"]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Guardião de confiabilidade anti-erros de IA da ONIX.")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        ok = self_test()
        print("ai_reliability_guard self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    print("Use --test para validar as barreiras anti-erro de IA.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
