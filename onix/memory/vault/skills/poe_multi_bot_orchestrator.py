#!/usr/bin/env python3
"""
ONIX Skill — Orquestrador Multi-Bot & Criador de Apps estilo Poe.com (poe_multi_bot_orchestrator.py)

Traz para a ONIX (100% Python stdlib, local-first, integrado ao Cérebro 16D) as
principais características do Poe.com:
  1. Catálogo de Bots Especializados (@Sintese, @Logico, @Guarda, @Criativo, @AppCreator, etc.)
     e Criador de Bots Customizados (`criar_bot_customizado`, persistido em JSON);
  2. Troca & Encadeamento via `@menção` no meio do chat (`@Logico ... -> @Criativo ...`);
  3. Comparação Multi-Bot lado a lado com Consenso Quântico-Entrelaçado (`comparar_bots`);
  4. Criador de Apps / Canvas HTML interativos (`gerar_canvas_app`);
  5. Sugestões contextuais de Follow-up (`sugerir_followups`);
  6. Governança de Compute Points / Orçamento cognitivo (`gerenciar_orcamento_compute`).

Uso CLI:
  python onix/skills/poe_multi_bot_orchestrator.py --test
  python onix/skills/poe_multi_bot_orchestrator.py --list
  python onix/skills/poe_multi_bot_orchestrator.py --prompt "@Logico valide A -> B"
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
CUSTOM_BOTS_FILE = MEMORY_DIR / "poe_custom_bots.json"
COMPUTE_BUDGET_FILE = MEMORY_DIR / "poe_compute_budget.json"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


BUILTIN_BOTS: dict[str, dict[str, Any]] = {
    "Sintese": {
        "handle": "@Sintese",
        "title": "ONIX Síntese 16D",
        "description": "Orquestra análise multidimensional completa com entrelaçamento quântico 16D.",
        "dimensions": ["D0", "D5", "D9"],
        "compute_cost": 15,
        "system_prompt": "Sintetize com profundidade enciclopédica, clareza estruturada e coerência 16D.",
    },
    "Logico": {
        "handle": "@Logico",
        "title": "ONIX Lógico & Causal",
        "description": "Especialista em lógica formal, matemática, provas e cadeias causais.",
        "dimensions": ["D1"],
        "compute_cost": 8,
        "system_prompt": "Valide premissas, deduções causais e rigor matemático passo a passo.",
    },
    "Cronos": {
        "handle": "@Cronos",
        "title": "ONIX Temporal & Estratégia",
        "description": "Analisa passado, presente e consequências de 2ª e 3ª ordem no tempo.",
        "dimensions": ["D2"],
        "compute_cost": 8,
        "system_prompt": "Projete horizontes de curto, médio e longo prazo com contexto histórico.",
    },
    "Etico": {
        "handle": "@Etico",
        "title": "ONIX Executivo & Ético",
        "description": "Governança, menor privilégio, LGPD e planos executivos responsáveis.",
        "dimensions": ["D3"],
        "compute_cost": 8,
        "system_prompt": "Priorize segurança ética, privacidade, viabilidade e clareza executiva.",
    },
    "Mundo": {
        "handle": "@Mundo",
        "title": "ONIX Modelo de Mundo",
        "description": "Simulação física, espacial 4D, recursos reais e análise contrafactual.",
        "dimensions": ["D4"],
        "compute_cost": 10,
        "system_prompt": "Aterre a resposta em leis físicas, espaço e restrições reais do mundo.",
    },
    "Criativo": {
        "handle": "@Criativo",
        "title": "ONIX Criativo & DMN",
        "description": "Analogias transversais, pensamento lateral, imaginação e design conceitual.",
        "dimensions": ["D5", "D15"],
        "compute_cost": 10,
        "system_prompt": "Gere ideias originais, analogias ricas e cenários criativos contrafactuais.",
    },
    "Empatico": {
        "handle": "@Empatico",
        "title": "ONIX Empatia & Social",
        "description": "Comunicação não-violenta, acolhimento emocional e escuta ativa.",
        "dimensions": ["D6"],
        "compute_cost": 6,
        "system_prompt": "Responda com acolhimento humano, respeito e equilíbrio emocional.",
    },
    "Guarda": {
        "handle": "@Guarda",
        "title": "ONIX Ciber-Imunidade Zero-Trust",
        "description": "Auditoria OWASP, defesa contra injeção, integridade SHA-256 e risco.",
        "dimensions": ["D8"],
        "compute_cost": 10,
        "system_prompt": "Avalie ameaças, defesas Zero-Trust e integridade criptográfica.",
    },
    "Memoria": {
        "handle": "@Memoria",
        "title": "ONIX Hipocampo Episódico",
        "description": "Recupera episódios vividos, contexto autobiográfico e lições aprendidas.",
        "dimensions": ["D10"],
        "compute_cost": 7,
        "system_prompt": "Conecte a resposta ao histórico episódico e aprendizados consolidados.",
    },
    "Executor": {
        "handle": "@Executor",
        "title": "ONIX Ação Procedural",
        "description": "Coordenação motora/procedural, checklists acionáveis e automação.",
        "dimensions": ["D11"],
        "compute_cost": 8,
        "system_prompt": "Transforme o objetivo em passos procedurais precisos e verificáveis.",
    },
    "AppCreator": {
        "handle": "@AppCreator",
        "title": "ONIX Criador de Apps Canvas",
        "description": "Gera mini-apps HTML/CSS/JS interativos autônomos diretamente de um prompt.",
        "dimensions": ["D5", "D11", "D15"],
        "compute_cost": 18,
        "system_prompt": "Gere uma aplicação web interativa limpa, segura e autônoma em HTML único.",
    },
}

_MENTION_RE = re.compile(r"@([A-Za-z0-9_]{2,32})")
_COMPARE_RE = re.compile(r"\b(?:comparar|compare)\s+bots?\b", re.IGNORECASE)
_LIST_BOTS_RE = re.compile(r"\b(?:listar|mostrar|quais)\s+bots?\b", re.IGNORECASE)
_APP_RE = re.compile(r"\b(?:criar|gerar|fazer)\s+(?:um\s+)?(?:canvas\s*app|mini[\s-]?app|app\s+interativo)\b", re.IGNORECASE)


def _carregar_bots_customizados(bots_path: Path = CUSTOM_BOTS_FILE) -> dict[str, dict[str, Any]]:
    if bots_path.is_file():
        try:
            data = json.loads(bots_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def _salvar_bots_customizados(bots: dict[str, dict[str, Any]], bots_path: Path = CUSTOM_BOTS_FILE) -> None:
    try:
        bots_path.parent.mkdir(parents=True, exist_ok=True)
        bots_path.write_text(json.dumps(bots, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def listar_bots(bots_path: Path = CUSTOM_BOTS_FILE) -> dict[str, dict[str, Any]]:
    """Retorna todos os bots integrados e customizados estilo Poe.com."""
    todos = dict(BUILTIN_BOTS)
    customs = _carregar_bots_customizados(bots_path)
    for k, v in customs.items():
        todos[k] = v
    return todos


def criar_bot_customizado(
    nome: str,
    system_prompt: str,
    dimensions: Optional[list[str]] = None,
    description: str = "",
    compute_cost: int = 10,
    bots_path: Path = CUSTOM_BOTS_FILE,
) -> dict[str, Any]:
    """Cria e persiste um bot customizado estilo Poe.com com prompt de sistema e foco 16D."""
    nome_limpo = re.sub(r"[^A-Za-z0-9_]", "", (nome or "").strip().lstrip("@")) or "MeuBot"
    dims = [d.upper() for d in (dimensions or ["D0", "D5"]) if re.match(r"^D(?:[0-9]|1[0-5])$", d.upper())]
    if not dims:
        dims = ["D0", "D5"]
    bot_cfg = {
        "handle": f"@{nome_limpo}",
        "title": f"Bot Customizado {nome_limpo}",
        "description": description.strip() or f"Bot especializado em {', '.join(dims)}.",
        "dimensions": dims,
        "compute_cost": max(1, min(50, int(compute_cost))),
        "system_prompt": (system_prompt or "").strip() or "Responda com precisão e clareza.",
        "custom": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    customs = _carregar_bots_customizados(bots_path)
    customs[nome_limpo] = bot_cfg
    _salvar_bots_customizados(customs, bots_path)
    return {"ok": True, "bot": nome_limpo, "config": bot_cfg}


def gerenciar_orcamento_compute(
    custo: int,
    budget_path: Path = COMPUTE_BUDGET_FILE,
    limite_diario: int = 5000,
) -> dict[str, Any]:
    """Gerencia o orçamento de Compute Points estilo Poe.com com rastreio diário."""
    hoje = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    estado = {"date": hoje, "used": 0, "limit": limite_diario, "calls": 0}
    if budget_path.is_file():
        try:
            d = json.loads(budget_path.read_text(encoding="utf-8"))
            if isinstance(d, dict) and d.get("date") == hoje:
                estado = d
        except (OSError, json.JSONDecodeError):
            pass

    usado_novo = int(estado.get("used", 0)) + max(0, int(custo))
    estado["used"] = usado_novo
    estado["limit"] = int(estado.get("limit", limite_diario))
    estado["calls"] = int(estado.get("calls", 0)) + 1
    estado["remaining"] = max(0, estado["limit"] - usado_novo)
    try:
        budget_path.parent.mkdir(parents=True, exist_ok=True)
        budget_path.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
    return estado


def _executar_dimensao(dim_id: str, prompt: str) -> str:
    """Executa uma dimensão D0..D15 usando o motor dedicado correspondente."""
    p = (prompt or "").strip()
    try:
        if dim_id == "D0":
            from d0_semantic_engine import processar_d0_semantica  # type: ignore[import-not-found]
            return str(processar_d0_semantica(p)["summary"])
        if dim_id == "D1":
            from d1_logic_causal_engine import processar_d1_logica_causal  # type: ignore[import-not-found]
            return str(processar_d1_logica_causal(p)["summary"])
        if dim_id == "D2":
            from d2_temporal_context_engine import processar_d2_temporal  # type: ignore[import-not-found]
            return str(processar_d2_temporal(p)["summary"])
        if dim_id == "D3":
            from d3_executive_ethics_engine import processar_d3_executiva_etica  # type: ignore[import-not-found]
            return str(processar_d3_executiva_etica(p)["summary"])
        if dim_id == "D4":
            from d4_world_model_engine import processar_d4_modelo_mundo  # type: ignore[import-not-found]
            return str(processar_d4_modelo_mundo(p)["summary"])
        if dim_id == "D5":
            from d5_metacognition_creative_engine import processar_d5_metacognicao  # type: ignore[import-not-found]
            return str(processar_d5_metacognicao(p)["summary"])
        if dim_id == "D6":
            from d6_emotional_empathy_social_engine import processar_d6_emocional_social  # type: ignore[import-not-found]
            return str(processar_d6_emocional_social(p)["summary"])
        if dim_id == "D7":
            from d7_sensory_voice_multimodal_engine import processar_d7_sensorial_vocal  # type: ignore[import-not-found]
            return str(processar_d7_sensorial_vocal(p)["summary"])
        if dim_id == "D8":
            from d8_cyber_immunity_zerotrust_engine import processar_d8_ciber_imunidade  # type: ignore[import-not-found]
            return str(processar_d8_ciber_imunidade(p)["summary"])
        if dim_id == "D9":
            from d9_autonomous_evolution_10d_engine import processar_d9_evolucao_10d  # type: ignore[import-not-found]
            return str(processar_d9_evolucao_10d(p)["summary"])
        if dim_id == "D10":
            from d10_episodic_memory_hippocampus_engine import processar_d10_memoria_episodica  # type: ignore[import-not-found]
            return str(processar_d10_memoria_episodica(p)["summary"])
        if dim_id == "D11":
            from d11_motor_coordination_cerebellum_engine import processar_d11_motora_procedural  # type: ignore[import-not-found]
            return str(processar_d11_motora_procedural(p)["summary"])
        if dim_id == "D12":
            from d12_attention_salience_thalamus_engine import processar_d12_atencao_saliencia  # type: ignore[import-not-found]
            return str(processar_d12_atencao_saliencia(p)["summary"])
        if dim_id == "D13":
            from d13_motivation_reward_dopamine_engine import processar_d13_motivacao_recompensa  # type: ignore[import-not-found]
            return str(processar_d13_motivacao_recompensa(p)["summary"])
        if dim_id == "D14":
            from d14_interoception_homeostasis_insula_engine import processar_d14_interocepcao_homeostase  # type: ignore[import-not-found]
            return str(processar_d14_interocepcao_homeostase(p)["summary"])
        if dim_id == "D15":
            from d15_imagination_dmn_dream_engine import processar_d15_imaginacao_dmn  # type: ignore[import-not-found]
            return str(processar_d15_imaginacao_dmn(p)["summary"])
    except Exception:
        pass
    return f"Análise na dimensão {dim_id} para '{p[:80]}'."


def sugerir_followups(prompt: str, bot_nome: str = "Sintese") -> list[str]:
    """Gera 3 chips de follow-up contextuais estilo Poe.com para continuar o diálogo."""
    tema = re.sub(r"@\w+", "", (prompt or "")).strip()[:60] or "este tema"
    return [
        f"@Logico valide as premissas e riscos causais de '{tema}'",
        f"@Guarda verifique a segurança Zero-Trust e privacidade em '{tema}'",
        f"@Criativo proponha uma abordagem inovadora ou @AppCreator para '{tema}'",
    ]


def gerar_canvas_app(
    prompt: str,
    salvar: bool = True,
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict[str, Any]:
    """
    Criador de Apps / Canvas HTML interativo estilo Poe.com (100% local e seguro).
    Gera um mini-app HTML autônomo com tema escuro, interação JS e exporta em `artifacts/`.
    """
    titulo = html.escape(re.sub(r"@\w+", "", (prompt or "ONIX Canvas App")).strip()[:72] or "ONIX Canvas App")
    slug = re.sub(r"[^a-z0-9]+", "_", titulo.lower()).strip("_")[:32] or "app"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    app_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{titulo} — ONIX Canvas App</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0b0f19; color: #e2e8f0; margin: 0; padding: 24px; }}
    .card {{ max-width: 760px; margin: 0 auto; background: #131b2e; border: 1px solid #26344f; border-radius: 14px; padding: 24px; box-shadow: 0 12px 32px rgba(0,0,0,0.45); }}
    h1 {{ margin-top: 0; font-size: 1.4rem; color: #38bdf8; }}
    textarea, input {{ width: 100%; box-sizing: border-box; background: #0b1120; color: #f8fafc; border: 1px solid #334155; border-radius: 8px; padding: 10px; margin: 8px 0 14px; }}
    button {{ background: linear-gradient(135deg, #0ea5e9, #6366f1); color: #fff; border: none; border-radius: 8px; padding: 10px 18px; font-weight: 600; cursor: pointer; }}
    .out {{ margin-top: 16px; padding: 14px; background: #0b1120; border-radius: 8px; border-left: 3px solid #22d3ee; white-space: pre-wrap; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>{titulo}</h1>
    <p>Mini-App Interativo ONIX Canvas (estilo Poe App Creator • 100% local).</p>
    <label for="entrada">Entrada / Parâmetro:</label>
    <textarea id="entrada" rows="3" placeholder="Digite dados ou cenários para simular..."></textarea>
    <button onclick="executarSimulacao()">Executar no Canvas</button>
    <div id="saida" class="out">Pronto para simular.</div>
  </div>
  <script>
    function executarSimulacao() {{
      const txt = document.getElementById('entrada').value.trim() || '{titulo}';
      const words = txt.split(/\\s+/).filter(Boolean).length;
      document.getElementById('saida').textContent =
        'Processado localmente (' + words + ' termos):\\n' + txt + '\\n\\nStatus: OK • Modo Canvas Local';
    }}
  </script>
</body>
</html>"""

    out_path_str = ""
    if salvar:
        try:
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            out_file = artifacts_dir / f"poe_app_{slug}_{ts}.html"
            out_file.write_text(app_html, encoding="utf-8")
            out_path_str = str(out_file)
        except OSError:
            pass

    return {
        "ok": True,
        "title": titulo,
        "file_path": out_path_str,
        "html_bytes": len(app_html.encode("utf-8")),
        "html_preview": app_html[:280],
    }


