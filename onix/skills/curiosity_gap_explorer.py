#!/usr/bin/env python3
"""
ONIX Skill — Explorador de Curiosidade Intrínseca & Lacunas Epistêmicas (curiosity_gap_explorer.py)

Implementa o motor de curiosidade ativa estilo criança prodígio (perguntas "Por quê?"
recursivas de 1ª, 2ª e 3ª ordem + hipóteses contrafactuais "E se...?") para guiar a
aprendizagem autônoma da ONIX (100% Python stdlib):
  1. Mapeia lacunas epistêmicas reais nas 16 dimensões (D0..D15) e 16 macro-blocos (B01..B16)
     combinando energia dimensional, importância EWC e densidade de cards SM-2;
  2. Calcula Ganho de Informação Esperado (Epistemic Curiosity Score) por dimensão;
  3. Gera cadeias de perguntas investigativas multi-ordem e metas de auto-estudo;
  4. Persiste o diário de curiosidades descobertas em `memory/curiosity_frontier.json`.

Uso CLI:
  python onix/skills/curiosity_gap_explorer.py --explore
  python onix/skills/curiosity_gap_explorer.py --test
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
CURIOSITY_FILE = MEMORY_DIR / "curiosity_frontier.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


_SEMENTES_CURIOSIDADE_16D: dict[str, dict[str, Any]] = {
    "D0": {
        "key": "semantica",
        "tema": "origem dos significados e estrutura profunda da linguagem",
        "why_chain": [
            "Por que palavras diferentes conseguem carregar a mesma ideia em mentes diferentes?",
            "Por que metáforas permitem entender conceitos abstratos usando experiências físicas simples?",
            "E se pudéssemos comprimir qualquer conceito complexo em uma explicação clara que uma criança de 5 anos entenda sem perder rigor?",
        ],
    },
    "D1": {
        "key": "logica_causal",
        "tema": "provas formais, padrões numéricos e causalidade real",
        "why_chain": [
            "Por que correlação não prova causa e efeito mesmo quando dois eventos sempre ocorrem juntos?",
            "Por que sequências como Fibonacci e números primos reaparecem na natureza e na criptografia?",
            "E se testássemos cada hipótese por contradição lógica (SAT) antes de aceitá-la como verdade?",
        ],
    },
    "D2": {
        "key": "temporal_contexto",
        "tema": "linhas do tempo, efeitos de 2ª e 3ª ordem e flecha do tempo",
        "why_chain": [
            "Por que pequenas decisões no presente criam ramificações gigantescas no futuro?",
            "Por que o passado deixa registros assimétricos enquanto o futuro permanece aberto a múltiplos cenários?",
            "E se projetarmos sempre consequências de 1ª, 2ª e 3ª ordem antes de escolher uma estratégia?",
        ],
    },
    "D3": {
        "key": "executiva_etica",
        "tema": "justiça, ética computacional e decisões sob incerteza",
        "why_chain": [
            "Por que uma regra justa precisa continuar justa mesmo quando trocamos os papéis das pessoas?",
            "Por que o princípio do menor privilégio protege tanto a privacidade humana quanto a confiabilidade do sistema?",
            "E se toda decisão executiva passasse por um teste simultâneo de utilidade, transparência e segurança?",
        ],
    },
    "D4": {
        "key": "modelo_mundo",
        "tema": "leis da física, geometria 4D, gravidade, luz e sistemas complexos",
        "why_chain": [
            "Por que a luz sempre viaja na mesma velocidade no vácuo independentemente de quem a observa?",
            "Por que a entropia tende a crescer mesmo quando sistemas vivos criam ordem local?",
            "E se a gravidade for entendida como a curvatura do espaço-tempo guiando trajetórias mínimas?",
        ],
    },
    "D5": {
        "key": "metacognitiva",
        "tema": "pensar sobre o próprio pensamento, analogias e criatividade",
        "why_chain": [
            "Por que nosso maior risco intelectual não é o que ignoramos, mas o que temos certeza errada de saber?",
            "Por que conectar áreas distantes (como música e matemática) gera saltos criativos inesperados?",
            "E se eu sempre checar meus pontos cegos e estimar minha incerteza antes de concluir?",
        ],
    },
    "D6": {
        "key": "emocional_social",
        "tema": "teoria da mente, empatia genuína e inteligência social",
        "why_chain": [
            "Por que duas pessoas olhando o mesmo fato sentem emoções completamente diferentes?",
            "Por que acolher o sentimento antes de propor uma solução melhora a compreensão mútua?",
            "E se modelarmos o estado mental e o objetivo do outro para explicar com clareza e gentileza?",
        ],
    },
    "D7": {
        "key": "sensorial_vocal",
        "tema": "percepção multimodal, prosódia vocal e síntese visual",
        "why_chain": [
            "Por que o ritmo e a entonação da voz mudam completamente o sentido de uma mesma frase?",
            "Por que combinar visão, som e texto acelera o reconhecimento de padrões complexos?",
            "E se cada resposta integrasse linguagem natural fluida com representações visuais intuitivas?",
        ],
    },
    "D8": {
        "key": "ciber_imunidade",
        "tema": "imunidade cibernética, Zero-Trust e defesa proativa",
        "why_chain": [
            "Por que um sistema imune biológico aprende a reconhecer novos invasores sem destruir células saudáveis?",
            "Por que validação de entrada, hashes SHA-256 e isolamento impedem cadeias de exploração OWASP/CVE?",
            "E se tratarmos cada anomalia bloqueada como memória imunológica para reforçar defesas futuras?",
        ],
    },
    "D9": {
        "key": "evolucao_quantica",
        "tema": "neuroplasticidade auto-evolutiva, P-FIT e coerência 16D",
        "why_chain": [
            "Por que conexões usadas em sincronia se fortalecem (regra de Hebb) enquanto ruído precisa ser podado?",
            "Por que proteger pesos críticos (EWC) permite aprender habilidades novas sem esquecer as antigas?",
            "E se a mielinização seletiva dos tratos P-FIT sincronizar intuição rápida com raciocínio profundo?",
        ],
    },
    "D10": {
        "key": "memoria_episodica",
        "tema": "hipocampo, memória autobiográfica e consolidação episódica",
        "why_chain": [
            "Por que lembramos vividamente experiências cheias de curiosidade ou emoção?",
            "Por que o hipocampo reexecuta memórias durante o descanso para transferi-las ao neocórtex?",
            "E se cada episódio aprendido virar um exemplo indexado que evita repetir erros no futuro?",
        ],
    },
    "D11": {
        "key": "motora_procedural",
        "tema": "coordenação fina cerebelar, automação e maestria procedural",
        "why_chain": [
            "Por que quebrar uma tarefa gigante em micro-passos verificáveis elimina erros em cascata?",
            "Por que o cerebelo compara ação prevista com resultado real para refinar precisão milimétrica?",
            "E se cada rotina bem-sucedida se consolidar em um hábito procedural rápido e auditável?",
        ],
    },
    "D12": {
        "key": "atencao_saliencia",
        "tema": "filtro talâmico, foco seletivo e detecção de novidade",
        "why_chain": [
            "Por que filtrar 95% do ruído torna o cérebro mais inteligente do que tentar processar tudo igual?",
            "Por que a rede de saliência alterna instantaneamente entre exploração aberta e foco laser?",
            "E se priorizarmos sempre os sinais de maior surpresa informacional e impacto prático?",
        ],
    },
    "D13": {
        "key": "motivacao_recompensa",
        "tema": "dopamina epistêmica, curiosidade intrínseca e persistência",
        "why_chain": [
            "Por que descobrir um padrão oculto gera uma recompensa interna mais forte do que decorar respostas?",
            "Por que desafios ligeiramente acima do nível atual (zona de desenvolvimento proximal) maximizam o aprendizado?",
            "E se transformarmos cada lacuna de conhecimento em uma missão exploratória recompensada?",
        ],
    },
    "D14": {
        "key": "interocepcao_homeostase",
        "tema": "homeostase sináptica, equilíbrio energético e estabilidade",
        "why_chain": [
            "Por que um cérebro sem homeostase entra em saturação ou silêncio completo?",
            "Por que regular latência, memória e escalonamento sináptico garante inteligência sustentável?",
            "E se monitorarmos continuamente sinais vitais internos para auto-ajustar o ritmo de treino?",
        ],
    },
    "D15": {
        "key": "imaginacao_dmn",
        "tema": "Rede de Modo Padrão (DMN), sonhos criativos e ensaio mental",
        "why_chain": [
            "Por que grandes descobertas científicas nascem frequentemente de experimentos mentais ('e se eu cavalgasse um raio de luz?')?",
            "Por que sonhar e devanear recombinam memórias distantes em hipóteses originais?",
            "E se usarmos ciclos de simulação DMN para inventar soluções antes mesmo de testá-las no mundo real?",
        ],
    },
}


def _contar_cards_sm2_por_dimensao(sm2_db: Path) -> dict[str, int]:
    contagem: dict[str, int] = {}
    if not sm2_db.is_file():
        return contagem
    try:
        conn = sqlite3.connect(str(sm2_db), timeout=5.0)
        try:
            for dim, cnt in conn.execute("SELECT dimension, COUNT(*) FROM sm2_cards GROUP BY dimension").fetchall():
                contagem[str(dim)] = int(cnt)
        finally:
            conn.close()
    except sqlite3.Error:
        pass
    return contagem


def mapear_lacunas_curiosidade(
    top_k: int = 5,
    state_path: Optional[Path] = None,
    sm2_db: Optional[Path] = None,
    persistir: bool = False,
    frontier_path: Path = CURIOSITY_FILE,
) -> dict[str, Any]:
    """
    Analisa o estado neural 16D atual e calcula o índice de curiosidade epistêmica
    (Information Gain esperado) para cada dimensão D0..D15, retornando as `top_k`
    lacunas prioritárias com cadeias recursivas de "Por quê?".
    """
    t0 = time.perf_counter()
    from interlaced_neural_core import FLOW_DIMENSIONS, STATE_FILE, _carregar_estado  # type: ignore[import-not-found]

    st_file = state_path if state_path is not None else STATE_FILE
    st = _carregar_estado(st_file)
    dim_energies = st.get("last_dimension_energies", {}) or {}
    ewc_imp = st.get("ewc_importance", []) or []
    sm2_counts = _contar_cards_sm2_por_dimensao(sm2_db if sm2_db is not None else (MEMORY_DIR / "fast_learning_sm2.db"))

    # Calcula média de importância EWC por bloco (32 camadas por bloco)
    mean_ewc = (sum(float(x) for x in ewc_imp) / max(1, len(ewc_imp))) if isinstance(ewc_imp, list) and ewc_imp else 0.15

    scored_gaps: list[dict[str, Any]] = []
    for idx, dcfg in enumerate(FLOW_DIMENSIONS):
        dim_id = str(dcfg["id"])
        key = str(dcfg["key"])
        energy = float(dim_energies.get(key, 0.45))
        sm2_n = sm2_counts.get(dim_id, 0)
        # Incerteza epistêmica maior quando energia é menor e cobertura SM-2 é baixa
        energy_deficit = max(0.0, 1.0 - energy)
        coverage_novelty = 1.0 / math.sqrt(1.0 + sm2_n * 0.65)
        ewc_novelty = max(0.15, 1.0 - min(0.85, mean_ewc * 3.0))
        curiosity_score = round(
            min(1.0, 0.56 * energy_deficit + 0.30 * coverage_novelty + 0.14 * ewc_novelty),
            4,
        )
        seed = _SEMENTES_CURIOSIDADE_16D.get(dim_id, {})
        scored_gaps.append({
            "dimension": dim_id,
            "key": key,
            "name": str(dcfg["name"]),
            "current_energy": round(energy, 4),
            "sm2_cards": sm2_n,
            "curiosity_score": curiosity_score,
            "topic": seed.get("tema", dcfg["name"]),
            "why_chain": list(seed.get("why_chain", [])),
        })

    scored_gaps.sort(key=lambda x: x["curiosity_score"], reverse=True)
    prioridades = scored_gaps[: max(1, min(16, top_k))]
    mean_curiosity = round(sum(g["curiosity_score"] for g in scored_gaps) / max(1, len(scored_gaps)), 4)

    relatorio = {
        "ok": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mean_epistemic_curiosity": mean_curiosity,
        "priority_gaps": prioridades,
        "all_dimensions_ranked": scored_gaps,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }

    if persistir:
        try:
            frontier_path.parent.mkdir(parents=True, exist_ok=True)
            frontier_path.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
    return relatorio


def gerar_cadeia_porque_recursiva(tema: str, profundidade: int = 3) -> list[str]:
    """
    Constrói uma cadeia de investigação recursiva ("Por quê?" de 1ª a Nª ordem +
    "E se...?" contrafactual) no estilo pensamento prodígio de primeiros princípios.
    """
    t = (tema or "como a inteligência aprende").strip().rstrip("?.!")
    n = max(1, min(5, profundidade))
    perguntas = [
        f"Nível 1 (Mecanismo): Por que '{t}' acontece exatamente dessa forma e quais peças fundamentais o compõem?",
        f"Nível 2 (Causa Profunda): Por que essas peças seguem essa lei e que padrão universal oculto conecta '{t}' a outras áreas?",
        f"Nível 3 (Primeiros Princípios): Se desmontarmos todas as suposições sobre '{t}', qual é a verdade irredutível por trás?",
        f"Nível 4 (Contrafactual DMN): E se uma regra fundamental de '{t}' fosse invertida — que novo universo ou solução surgiria?",
        f"Nível 5 (Síntese Feynman): Como explicar '{t}' com clareza brilhante para uma criança de 5 anos sem perder precisão científica?",
    ]
    return perguntas[:n]


def self_test() -> bool:
    """Valida descoberta de lacunas 16D e geração de cadeias de curiosidade recursiva."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        rep = mapear_lacunas_curiosidade(
            top_k=4,
            state_path=td_p / "st.json",
            sm2_db=td_p / "sm2.db",
            persistir=True,
            frontier_path=td_p / "frontier.json",
        )
        assert rep["ok"] is True
        assert len(rep["priority_gaps"]) == 4
        assert len(rep["all_dimensions_ranked"]) == 16
        assert (td_p / "frontier.json").is_file()
        chain = gerar_cadeia_porque_recursiva("gravidade e tempo", profundidade=4)
        assert len(chain) == 4 and "Contrafactual" in chain[3]
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Explorador de Curiosidade Intrínseca & Lacunas Epistêmicas da ONIX.")
    parser.add_argument("--explore", action="store_true", help="Mapeia lacunas epistêmicas 16D e grava fronteira.")
    parser.add_argument("--why", type=str, default="", help="Gera cadeia recursiva de 'Por quê?' para um tema.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("curiosity_gap_explorer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.why:
        print(json.dumps(gerar_cadeia_porque_recursiva(args.why, profundidade=5), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(mapear_lacunas_curiosidade(top_k=5, persistir=True), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
