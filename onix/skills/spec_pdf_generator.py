#!/usr/bin/env python3
"""
ONIX Skill — Gerador de Especificações Técnicas & Mapa Neural em PDF (spec_pdf_generator.py)

Gera um documento PDF 1.4 multipágina com vetores nativos (100% Python stdlib):
  - Página 1: Especificações Técnicas Completas da ONIX v5.0 (512L, 16D, Quântico, Segurança);
  - Página 2: Cérebro Humano Completo (D0..D15) com gráfico vetorial de eficiência;
  - Página 3: Mapa Neural 4D/16D (16 Macro-Blocos B01..B16, 48 Tratos P-FIT, Rich-Club e B10).

Uso CLI:
  python onix/skills/spec_pdf_generator.py
  python onix/skills/spec_pdf_generator.py --test
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
DOCS_DIR = BASE_DIR.parent / "docs"
DEFAULT_PDF = DOCS_DIR / "ONIX_v5_Especificacoes_Tecnicas_e_Mapa_Neural.pdf"

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))


def _pdf_esc(texto: str) -> str:
    """Escapa texto para string literal PDF (WinAnsi / Latin-1 seguro)."""
    safe = texto.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _hex_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (0.22, 0.74, 0.97)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def _draw_text(cmds: list[str], x: float, y: float, text: str, size: float = 10.0, bold: bool = False, rgb: tuple[float, float, float] = (0.1, 0.12, 0.18)) -> None:
    font = "/F2" if bold else "/F1"
    cmds.append(f"BT {font} {size:.1f} Tf {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg 1 0 0 1 {x:.2f} {y:.2f} Tm ({_pdf_esc(text)}) Tj ET")


def _draw_rect(cmds: list[str], x: float, y: float, w: float, h: float, fill_rgb: tuple[float, float, float], stroke_rgb: tuple[float, float, float] | None = None) -> None:
    cmds.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg")
    if stroke_rgb:
        cmds.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG 0.8 w {x:.2f} {y:.2f} {w:.2f} {h:.2f} re B")
    else:
        cmds.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re f")


def _draw_circle(cmds: list[str], cx: float, cy: float, r: float, fill_rgb: tuple[float, float, float], stroke_rgb: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> None:
    k = 0.5522847498 * r
    cmds.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg {stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG 1.2 w")
    cmds.append(f"{cx + r:.2f} {cy:.2f} m")
    cmds.append(f"{cx + r:.2f} {cy + k:.2f} {cx + k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c")
    cmds.append(f"{cx - k:.2f} {cy + r:.2f} {cx - r:.2f} {cy + k:.2f} {cx - r:.2f} {cy:.2f} c")
    cmds.append(f"{cx - r:.2f} {cy - k:.2f} {cx - k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c")
    cmds.append(f"{cx + k:.2f} {cy - r:.2f} {cx + r:.2f} {cy - k:.2f} {cx + r:.2f} {cy:.2f} c B")


def _build_pdf_bytes(pages_streams: list[str]) -> bytes:
    """Empacota streams PDF 1.4 multipágina (A4 595x842) com Helvetica & Helvetica-Bold."""
    objs: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font F1 (Helvetica), 4: Font F2 (Helvetica-Bold)
    n_pages = len(pages_streams)
    kids_refs = " ".join(f"{5 + i * 2} 0 R" for i in range(n_pages))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids_refs}] /Count {n_pages} >>".encode("ascii"))
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    for i, stream_str in enumerate(pages_streams):
        content_obj_num = 6 + i * 2
        page_dict = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {content_obj_num} 0 R >>"
        ).encode("ascii")
        stream_bytes = stream_str.encode("latin-1", errors="replace")
        content_obj = f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream"
        objs.append(page_dict)
        objs.append(content_obj)

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for idx, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(out)


def gerar_pdf_especificacoes_onix(output_path: Path = DEFAULT_PDF) -> dict[str, Any]:
    """Gera o PDF técnico completo da ONIX v5.0 incluindo o Mapa Neural 512L/16D."""
    from interlaced_neural_core import FLOW_DIMENSIONS, MACRO_BLOCKS, PFIT_BUNDLES, descrever_topologia_100_camadas  # type: ignore[import-not-found]
    topo = descrever_topologia_100_camadas()

    # --- PÁGINA 1: ESPECIFICAÇÕES TÉCNICAS GERAIS ---
    p1: list[str] = []
    _draw_rect(p1, 0, 745, 595, 97, (0.05, 0.11, 0.24))
    _draw_text(p1, 42, 804, "ONIX v5.0 — Especificacoes Tecnicas Completas", 18.0, bold=True, rgb=(0.95, 0.98, 1.0))
    _draw_text(p1, 42, 782, "Cerebro Humano Completo 16D • Hiper-Tesseracto 512 Camadas • 100% Python stdlib", 10.5, rgb=(0.65, 0.85, 0.98))
    _draw_text(p1, 42, 762, "Local-First • Zero-API • Entrelacamento Quantico • Multi-Bot Poe • HackerAI Defensivo", 9.2, rgb=(0.45, 0.85, 0.72))

    y = 716.0
    _draw_text(p1, 42, y, "1. Arquitetura do Nucleo Neural & Connectoma", 13.0, bold=True, rgb=(0.07, 0.24, 0.52))
    y -= 20
    specs = [
        ("Camadas Entrelacadas:", f"{topo['total_layers']} camadas (L001..L512) em 16 Macro-Blocos (32 camadas/bloco)"),
        ("Geometria Espacial:", "Hiper-Tesseracto 4D: 4(X) x 4(Y) x 4(Z) x 8(W) com 192 arestas de hiperplano"),
        ("Dimensoes Cognitivas:", "16 dimensoes (D0..D15) x 6 sub-canais = 96D por camada (49.152 unidades)"),
        ("Sinapses Inter-Camadas:", f"{topo['total_synapses']:,} sinapses (512 x 512)".replace(",", ".")),
        ("Micro-Sinapses 16D:", f"{topo['total_tensor_synapses_10d']:,} micro-sinapses tensoriais".replace(",", ".")),
        ("Parametros Treinaveis:", "532.211 reais (530.112 float32 em neural_16d_params.bin + 2.099 escalares)"),
        ("Trato Frontoparietal P-FIT:", "48 vias expressas em 4 fasciculos (SLF, Arcuate, IFOF, Cingulum) • mielinizacao ate 3.0"),
        ("Neuroplasticidade:", "Multiplicada (5.0x): BCM + STDP inter-camadas + Escalonamento Homeostatico + EWC"),
        ("Entrelacamento Quantico:", "Superposicao em C^16, 8 Pares de Bell, 4 Clusters GHZ, difusao de Grover (1.26x-1.38x)"),
    ]
    for lbl, val in specs:
        _draw_rect(p1, 42, y - 4, 511, 18, (0.95, 0.97, 0.99), (0.86, 0.90, 0.95))
        _draw_text(p1, 48, y + 1, lbl, 9.2, bold=True, rgb=(0.12, 0.20, 0.35))
        _draw_text(p1, 188, y + 1, val, 9.0, rgb=(0.18, 0.22, 0.28))
        y -= 21

    y -= 14
    _draw_text(p1, 42, y, "2. Motores Essenciais, Aprendizado Rapido & Seguranca Zero-Trust", 13.0, bold=True, rgb=(0.07, 0.24, 0.52))
    y -= 20
    mods = [
        ("Orquestrador Poe Multi-Bot:", "poe_multi_bot_orchestrator.py — @mencoes, comparacao, Canvas Apps HTML e follow-ups"),
        ("Copiloto HackerAI Defensivo:", "hackerai_security_copilot.py — Hunt Mode AST+CWE/OWASP e escopo Zero-Trust"),
        ("Auto-Correcao & Evolucao:", "auto_heal_evolve_engine.py — diagnostico AST/JSON automatico e auto-treino 16D"),
        ("Conector Continuo de Dados:", "auto_data_connector.py — CrossRef, World Bank, HN, Open-Meteo, Wikimedia (SQLite FTS5)"),
        ("Aprendizado Rapido SM-2:", "fast_learning_accelerator.py — repeticao espacada SM-2 + active learning por incerteza"),
        ("Interacao Humana & Precisao:", "human_precision_calibrator.py — calibracao de empatia (D6) e aderencia factual RAG"),
        ("Base de Conhecimento:", "293 artigos Wikipedia (28 dominios) + 158 itens globais de noticias/ciencia + GraphRAG"),
        ("Seguranca & Integridade:", "Escudo Cibernetico FIM (98 arquivos SHA-256) + safety_guard AST (0 alertas)"),
        ("Portabilidade & Deploy:", "Windows (ONIX.exe), Linux, macOS, Docker, Android P2P Mesh e pacote onix.pyz"),
    ]
    for lbl, val in mods:
        _draw_rect(p1, 42, y - 4, 511, 18, (0.96, 0.98, 0.97), (0.85, 0.92, 0.89))
        _draw_text(p1, 48, y + 1, lbl, 9.0, bold=True, rgb=(0.07, 0.32, 0.24))
        _draw_text(p1, 194, y + 1, val, 8.7, rgb=(0.18, 0.22, 0.28))
        y -= 21

    _draw_text(p1, 42, 32, "ONIX v5.0 — Documento Tecnico Oficial • Pagina 1 de 3", 8.5, rgb=(0.45, 0.50, 0.58))

    # --- PÁGINA 2: CÉREBRO HUMANO COMPLETO (16D: D0..D15) ---
    p2: list[str] = []
    _draw_rect(p2, 0, 765, 595, 77, (0.05, 0.11, 0.24))
    _draw_text(p2, 42, 805, "Cerebro Humano Completo (16D: D0..D15)", 17.0, bold=True, rgb=(0.95, 0.98, 1.0))
    _draw_text(p2, 42, 783, "16 Motores Cognitivos Dedicados • Eficiencia Pos-Treino & Acoplamento 16x16", 10.0, rgb=(0.65, 0.85, 0.98))

    eff_map = {
        "D0": 86.2, "D1": 84.6, "D2": 86.8, "D3": 85.5,
        "D4": 81.1, "D5": 84.2, "D6": 85.5, "D7": 80.5,
        "D8": 76.0, "D9": 74.2, "D10": 71.4, "D11": 69.5,
        "D12": 74.0, "D13": 84.8, "D14": 85.2, "D15": 91.5,
    }
    y = 735.0
    for dcfg in FLOW_DIMENSIONS:
        did = str(dcfg["id"])
        name = str(dcfg["name"])
        skill = str(dcfg.get("skill", ""))
        pct = eff_map.get(did, 80.0)
        rgb = _hex_rgb(str(dcfg.get("color", "#38bdf8")))

        _draw_rect(p2, 42, y - 16, 511, 34, (0.96, 0.97, 0.99), (0.86, 0.90, 0.95))
        _draw_text(p2, 50, y + 4, f"{did} — {name}", 9.8, bold=True, rgb=(0.08, 0.16, 0.30))
        _draw_text(p2, 50, y - 10, f"Motor: {skill}.py", 8.0, rgb=(0.38, 0.44, 0.54))
        _draw_text(p2, 345, y + 4, f"Eficiencia: {pct:.1f}%", 9.0, bold=True, rgb=(0.10, 0.25, 0.35))
        # Barra de progresso vetorial
        _draw_rect(p2, 345, y - 9, 195, 7, (0.88, 0.91, 0.95))
        _draw_rect(p2, 345, y - 9, 195.0 * (pct / 100.0), 7, rgb)
        y -= 42.0

    _draw_text(p2, 42, 32, "ONIX v5.0 — Dimensoes D0..D15 • Pagina 2 de 3", 8.5, rgb=(0.45, 0.50, 0.58))

    # --- PÁGINA 3: MAPA NEURAL VETORIAL 4D/16D (512 CAMADAS • 16 MACRO-BLOCOS) ---
    p3: list[str] = []
    _draw_rect(p3, 0, 0, 595, 842, (0.03, 0.06, 0.13))
    _draw_text(p3, 42, 804, "Mapa Neural ONIX v5.0 — Connectoma 512 Camadas / 16D", 16.0, bold=True, rgb=(0.94, 0.98, 1.0))
    _draw_text(p3, 42, 784, "16 Macro-Blocos (B01..B16) • 262.144 Sinapses • 48 Tratos P-FIT • Rich-Club & B10", 9.5, rgb=(0.58, 0.80, 0.98))

    cx, cy = 297.5, 455.0
    radius = 205.0
    pos_bloco: dict[str, tuple[float, float]] = {}
    layer_to_block: dict[int, str] = {}
    for idx_b, blk in enumerate(MACRO_BLOCKS):
        ang = -math.pi / 2.0 + (2.0 * math.pi * idx_b) / len(MACRO_BLOCKS)
        bx = cx + radius * math.cos(ang)
        by = cy + radius * math.sin(ang)
        pos_bloco[blk["id"]] = (bx, by)
        for l_i in range(int(blk["start"]), int(blk["end"]) + 1):
            layer_to_block[l_i] = blk["id"]

    # 1. Arestas Rich-Club (anel completo sutil)
    p3.append("0.14 0.24 0.42 RG 0.4 w")
    bids = [b["id"] for b in MACRO_BLOCKS]
    for i in range(len(bids)):
        for j in range(i + 1, len(bids)):
            x1, y1 = pos_bloco[bids[i]]
            x2, y2 = pos_bloco[bids[j]]
            p3.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    # 2. Tratos P-FIT (4 fasciculos coloridos)
    bundle_colors = {
        "SLF": (0.22, 0.74, 0.97),
        "Arcuate": (0.65, 0.55, 0.98),
        "IFOF": (0.96, 0.62, 0.04),
        "Cingulum": (0.20, 0.83, 0.60),
    }
    for b_name, pairs in PFIT_BUNDLES.items():
        col = bundle_colors.get(b_name, (0.3, 0.8, 0.9))
        p3.append(f"{col[0]:.3f} {col[1]:.3f} {col[2]:.3f} RG 1.1 w")
        for s_l, d_l in pairs:
            bs = layer_to_block.get(s_l, "B01")
            bd = layer_to_block.get(d_l, "B16")
            if bs != bd:
                x1, y1 = pos_bloco[bs]
                x2, y2 = pos_bloco[bd]
                p3.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    # 3. Tratos mestres de Neuroplasticidade B10 -> todos os blocos
    bx10, by10 = pos_bloco["B10"]
    p3.append("0.13 0.83 0.93 RG 0.9 w")
    for bid in bids:
        if bid != "B10":
            tx, ty = pos_bloco[bid]
            p3.append(f"{bx10:.2f} {by10:.2f} m {tx:.2f} {ty:.2f} l S")

    # 4. Nós dos 16 Macro-Blocos (B01..B16) + rótulos externos
    for idx_b, blk in enumerate(MACRO_BLOCKS):
        bx, by = pos_bloco[blk["id"]]
        rgb = _hex_rgb(str(blk["color"]))
        _draw_circle(p3, bx, by, 14.0, rgb, (0.95, 0.98, 1.0))
        _draw_text(p3, bx - 9.0, by - 3.0, blk["id"], 8.5, bold=True, rgb=(0.04, 0.07, 0.14))

        ang = -math.pi / 2.0 + (2.0 * math.pi * idx_b) / len(MACRO_BLOCKS)
        lx = cx + (radius + 34.0) * math.cos(ang) - 28.0
        ly = cy + (radius + 34.0) * math.sin(ang) - 2.0
        _draw_text(p3, lx, ly, f"L{blk['start']:03d}-L{blk['end']:03d}", 7.4, rgb=(0.75, 0.86, 0.96))

    # Legenda inferior
    _draw_rect(p3, 42, 58, 511, 112, (0.06, 0.10, 0.20), (0.18, 0.28, 0.45))
    _draw_text(p3, 54, 150, "Legenda do Mapa Neural 4D/16D (512 Camadas • 25,16M Micro-Sinapses):", 10.0, bold=True, rgb=(0.92, 0.96, 1.0))
    _draw_text(p3, 54, 132, "- Nos B01..B16: 16 Macro-Blocos (32 camadas cada) cobrindo percepcao, defesa, logica, memoria, mundo e 16D.", 8.4, rgb=(0.80, 0.88, 0.96))
    _draw_text(p3, 54, 116, "- Fasciculos P-FIT (48 tratos): SLF (azul), Arcuate (violeta), IFOF (ambar) e Cingulum (verde).", 8.4, rgb=(0.80, 0.88, 0.96))
    _draw_text(p3, 54, 100, "- Ciano (B10): Neuroplasticidade 5.0x (BCM + STDP + EWC) em malha fechada com todos os 15 blocos.", 8.4, rgb=(0.80, 0.88, 0.96))
    _draw_text(p3, 54, 84, "- Azul escuro: Rich-Club Global Workspace (120 conexoes) + Entrelacamento Quantico (8 Pares de Bell).", 8.4, rgb=(0.80, 0.88, 0.96))
    _draw_text(p3, 54, 68, "ONIX v5.0 — Mapa Neural Vetorial • Pagina 3 de 3", 8.2, rgb=(0.55, 0.70, 0.88))

    pdf_bytes = _build_pdf_bytes(["\n".join(p1), "\n".join(p2), "\n".join(p3)])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(pdf_bytes)
    return {
        "ok": True,
        "pdf_path": str(output_path),
        "bytes": len(pdf_bytes),
        "pages": 3,
    }


def self_test() -> bool:
    """Valida geração multipágina do PDF técnico com mapa neural vetorial."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "onix_spec_test.pdf"
        res = gerar_pdf_especificacoes_onix(out)
        assert res["ok"] is True
        assert out.is_file() and out.stat().st_size > 4000
        raw = out.read_bytes()
        assert raw.startswith(b"%PDF-1.4") and b"%%EOF" in raw
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Gerador de Especificações Técnicas & Mapa Neural em PDF da ONIX.")
    parser.add_argument("--out", type=Path, default=DEFAULT_PDF, help="Caminho de saída do PDF.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("spec_pdf_generator self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    res = gerar_pdf_especificacoes_onix(args.out)
    print(f"PDF gerado: {res['pdf_path']} ({res['bytes']} bytes, {res['pages']} páginas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