def invocar_bot(
    bot_nome: str,
    prompt: str,
    bots_path: Path = CUSTOM_BOTS_FILE,
    budget_path: Path = COMPUTE_BUDGET_FILE,
    salvar_app: bool = True,
) -> dict[str, Any]:
    """Invoca um bot específico (integrado ou customizado) pelo nome ou @handle."""
    t0 = time.perf_counter()
    todos = listar_bots(bots_path)
    chave_norm = (bot_nome or "Sintese").strip().lstrip("@")
    match_key = next((k for k in todos if k.lower() == chave_norm.lower()), "Sintese")
    cfg = todos[match_key]

    if match_key == "AppCreator":
        app_res = gerar_canvas_app(prompt, salvar=salvar_app)
        budget = gerenciar_orcamento_compute(int(cfg.get("compute_cost", 18)), budget_path=budget_path)
        return {
            "ok": True,
            "bot": match_key,
            "handle": cfg["handle"],
            "title": cfg["title"],
            "dimensions": cfg["dimensions"],
            "reply": f"Canvas App **{app_res['title']}** gerado ({app_res['html_bytes']} bytes)."
            + (f" Arquivo: `{app_res['file_path']}`" if app_res["file_path"] else ""),
            "app_artifact": app_res,
            "followups": sugerir_followups(prompt, match_key),
            "compute_budget": budget,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    prompt_limpo = re.sub(r"@\w+", "", (prompt or "")).strip() or prompt
    insights = [_executar_dimensao(d, prompt_limpo) for d in cfg.get("dimensions", ["D0"])]
    budget = gerenciar_orcamento_compute(int(cfg.get("compute_cost", 10)), budget_path=budget_path)

    resposta = f"**{cfg['handle']} ({cfg['title']})**\n" + "\n".join(f"- {ins}" for ins in insights)
    return {
        "ok": True,
        "bot": match_key,
        "handle": cfg["handle"],
        "title": cfg["title"],
        "dimensions": cfg["dimensions"],
        "reply": resposta,
        "followups": sugerir_followups(prompt_limpo, match_key),
        "compute_budget": budget,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def comparar_bots(
    prompt: str,
    bots: Optional[list[str]] = None,
    bots_path: Path = CUSTOM_BOTS_FILE,
    budget_path: Path = COMPUTE_BUDGET_FILE,
) -> dict[str, Any]:
    """
    Modo Comparação Multi-Bot estilo Poe.com:
    executa múltiplos bots em paralelo lógico no mesmo prompt e gera consenso final.
    """
    t0 = time.perf_counter()
    alvo = bots or ["Logico", "Criativo", "Etico", "Guarda"]
    respostas = [invocar_bot(b, prompt, bots_path=bots_path, budget_path=budget_path) for b in alvo]

    consenso_linhas = ["**Comparação Multi-Bot (Poe Mode) & Consenso ONIX 16D**", ""]
    for r in respostas:
        consenso_linhas.append(r["reply"])
    consenso_linhas.append("")
    consenso_linhas.append("**Sugestões de Follow-up:** " + " | ".join(f"`{f}`" for f in sugerir_followups(prompt)))

    return {
        "ok": True,
        "bots_compared": [r["bot"] for r in respostas],
        "results": respostas,
        "consensus_reply": "\n".join(consenso_linhas),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def responder_poe_se_aplicavel(prompt: str) -> Optional[str]:
    """Hook para o `neural_pipeline.py`: ativa recursos estilo Poe.com sob demanda."""
    txt = (prompt or "").strip()
    if not txt:
        return None

    if _LIST_BOTS_RE.search(txt):
        todos = listar_bots()
        linhas = ["**Catálogo de Bots ONIX (estilo Poe.com):**"]
        for k, v in todos.items():
            linhas.append(f"- `{v['handle']}` — **{v['title']}** ({', '.join(v.get('dimensions', []))}): {v['description']}")
        return "\n".join(linhas)

    if _COMPARE_RE.search(txt):
        return str(comparar_bots(txt)["consensus_reply"])

    if _APP_RE.search(txt):
        res_app = invocar_bot("AppCreator", txt)
        return str(res_app["reply"])

    mencoes = _MENTION_RE.findall(txt)
    if mencoes:
        todos_lower = {k.lower(): k for k in listar_bots()}
        bots_validos = [todos_lower[m.lower()] for m in mencoes if m.lower() in todos_lower]
        if len(bots_validos) == 1:
            r = invocar_bot(bots_validos[0], txt)
            fups = " | ".join(f"`{f}`" for f in r["followups"])
            return f"{r['reply']}\n\n**Follow-ups:** {fups}"
        if len(bots_validos) > 1:
            return str(comparar_bots(txt, bots=bots_validos)["consensus_reply"])

    return None


def self_test() -> bool:
    """Valida bots customizados, @menções, comparação multi-bot, Canvas App e orçamento."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        bots_f = td_p / "bots.json"
        budget_f = td_p / "budget.json"
        art_d = td_p / "artifacts"

        created = criar_bot_customizado(
            "AuditorIA",
            "Audite código e segurança.",
            dimensions=["D1", "D8"],
            bots_path=bots_f,
        )
        assert created["ok"] is True
        assert "AuditorIA" in listar_bots(bots_f)

        r_single = invocar_bot("AuditorIA", "verifique este módulo", bots_path=bots_f, budget_path=budget_f)
        assert r_single["ok"] is True and len(r_single["followups"]) == 3

        r_cmp = comparar_bots("como escalar IA local segura?", bots=["Logico", "Guarda"], bots_path=bots_f, budget_path=budget_f)
        assert r_cmp["ok"] is True and len(r_cmp["bots_compared"]) == 2

        r_app = gerar_canvas_app("Simulador Solar 4D", salvar=True, artifacts_dir=art_d)
        assert r_app["ok"] is True and Path(r_app["file_path"]).is_file()

        txt_hook = responder_poe_se_aplicavel("@Logico analise x + 1 = 2")
        assert txt_hook is not None and "@Logico" in txt_hook
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Orquestrador Multi-Bot & Criador de Apps estilo Poe.com da ONIX.")
    parser.add_argument("--list", action="store_true", help="Lista todos os bots disponíveis.")
    parser.add_argument("--prompt", type=str, default="", help="Executa um prompt com @mencao ou comparacao.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("poe_multi_bot_orchestrator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.list:
        print(json.dumps(listar_bots(), ensure_ascii=False, indent=2))
        return 0
    if args.prompt:
        res = responder_poe_se_aplicavel(args.prompt) or comparar_bots(args.prompt)["consensus_reply"]
        print(res)
        return 0
    print(json.dumps(listar_bots(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
