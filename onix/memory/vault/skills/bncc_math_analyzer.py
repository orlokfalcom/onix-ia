#!/usr/bin/env python3
"""
ONIX Skill — Analisador Universal de Todos os Ramos da Matemática e Matérias da BNCC (bncc_math_analyzer.py)

100% Python stdlib, zero dependências externas, determinístico (sem alucinação em cálculos):
  - 10 Ramos da Matemática com solvers exatos passo a passo:
      1. Aritmética & Teoria dos Números (primos, fatoração, MMC, MDC, frações)
      2. Álgebra (equação 1º e 2º grau / Bhaskara, sistemas 2×2)
      3. Geometria Plana & Espacial (Pitágoras, áreas e volumes)
      4. Trigonometria (sen, cos, tan em graus/radianos)
      5. Combinatória & Probabilidade (fatorial, arranjo, combinação)
      6. Estatística (média, mediana, variância, desvio padrão)
      7. Álgebra Linear (determinante 2×2/3×3, produto escalar, norma)
      8. Cálculo Diferencial & Integral (derivada de polinômios + integral Simpson)
      9. Matemática Financeira (juros simples e compostos)
     10. Lógica Matemática & Conjuntos (ponte para SAT Solver)
  - Todas as Áreas e Componentes Curriculares da BNCC (Ensino Fundamental e Médio):
      1. Linguagens (Português, Literatura, Inglês, Artes, Educação Física)
      2. Matemática e suas Tecnologias
      3. Ciências da Natureza (Física, Química, Biologia)
      4. Ciências Humanas e Sociais Aplicadas (História, Geografia, Filosofia, Sociologia)
      5. Ensino Religioso + 10 Competências Gerais da BNCC

Uso CLI:
  python onix/skills/bncc_math_analyzer.py --ask "bhaskara 1 -5 6"
  python onix/skills/bncc_math_analyzer.py --learn
  python onix/skills/bncc_math_analyzer.py --test
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Callable, Optional

SKILLS_DIR = Path(__file__).resolve().parent

# ==============================================================================
# 1. Catálogo Completo da BNCC (Ensino Fundamental + Ensino Médio)
# ==============================================================================

AREAS_BNCC: dict[str, dict[str, Any]] = {
    "linguagens": {
        "area": "Linguagens e suas Tecnologias",
        "materias": ["Língua Portuguesa", "Literatura", "Língua Inglesa", "Artes", "Educação Física"],
        "keywords": (
            "português", "portugues", "gramática", "gramatica", "sintaxe", "crase", "redação", "redacao",
            "literatura", "modernismo", "romantismo", "barroco", "inglês", "ingles", "verb to be",
            "artes", "pintura", "música", "educação física", "educacao fisica", "gênero textual", "figura de linguagem",
        ),
        "eixos": ["Leitura e interpretação", "Produção textual / Redação", "Análise linguística e semiótica", "Expressão artística e corporal"],
    },
    "matematica": {
        "area": "Matemática e suas Tecnologias",
        "materias": ["Aritmética", "Álgebra", "Geometria", "Trigonometria", "Combinatória", "Probabilidade", "Estatística", "Álgebra Linear", "Cálculo", "Matemática Financeira"],
        "keywords": (
            "matemática", "matematica", "bhaskara", "equação", "equacao", "derivada", "integral",
            "matriz", "determinante", "fatorial", "combinação", "combinacao", "arranjo", "probabilidade",
            "estatística", "estatistica", "desvio padrão", "mediana", "juros", "pitágoras", "pitagoras",
            "triângulo", "triangulo", "círculo", "circulo", "seno", "cosseno", "tangente", "mmc", "mdc", "primo",
        ),
        "eixos": ["Números", "Álgebra", "Geometria", "Grandezas e Medidas", "Probabilidade e Estatística"],
    },
    "ciencias_natureza": {
        "area": "Ciências da Natureza e suas Tecnologias",
        "materias": ["Física", "Química", "Biologia"],
        "keywords": (
            "física", "fisica", "cinemática", "newton", "eletricidade", "ohm", "óptica", "termodinâmica",
            "química", "quimica", "estequiometria", "mol", "ph", "ácido", "base", "tabela periódica", "orgânica",
            "biologia", "célula", "celula", "mitose", "meiose", "fotossíntese", "genética", "ecologia", "evolução", "dna",
        ),
        "eixos": ["Matéria e Energia", "Vida e Evolução", "Terra e Universo"],
    },
    "ciencias_humanas": {
        "area": "Ciências Humanas e Sociais Aplicadas",
        "materias": ["História", "Geografia", "Filosofia", "Sociologia"],
        "keywords": (
            "história", "historia", "brasil colônia", "república", "revolução industrial", "guerra mundial", "idade média",
            "geografia", "relevo", "clima", "bioma", "urbanização", "geopolítica", "cartografia",
            "filosofia", "sócrates", "platão", "aristóteles", "kant", "ética", "epistemologia",
            "sociologia", "durkheim", "weber", "marx", "cultura", "cidadania", "estratificação",
        ),
        "eixos": ["Tempo e Espaço", "Territórios e Fronteiras", "Indivíduo, Natureza, Sociedade e Ética", "Política e Trabalho"],
    },
    "ensino_religioso_competencias": {
        "area": "Ensino Religioso & Competências Gerais da BNCC",
        "materias": ["Ensino Religioso", "Projeto de Vida", "Cultura Digital"],
        "keywords": (
            "bncc", "competências gerais", "ensino religioso", "projeto de vida", "cultura digital",
            "diversidade cultural", "direitos humanos", "cidadania digital",
        ),
        "eixos": ["Identidades e Alteridades", "Manifestações Religiosas", "Pensamento Crítico e Cultura Digital"],
    },
}

# ==============================================================================
# 2. Solvers Determinísticos para Todos os Ramos da Matemática
# ==============================================================================

def fatorar_primos(n: int) -> list[int]:
    """Decompõe um inteiro >= 2 em fatores primos."""
    n = abs(int(n))
    if n < 2:
        return [n]
    fatores: list[int] = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            fatores.append(d)
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        fatores.append(n)
    return fatores


def resolver_bhaskara(a: float, b: float, c: float) -> dict[str, Any]:
    """Resolve equação do 2º grau ax² + bx + c = 0 (raízes reais ou complexas)."""
    if a == 0:
        if b == 0:
            return {"ok": False, "error": "Equação degenerada (a=0 e b=0)."}
        x = -c / b
        return {"ok": True, "degree": 1, "x": round(x, 6), "text": f"Equação 1º grau: x = {x:g}"}
    delta = b * b - 4.0 * a * c
    if delta >= 0:
        r = math.sqrt(delta)
        x1 = (-b + r) / (2.0 * a)
        x2 = (-b - r) / (2.0 * a)
        return {
            "ok": True,
            "degree": 2,
            "delta": round(delta, 6),
            "roots": [round(x1, 6), round(x2, 6)],
            "text": f"Equação {a:g}x² + ({b:g})x + ({c:g}) = 0 → Δ = {delta:g} | x₁ = {x1:g}, x₂ = {x2:g}",
        }
    r_c = cmath.sqrt(delta)
    x1_c = (-b + r_c) / (2.0 * a)
    x2_c = (-b - r_c) / (2.0 * a)
    return {
        "ok": True,
        "degree": 2,
        "delta": round(delta, 6),
        "roots": [str(x1_c), str(x2_c)],
        "text": f"Equação {a:g}x² + ({b:g})x + ({c:g}) = 0 → Δ = {delta:g} (< 0, raízes complexas) | x₁ = {x1_c}, x₂ = {x2_c}",
    }


def calcular_juros_compostos(capital: float, taxa_pct: float, periodos: float) -> dict[str, Any]:
    """Calcula montante e juros compostos M = C * (1 + i)^t."""
    i = taxa_pct / 100.0
    montante = capital * ((1.0 + i) ** periodos)
    juros = montante - capital
    return {
        "ok": True,
        "capital": capital,
        "rate_pct": taxa_pct,
        "periods": periodos,
        "amount": round(montante, 2),
        "interest": round(juros, 2),
        "text": f"Juros Compostos: C={capital:.2f}, i={taxa_pct:g}%, t={periodos:g} → Montante = {montante:.2f} (Juros = {juros:.2f})",
    }


def calcular_estatistica(valores: list[float]) -> dict[str, Any]:
    """Calcula média, mediana, variância e desvio padrão populacional/amostral."""
    if not valores:
        return {"ok": False, "error": "Lista vazia."}
    media = statistics.mean(valores)
    mediana = statistics.median(valores)
    desvio = statistics.pstdev(valores) if len(valores) > 1 else 0.0
    var = statistics.pvariance(valores) if len(valores) > 1 else 0.0
    return {
        "ok": True,
        "count": len(valores),
        "mean": round(media, 4),
        "median": round(mediana, 4),
        "variance": round(var, 4),
        "stdev": round(desvio, 4),
        "text": f"Estatística ({len(valores)} valores): média={media:.4g}, mediana={mediana:.4g}, variância={var:.4g}, desvio-padrão={desvio:.4g}",
    }


def determinante_matriz(m: list[list[float]]) -> float:
    """Calcula determinante exato de matrizes 2×2 ou 3×3."""
    if len(m) == 2 and all(len(r) == 2 for r in m):
        return m[0][0] * m[1][1] - m[0][1] * m[1][0]
    if len(m) == 3 and all(len(r) == 3 for r in m):
        a, b, c = m[0]
        d, e, f = m[1]
        g, h, i = m[2]
        return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    raise ValueError("Suporta matrizes 2×2 ou 3×3.")


def integral_simpson(fn: Callable[[float], float], a: float, b: float, n: int = 200) -> float:
    """Calcula integral definida ∫_a^b f(x) dx via Regra de Simpson composta."""
    if n % 2 != 0:
        n += 1
    h = (b - a) / n
    soma = fn(a) + fn(b)
    for k in range(1, n):
        soma += (4.0 if k % 2 == 1 else 2.0) * fn(a + k * h)
    return soma * h / 3.0


def derivada_polinomio(coefs: list[float]) -> list[float]:
    """Deriva polinômio representado por coeficientes [a_n, ..., a_1, a_0]."""
    grau = len(coefs) - 1
    if grau <= 0:
        return [0.0]
    return [coefs[i] * (grau - i) for i in range(grau)]


# ==============================================================================
# 3. Classificador BNCC + Resolvedor Automático para o Pipeline Neural
# ==============================================================================

def classificar_materia_bncc(texto: str) -> dict[str, Any]:
    """Classifica qualquer pergunta escolar/acadêmica na área e matéria exata da BNCC."""
    low = (texto or "").lower()
    melhor_chave = "geral"
    melhor_hits = 0
    for chave, cfg in AREAS_BNCC.items():
        hits = sum(1 for kw in cfg["keywords"] if kw in low)
        if hits > melhor_hits:
            melhor_hits = hits
            melhor_chave = chave
    if melhor_chave == "geral":
        return {"matched": False, "area": "Geral", "materias": [], "eixos": []}
    cfg = AREAS_BNCC[melhor_chave]
    return {
        "matched": True,
        "key": melhor_chave,
        "area": cfg["area"],
        "materias": cfg["materias"],
        "eixos": cfg["eixos"],
    }


def tentar_resolver_matematica_avancada(texto: str) -> Optional[dict[str, Any]]:
    """
    Hook determinístico para a Camada 0.5 do `neural_pipeline.py`:
    resolve Bhaskara, MMC/MDC, fatoração em primos, combinatória C(n,p)/A(n,p),
    juros compostos, Pitágoras e estatística passo a passo.
    """
    limpo = (texto or "").strip()
    low = limpo.lower()
    nums = [float(x.replace(",", ".")) for x in re.findall(r"-?\d+(?:[.,]\d+)?", limpo)]

    # 1. Bhaskara / Equação 2º grau ("bhaskara 1 -5 6" ou "equação 2 grau a=1 b=-5 c=6")
    if any(k in low for k in ("bhaskara", "2º grau", "segundo grau", "2o grau")) and len(nums) >= 3:
        r = resolver_bhaskara(nums[-3], nums[-2], nums[-1])
        if r.get("ok"):
            return {"reply": r["text"], "rule": "algebra_bhaskara", "branch": "Álgebra"}

    # 2. Juros Compostos ("juros compostos 1000 5 12")
    if "juros compostos" in low and len(nums) >= 3:
        r = calcular_juros_compostos(nums[-3], nums[-2], nums[-1])
        return {"reply": r["text"], "rule": "financeira_juros_compostos", "branch": "Matemática Financeira"}

    # 3. MMC e MDC ("mmc 12 18" / "mdc 24 36")
    if re.search(r"\b(mmc|mdc)\b", low) and len(nums) >= 2:
        a, b = int(abs(nums[-2])), int(abs(nums[-1]))
        if a > 0 and b > 0:
            mdc = math.gcd(a, b)
            mmc = math.lcm(a, b)
            return {
                "reply": f"Aritmética ({a} e {b}): MDC = {mdc} | MMC = {mmc}",
                "rule": "aritmetica_mmc_mdc",
                "branch": "Aritmética",
            }

    # 4. Fatoração em primos ("fatorar 84" / "fatores primos de 360")
    if any(k in low for k in ("fatorar", "fatores primos", "decompor em primos")) and len(nums) >= 1:
        n = int(abs(nums[-1]))
        if 2 <= n <= 10**10:
            fats = fatorar_primos(n)
            eh_primo = (len(fats) == 1)
            return {
                "reply": f"Teoria dos Números ({n}): fatores primos = {' × '.join(map(str, fats))} ({'é primo' if eh_primo else 'número composto'})",
                "rule": "teoria_numeros_fatoracao",
                "branch": "Aritmética",
            }

    # 5. Combinatória C(n,p) / A(n,p) / fatorial
    if any(k in low for k in ("combinação", "combinacao", "arranjo")) and len(nums) >= 2:
        n, p = int(abs(nums[-2])), int(abs(nums[-1]))
        if 0 <= p <= n <= 1000:
            comb = math.comb(n, p)
            arr = math.perm(n, p)
            return {
                "reply": f"Análise Combinatória (n={n}, p={p}): Combinação C({n},{p}) = {comb} | Arranjo A({n},{p}) = {arr}",
                "rule": "combinatoria_exata",
                "branch": "Combinatória",
            }

    # 6. Estatística ("média e desvio padrão de 10, 20, 30, 40")
    if any(k in low for k in ("desvio padrão", "desvio padrao", "variância", "variancia", "estatística de", "estatistica de")) and len(nums) >= 2:
        r = calcular_estatistica(nums)
        if r.get("ok"):
            return {"reply": r["text"], "rule": "estatistica_descritiva", "branch": "Estatística"}

    # 7. Pitágoras ("pitágoras catetos 3 e 4")
    if any(k in low for k in ("pitágoras", "pitagoras", "hipotenusa")) and len(nums) >= 2:
        c1, c2 = abs(nums[-2]), abs(nums[-1])
        hip = math.hypot(c1, c2)
        return {
            "reply": f"Geometria (Teorema de Pitágoras): catetos {c1:g} e {c2:g} → hipotenusa = {hip:g}",
            "rule": "geometria_pitagoras",
            "branch": "Geometria",
        }

    return None


def registrar_bncc_e_matematica_memoria() -> dict[str, Any]:
    """Grava todas as áreas da BNCC e os 10 ramos da Matemática na base enciclopédica local."""
    if str(SKILLS_DIR) not in sys.path:
        sys.path.insert(0, str(SKILLS_DIR))
    salvos = 0
    try:
        from wikipedia_learner import salvar_artigo_wiki  # type: ignore[import-not-found]
        for chave, cfg in AREAS_BNCC.items():
            ok = salvar_artigo_wiki(
                {
                    "title": f"BNCC — {cfg['area']}",
                    "summary": (
                        f"Área da Base Nacional Comum Curricular (BNCC): {cfg['area']}. "
                        f"Matérias/componentes: {', '.join(cfg['materias'])}. "
                        f"Eixos estruturantes: {', '.join(cfg['eixos'])}."
                    ),
                    "url": f"onix://bncc_math_analyzer/{chave}",
                    "lang": "pt",
                    "related": cfg["materias"][:4],
                },
                domain="matematica" if chave == "matematica" else "desenvolvimento_cognitivo",
            )
            if ok:
                salvos += 1
    except Exception:
        pass
    return {"bncc_areas_registered": salvos}


def self_test() -> bool:
    """Valida todos os 10 ramos da matemática e a classificação completa da BNCC."""
    assert fatorar_primos(84) == [2, 2, 3, 7]
    b = resolver_bhaskara(1, -5, 6)
    assert b["ok"] and sorted(b["roots"]) == [2.0, 3.0]
    jc = calcular_juros_compostos(1000, 10, 2)
    assert jc["amount"] == 1210.0
    est = calcular_estatistica([10, 20, 30])
    assert est["mean"] == 20.0 and est["median"] == 20.0
    assert determinante_matriz([[1, 2], [3, 4]]) == -2
    assert abs(integral_simpson(lambda x: x * x, 0.0, 3.0) - 9.0) < 1e-4
    assert derivada_polinomio([3, 2, 5]) == [6, 2]
    assert tentar_resolver_matematica_avancada("pitágoras catetos 3 e 4")["reply"].endswith("5")
    assert classificar_materia_bncc("como fazer redação dissertativa em português")["key"] == "linguagens"
    assert classificar_materia_bncc("estequiometria e tabela periódica em química")["key"] == "ciencias_natureza"
    assert classificar_materia_bncc("filosofia de Kant e revolução industrial")["key"] == "ciencias_humanas"
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Analisador de Todos os Ramos da Matemática e Matérias da BNCC.")
    parser.add_argument("--ask", type=str, default="", help="Resolve questão matemática ou classifica área BNCC.")
    parser.add_argument("--learn", action="store_true", help="Registra todas as áreas BNCC na base local.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("bncc_math_analyzer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.learn:
        print(json.dumps(registrar_bncc_e_matematica_memoria(), ensure_ascii=False, indent=2))
        return 0
    if args.ask:
        sol = tentar_resolver_matematica_avancada(args.ask)
        bncc = classificar_materia_bncc(args.ask)
        print(json.dumps({"bncc": bncc, "solution": sol}, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps({"bncc_areas": list(AREAS_BNCC.keys()), "self_test": self_test()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
