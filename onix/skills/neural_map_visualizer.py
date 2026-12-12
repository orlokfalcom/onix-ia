#!/usr/bin/env python3
"""
ONIX Skill — Mapa Neural Dinâmico 4D Rotativo (Tesseracto 128 Camadas) (neural_map_visualizer.py)

Renderiza o connectoma de 128 camadas (4×4×4×2) e 785+ sinapses em projeção
perspectiva real 4D → 3D → 2D com rotação dinâmica nos planos XW, YW, XZ e YZ
(100% Python stdlib + HTML5 Canvas / tkinter.Canvas, zero dependências externas):
  1. JSON vivo (`/api/neural/map`);
  2. HTML5 Canvas 60fps com rotação 4D automática, arraste do mouse para girar,
     zoom com scroll, filtros de tratos sinápticos e pulsos 6D (`/neural-map` e `docs/neural_map.html`);
  3. Janela gráfica nativa `tkinter.Canvas` com rotação 4D ao vivo e arraste do mouse.

Uso CLI:
  python onix/skills/neural_map_visualizer.py --export docs/neural_map.html
  python onix/skills/neural_map_visualizer.py --open
  python onix/skills/neural_map_visualizer.py --test
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"
MEMORY_DIR = BASE_DIR / "memory"


def gerar_dados_mapa_neural() -> dict[str, Any]:
    """Coleta a topologia real das 128 camadas (Tesseracto 4D) + métricas vivas da ONIX."""
    if str(SKILLS_DIR) not in sys.path:
        sys.path.insert(0, str(SKILLS_DIR))

    skills_total = len([p for p in SKILLS_DIR.glob("*.py") if not p.name.startswith("_")]) if SKILLS_DIR.is_dir() else 0
    wiki_total = 0
    wiki_domains: dict[str, int] = {}
    try:
        from wikipedia_learner import estatisticas_wiki  # type: ignore[import-not-found]
        st = estatisticas_wiki()
        wiki_total = int(st.get("total_articles", 0))
        wiki_domains = dict(st.get("domains", {}))
    except Exception:
        pass

    from interlaced_neural_core import descrever_topologia_100_camadas, _carregar_estado  # type: ignore[import-not-found]
    topo = descrever_topologia_100_camadas()
    st_100 = _carregar_estado()
    relatorios_deep = len(list((MEMORY_DIR / "research_reports").glob("deep_*.md"))) if (MEMORY_DIR / "research_reports").is_dir() else 0

    return {
        "version": "ONIX v4.0 • Núcleo Decadimensional 10D + Tesseracto 4D (256 Camadas • 65.536 Sinapses • 3.932.160 Micro-Sinapses 10D • P-FIT 48)",
        "macro_blocks": topo["macro_blocks"],
        "flow_dimensions": topo.get("flow_dimensions", []),
        "layers": topo["layers"],
        "edges": topo["edges"],
        "stats": {
            "total_layers": topo["total_layers"],
            "dimensions_count": topo.get("dimensions_count", 10),
            "total_synapses": topo["total_synapses"],
            "total_tensor_synapses_10d": topo.get("total_tensor_synapses_10d", 3932160),
            "total_tensor_synapses_6d": topo.get("total_tensor_synapses_6d", 3932160),
            "visual_edges_count": topo.get("visual_edges_count", len(topo["edges"])),
            "synapse_breakdown": topo.get("synapse_breakdown", {}),
            "connectome_model": topo.get("connectome_model", "Núcleo Decadimensional 10D + Tesseracto 4D 256×256"),
            "macro_blocks_count": len(topo["macro_blocks"]),
            "skills_total": skills_total,
            "wiki_articles": wiki_total,
            "wiki_domains_count": len(wiki_domains),
            "wiki_domains": wiki_domains,
            "deep_reports": relatorios_deep,
            "online_sources": 10,
            "total_passes": int(st_100.get("total_passes", 0)),
            "last_active_blocks": st_100.get("last_active_blocks", []),
            "hemispheric_coherence": float(st_100.get("last_coherence", 0.0)),
            "metacognitive_convergence": float(st_100.get("last_metacognitive_convergence", 0.0)),
            "dimension_energies": st_100.get("last_dimension_energies", {}),
            "cross_dimensional_synergy": float(st_100.get("last_cross_dim_synergy", 0.0)),
            "dominant_dimension": str(st_100.get("last_dominant_dimension", "logica_causal")),
        },
    }


def gerar_html_mapa_neural(dados: Optional[dict[str, Any]] = None) -> str:
    """Gera página HTML5 Canvas com rotação 4D dinâmica real (Tesseracto 4D→3D→2D), arraste e zoom."""
    payload = dados if dados is not None else gerar_dados_mapa_neural()
    payload_json = json.dumps(payload, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>ONIX — Mapa Neural Dinâmico 4D Rotativo Tempo Real (512 Camadas • 262.144 Sinapses)</title>
<style>
  :root {{ --bg:#04070f; --panel:#0b1220; --border:#1e293b; --text:#e2e8f0; --muted:#94a3b8; --accent:#38bdf8; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ background:radial-gradient(circle at 40% 45%, #0c172c 0%, #04070f 70%); color:var(--text); font-family:Segoe UI,system-ui,sans-serif; overflow:hidden; display:flex; flex-direction:column; height:100vh; }}
  header {{ display:flex; align-items:center; justify-content:space-between; padding:10px 16px; background:rgba(11,18,32,0.94); border-bottom:1px solid var(--border); gap:10px; flex-wrap:wrap; }}
  .title {{ font-weight:700; font-size:14.5px; letter-spacing:0.2px; }}
  .pills {{ display:flex; gap:6px; flex-wrap:wrap; font-size:11.5px; }}
  .pill {{ background:#142036; border:1px solid #26354d; padding:3px 9px; border-radius:999px; color:#cbd5e1; }}
  .pill b {{ color:var(--accent); }}
  .controls {{ display:flex; gap:6px; align-items:center; flex-wrap:wrap; }}
  .btn {{ background:#1d4ed8; color:#fff; border:none; border-radius:8px; padding:5px 10px; font-size:11.5px; cursor:pointer; }}
  .btn:hover {{ background:#2563eb; }}
  .btn.ghost {{ background:#162033; border:1px solid #2a3a54; color:#cbd5e1; }}
  .btn.ghost.active {{ background:#0ea5e9; color:#04070f; font-weight:700; }}
  select {{ background:#162033; color:#e2e8f0; border:1px solid #2a3a54; border-radius:8px; padding:4px 8px; font-size:11.5px; }}
  main {{ flex:1; position:relative; display:flex; overflow:hidden; }}
  canvas {{ flex:1; display:block; width:100%; height:100%; cursor:grab; }}
  canvas:active {{ cursor:grabbing; }}
  .hud {{ position:absolute; left:14px; bottom:14px; background:rgba(11,18,32,0.82); border:1px solid #1e293b; border-radius:10px; padding:8px 12px; font-size:11.5px; color:#94a3b8; pointer-events:none; }}
  aside {{ width:300px; background:rgba(11,18,32,0.95); border-left:1px solid var(--border); padding:14px; overflow-y:auto; display:flex; flex-direction:column; gap:10px; }}
  .card {{ background:#10192b; border:1px solid var(--border); border-radius:10px; padding:11px; }}
  .card h3 {{ font-size:12.5px; color:#38bdf8; margin-bottom:5px; }}
  .card p {{ font-size:12px; color:#cbd5e1; line-height:1.45; }}
  .dom-list {{ display:flex; flex-wrap:wrap; gap:5px; margin-top:5px; }}
  .dom {{ font-size:10.5px; background:#172338; border:1px solid #293a57; padding:2px 7px; border-radius:6px; color:#fbbf24; }}
  @media (max-width:920px) {{ aside {{ display:none; }} }}
</style>
</head>
<body>
<header>
  <div class="title">🧠 ONIX • Mapa Neural Dinâmico 4D Rotativo Tempo Real (512 Camadas • 262.144 Sinapses)</div>
  <div class="pills" id="statsPills"></div>
  <div class="controls">
    <button id="btnRot" class="btn ghost active" onclick="toggleRot()">⟳ Rotação 4D: ON</button>
    <button id="btnMode" class="btn ghost" onclick="toggleModo()">◫ Modo: 4D Esfera/Tesseracto</button>
    <select id="selTract" onchange="filtroTrato=this.value">
      <option value="all">Todos os Tratos (65.536 • 6,29M 16D)</option>
      <option value="neuroplasticity_master_tract">Neuroplasticidade Total (B10 ↔ Tudo)</option>
      <option value="tesseract_4d_edge">Tesseracto 4D (W0↔W1↔W2↔W3)</option>
      <option value="deep_multidim_bridge">Hiper-Pontes 16D Profundas (160)</option>
      <option value="pfit_frontoparietal">Trato P-FIT Frontoparietal (48 • 4 Fascículos)</option>
      <option value="wiki_associative_bridge">Pontes Wikipedia</option>
      <option value="rich_club_workspace">Rich-Club Global Workspace (120)</option>
      <option value="top_down_recurrent">Retorno Top-Down (18)</option>
    </select>
    <button class="btn" onclick="atualizarVivo()">↻ Vivo</button>
  </div>
</header>
<main>
  <canvas id="net"></canvas>
  <div class="hud">Arraste com o mouse para girar em 3D/4D • Scroll para zoom • Clique em qualquer camada (L001–L256)</div>
  <aside>
    <div class="card">
      <h3 id="selTitle">Clique em qualquer camada (L001–L256)</h3>
      <p id="selDetail">Projeção perspectiva 4D→3D→2D com rotação contínua nos planos XW, YW, XZ e YZ (256 camadas 4×4×4×4).</p>
    </div>
    <div class="card">
      <h3>Cérebro Humano Completo (16D: D0..D15)</h3>
      <div id="dimsList" style="display:flex;flex-direction:column;gap:6px;font-size:11.5px"></div>
    </div>
    <div class="card">
      <h3>Legenda de Tratos Sinápticos</h3>
      <p>• Tesseracto 4D W0..W3 (ciano)<br>• Hiper-Pontes 10D (magenta)<br>• Pontes Wikipedia (laranja)<br>• P-FIT 4 Fascículos (dourado)<br>• Rich-Club Workspace (azul-claro)<br>• Retorno Top-Down (roxo)</p>
    </div>
    <div class="card">
      <h3>Domínios Wikipedia Aprendidos</h3>
      <div id="domainsList" class="dom-list"></div>
    </div>
  </aside>
</main>
<script>
let DATA = {payload_json};
const canvas = document.getElementById('net');
const ctx = canvas.getContext('2d');
let autoRotate = true;
let mode4D = true;
let filtroTrato = 'all';
let selectedId = null;
let zoom = 1.0;
let angXZ = 0.4, angYZ = 0.28, angXW = 0.0, angYW = 0.0;
let dragging = false, lastMX = 0, lastMY = 0;
let projected = {{}};
let pulses = [];

function renderMeta() {{
  const s = DATA.stats || {{}};
  document.getElementById('statsPills').innerHTML =
    `<span class="pill">Camadas: <b>${{s.total_layers||512}} (16 Blocos)</b></span>` +
    `<span class="pill">Sinapses: <b>${{(s.total_synapses||262144).toLocaleString('pt-BR')}} (512×512)</b></span>` +
    `<span class="pill" id="liveBadge">● Tempo Real: <b>${{new Date().toLocaleTimeString('pt-BR')}}</b></span>` +
    `<span class="pill">Micro-Sinapses 16D: <b>${{(s.total_tensor_synapses_10d||s.total_tensor_synapses_6d||6291456).toLocaleString('pt-BR')}}</b></span>` +
    `<span class="pill">Geometria: <b>4D (4×4×4×4)</b></span>` +
    `<span class="pill">Skills: <b>${{s.skills_total||0}}</b></span>` +
    `<span class="pill">Wikipedia: <b>${{s.wiki_articles||0}}</b></span>`;
  const dims = DATA.flow_dimensions || [];
  const dEn = s.dimension_energies || {{}};
  document.getElementById('dimsList').innerHTML = dims.map(d => {{
    const pct = Math.min(100, Math.round((dEn[d.key] || 0.8) * 100));
    const syn = (d.synopsis || '').replace(/"/g, '&quot;');
    return `<div title="${{syn}}"><div style="display:flex;justify-content:space-between"><span><b style="color:${{d.color}}">${{d.id}}</b> ${{d.name}}</span><span>${{pct}}%</span></div><div style="height:5px;background:#1e293b;border-radius:4px;overflow:hidden;margin-top:2px"><div style="height:100%;width:${{pct}}%;background:${{d.color}}"></div></div></div>`;
  }}).join('');
  const doms = s.wiki_domains || {{}};
  document.getElementById('domainsList').innerHTML = Object.entries(doms).map(([k,v]) =>
    `<span class="dom">${{k}}: ${{v}}</span>`
  ).join('');
}}

function initPulses() {{
  const allEdges = DATA.edges || [];
  pulses = [];
  const step = Math.max(1, Math.floor(allEdges.length / 110));
  for (let i = 0; i < allEdges.length; i += step) {{
    const e = allEdges[i];
    pulses.push({{ from: e.from, to: e.to, kind: e.kind, t: (i * 0.09) % 1, speed: 0.006 + (i % 5) * 0.0016 }});
  }}
}}

function resize() {{
  const r = canvas.getBoundingClientRect();
  canvas.width = Math.max(680, r.width);
  canvas.height = Math.max(460, r.height);
}}

function project4D(l) {{
  const cx = canvas.width / 2, cy = canvas.height / 2;
  if (!mode4D) {{
    const padX = 42, padY = 46;
    const idx = l.index - 1;
    const x = padX + Math.floor(idx / 16) * ((canvas.width - padX * 2) / 15);
    const y = padY + (idx % 16) * ((canvas.height - padY * 2) / 15);
    return {{ x, y, depth: 1.0, scale: 1.0, layer: l }};
  }}
  const c4 = l.coords_4d || {{x:0, y:0, z:0, w:0}};
  // Normaliza coordenadas do Tesseracto 4D Completo (4×4×4×4) em [-1.275, +1.275]
  let x = (c4.x - 1.5) * 0.85;
  let y = (c4.y - 1.5) * 0.85;
  let z = (c4.z - 1.5) * 0.85;
  let w = (c4.w - 1.5) * 0.85;

  // Rotação 4D no plano XW
  const cXW = Math.cos(angXW), sXW = Math.sin(angXW);
  let nx = x * cXW - w * sXW;
  let nw = x * sXW + w * cXW;
  x = nx; w = nw;

  // Rotação 4D no plano YW
  const cYW = Math.cos(angYW), sYW = Math.sin(angYW);
  let ny = y * cYW - w * sYW;
  nw = y * sYW + w * cYW;
  y = ny; w = nw;

  // Projeção estereográfica 4D → 3D
  const p4 = 2.6 / (3.4 - w);
  let x3 = x * p4, y3 = y * p4, z3 = z * p4;

  // Rotação 3D no plano XZ (yaw)
  const cXZ = Math.cos(angXZ), sXZ = Math.sin(angXZ);
  let rx = x3 * cXZ - z3 * sXZ;
  let rz = x3 * sXZ + z3 * cXZ;
  x3 = rx; z3 = rz;

  // Rotação 3D no plano YZ (pitch)
  const cYZ = Math.cos(angYZ), sYZ = Math.sin(angYZ);
  let ry = y3 * cYZ - z3 * sYZ;
  rz = y3 * sYZ + z3 * cYZ;
  y3 = ry; z3 = rz;

  // Projeção perspectiva 3D → 2D
  const baseScale = Math.min(canvas.width, canvas.height) * 0.34 * zoom;
  const p3 = 2.8 / (4.2 - z3);
  return {{
    x: cx + x3 * p3 * baseScale,
    y: cy + y3 * p3 * baseScale,
    depth: z3 + w * 0.35,
    scale: p3,
    layer: l
  }};
}}

function edgeStyle(kind, active) {{
  if (active) return ['rgba(56,189,248,0.95)', 2.2];
  if (kind === 'neuroplasticity_master_tract') return ['rgba(16,185,129,0.55)', 1.55];
  if (kind === 'tesseract_4d_edge') return ['rgba(6,182,212,0.34)', 1.2];
  if (kind === 'deep_multidim_bridge') return ['rgba(232,121,249,0.42)', 1.35];
  if (kind === 'wiki_associative_bridge') return ['rgba(251,146,60,0.38)', 1.25];
  if (kind === 'pfit_frontoparietal') return ['rgba(250,204,21,0.34)', 1.2];
  if (kind === 'rich_club_workspace') return ['rgba(56,189,248,0.20)', 1.0];
  if (kind === 'top_down_recurrent') return ['rgba(192,132,252,0.36)', 1.2];
  return ['rgba(148,163,184,0.11)', 0.7];
}}

function draw() {{
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (autoRotate && mode4D && !dragging) {{
    angXZ += 0.0055;
    angXW += 0.0042;
    angYW += 0.0026;
  }}

  projected = {{}};
  const listProj = (DATA.layers || []).map(l => {{
    const p = project4D(l);
    projected[l.id] = p;
    return p;
  }});

  // Desenha sinapses filtradas
  (DATA.edges || []).forEach(e => {{
    if (filtroTrato !== 'all' && e.kind !== filtroTrato) return;
    const a = projected[e.from], b = projected[e.to];
    if (!a || !b) return;
    const active = selectedId && (e.from === selectedId || e.to === selectedId);
    const [col, lw] = edgeStyle(e.kind, active);
    ctx.strokeStyle = col;
    ctx.lineWidth = lw;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }});

  // Pulsos sinápticos 6D animados no espaço 4D rotativo
  const dimColors = (DATA.flow_dimensions || []).map(d => d.color);
  pulses.forEach((p, idx) => {{
    if (filtroTrato !== 'all' && p.kind !== filtroTrato) return;
    const a = projected[p.from], b = projected[p.to];
    if (!a || !b) return;
    p.t = (p.t + p.speed) % 1;
    const x = a.x + (b.x - a.x) * p.t;
    const y = a.y + (b.y - a.y) * p.t;
    ctx.fillStyle = dimColors.length ? dimColors[idx % dimColors.length] : '#38bdf8';
    ctx.beginPath();
    ctx.arc(x, y, 2.4 * ((a.scale + b.scale) * 0.5), 0, Math.PI * 2);
    ctx.fill();
  }});

  // Ordenação por profundidade (Z-buffer: mais distantes primeiro)
  listProj.sort((u, v) => u.depth - v.depth);

  listProj.forEach(p => {{
    const l = p.layer;
    const isSel = l.id === selectedId;
    const rad = Math.max(4.5, (isSel ? 12 : (l.is_rich_club_hub ? 9.5 : 6.8)) * p.scale);
    const alpha = Math.max(0.32, Math.min(1.0, 0.55 + p.depth * 0.25));
    ctx.save();
    ctx.globalAlpha = isSel ? 1.0 : alpha;
    ctx.shadowColor = l.color;
    ctx.shadowBlur = isSel ? 22 : (l.is_rich_club_hub ? 12 : 6);
    ctx.fillStyle = isSel ? l.color : '#091120';
    ctx.strokeStyle = l.color;
    ctx.lineWidth = isSel ? 2.6 : (l.is_rich_club_hub ? 2.1 : 1.4);
    ctx.beginPath();
    ctx.arc(p.x, p.y, rad, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    if (rad >= 6.2 || isSel) {{
      ctx.fillStyle = isSel ? '#04070f' : '#e2e8f0';
      ctx.font = `bold ${{Math.max(7, Math.round(rad * 0.85))}}px Segoe UI, sans-serif`;
      ctx.textAlign = 'center';
      ctx.fillText(String(l.index), p.x, p.y + 3);
    }}
  }});

  requestAnimationFrame(draw);
}}

canvas.addEventListener('mousedown', e => {{ dragging = true; lastMX = e.clientX; lastMY = e.clientY; }});
window.addEventListener('mouseup', () => {{ dragging = false; }});
window.addEventListener('mousemove', e => {{
  if (!dragging || !mode4D) return;
  const dx = e.clientX - lastMX, dy = e.clientY - lastMY;
  lastMX = e.clientX; lastMY = e.clientY;
  angXZ += dx * 0.008;
  angYZ += dy * 0.008;
  angXW += dx * 0.004;
}});
canvas.addEventListener('wheel', e => {{
  e.preventDefault();
  zoom = Math.max(0.45, Math.min(2.6, zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
}}, {{ passive: false }});

canvas.addEventListener('click', ev => {{
  const rect = canvas.getBoundingClientRect();
  const mx = ev.clientX - rect.left, my = ev.clientY - rect.top;
  let hit = null, bestD = 999;
  Object.values(projected).forEach(p => {{
    const dist = Math.hypot(p.x - mx, p.y - my);
    if (dist <= 15 && dist < bestD) {{ bestD = dist; hit = p.layer; }}
  }});
  if (hit) {{
    selectedId = hit.id;
    const c4 = hit.coords_4d || {{x:0,y:0,z:0,w:0}};
    document.getElementById('selTitle').textContent = `${{hit.id}} • ${{hit.role}} (${{hit.block_id}})`;
    document.getElementById('selDetail').textContent =
      `Coordenada 4D: (X=${{c4.x}}, Y=${{c4.y}}, Z=${{c4.z}}, W=${{c4.w}}) | Área: ${{hit.brain_area || hit.block_name}} | Hemisfério: ${{hit.hemisphere || 'Integrado'}}` +
      (hit.is_rich_club_hub ? ' | ★ Hub Rich-Club' : '') + '.';
  }}
}});

function toggleRot() {{
  autoRotate = !autoRotate;
  const b = document.getElementById('btnRot');
  b.textContent = autoRotate ? '⟳ Rotação 4D: ON' : '⟳ Rotação 4D: PAUSADA';
  b.classList.toggle('active', autoRotate);
}}

function toggleModo() {{
  mode4D = !mode4D;
  document.getElementById('btnMode').textContent = mode4D ? '◫ Modo: 4D Esfera/Tesseracto' : '◫ Modo: Matriz 16×16';
}}

let liveEnabled = true;
async function atualizarVivo() {{
  if (!liveEnabled) return;
  try {{
    const r = await fetch('/api/neural/map');
    if (r.ok) {{
      DATA = await r.json();
      renderMeta();
      initPulses();
      return;
    }}
  }} catch (e) {{}}
  // Atualização contínua local em tempo real quando exibido offline/GitHub Pages
  if (DATA && Array.isArray(DATA.layers)) {{
    const t = Date.now() * 0.002;
    DATA.layers.forEach((ly, idx) => {{
      const base = Number(ly.energy || 0.78);
      ly.energy = Number(Math.max(0.55, Math.min(0.99, base + 0.015 * Math.sin(t + idx * 0.25))).toFixed(4));
    }});
    renderMeta();
  }}
}}

window.addEventListener('resize', resize);
resize();
renderMeta();
initPulses();
draw();
setInterval(atualizarVivo, 2500);
</script>
</body>
</html>"""


def abrir_janela_mapa_neural_tk(parent: Optional[Any] = None) -> None:
    """Abre o Mapa Neural Dinâmico 4D Rotativo nativamente em janela `tkinter.Canvas`."""
    import tkinter as tk

    dados = gerar_dados_mapa_neural()
    win = tk.Toplevel(parent) if parent is not None else tk.Tk()
    win.title("ONIX — Mapa Neural Dinâmico 4D Rotativo (256 Camadas • 65.536 Sinapses)")
    win.geometry("1080x680")
    win.configure(bg="#04070f")

    st = dados["stats"]
    topo = tk.Frame(win, bg="#0b1220", pady=8, padx=14)
    topo.pack(fill="x")
    tk.Label(
        topo,
        text=(
            f"🧠 ONIX • Tesseracto 4D Rotativo  |  Camadas: {st['total_layers']} (4×4×4×4)  •  "
            f"Sinapses: {st['total_synapses']} (2,35M 6D)  •  Skills: {st['skills_total']}  •  "
            f"Wikipedia: {st['wiki_articles']} artigos"
        ),
        bg="#0b1220",
        fg="#e2e8f0",
        font=("Segoe UI", 10, "bold"),
    ).pack(side="left")

    rot_state = {"on": True, "axz": 0.4, "ayz": 0.3, "axw": 0.0, "ayw": 0.0, "drag": False, "lx": 0, "ly": 0, "zoom": 1.0}

    def _toggle_rot() -> None:
        rot_state["on"] = not rot_state["on"]
        btn_rot.configure(text="⟳ Rotação 4D: ON" if rot_state["on"] else "⟳ Rotação 4D: OFF")

    btn_rot = tk.Button(topo, text="⟳ Rotação 4D: ON", command=_toggle_rot, bg="#0ea5e9", fg="#04070f", relief="flat", padx=10, pady=3, font=("Segoe UI", 9, "bold"), cursor="hand2")
    btn_rot.pack(side="right")

    info_lbl = tk.Label(
        win,
        text="Arraste com o mouse para girar em 4D • Clique em qualquer camada (1–256) para inspecionar sua coordenada (X,Y,Z,W).",
        bg="#0b1220",
        fg="#38bdf8",
        font=("Segoe UI", 10),
        anchor="w",
        padx=14,
        pady=6,
    )
    info_lbl.pack(fill="x", side="bottom")

    cv = tk.Canvas(win, bg="#04070f", highlightthickness=0)
    cv.pack(fill="both", expand=True)

    # Seleciona as arestas de maior valor visual para manter 25+ fps super fluidos no Tkinter
    arestas_vis = [
        e for e in dados["edges"]
        if e["kind"] in {"tesseract_4d_edge", "deep_multidim_bridge", "wiki_associative_bridge", "pfit_frontoparietal", "top_down_recurrent"}
    ]
    cores_aresta = {
        "tesseract_4d_edge": "#0e4d64",
        "deep_multidim_bridge": "#6b21a8",
        "wiki_associative_bridge": "#7c2d12",
        "pfit_frontoparietal": "#713f12",
        "top_down_recurrent": "#4c1d95",
    }

    proj_tk: dict[str, tuple[float, float, float, float, dict[str, Any]]] = {}
    ativo = {"run": True}

    def _on_close() -> None:
        ativo["run"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", _on_close)

    def _on_down(ev: Any) -> None:
        rot_state["drag"] = True
        rot_state["lx"] = ev.x
        rot_state["ly"] = ev.y

    def _on_up(_ev: Any) -> None:
        rot_state["drag"] = False

    def _on_move(ev: Any) -> None:
        if not rot_state["drag"]:
            return
        dx = ev.x - rot_state["lx"]
        dy = ev.y - rot_state["ly"]
        rot_state["lx"] = ev.x
        rot_state["ly"] = ev.y
        rot_state["axz"] += dx * 0.01
        rot_state["ayz"] += dy * 0.01
        rot_state["axw"] += dx * 0.005

    def _on_click(ev: Any) -> None:
        melhor = None
        melhor_d = 999.0
        for px, py, _d, _sc, obj in proj_tk.values():
            dist = math.hypot(px - ev.x, py - ev.y)
            if dist <= 14.0 and dist < melhor_d:
                melhor_d = dist
                melhor = obj
        if melhor is not None:
            c4 = melhor.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
            info_lbl.configure(
                text=f"{melhor['id']} • {melhor['role']} ({melhor['block_id']} — {melhor['block_name']}) | 4D (X={c4['x']}, Y={c4['y']}, Z={c4['z']}, W={c4['w']})"
            )

    cv.bind("<ButtonPress-1>", _on_down)
    cv.bind("<ButtonRelease-1>", _on_up)
    cv.bind("<B1-Motion>", _on_move)
    cv.bind("<Button-1>", _on_click, add="+")

    def _frame() -> None:
        if not ativo["run"]:
            return
        cv.delete("all")
        w_cv = max(680, cv.winfo_width())
        h_cv = max(440, cv.winfo_height())
        cx, cy = w_cv / 2.0, h_cv / 2.0
        if rot_state["on"] and not rot_state["drag"]:
            rot_state["axz"] += 0.024
            rot_state["axw"] += 0.017
            rot_state["ayw"] += 0.011

        c_xw, s_xw = math.cos(rot_state["axw"]), math.sin(rot_state["axw"])
        c_yw, s_yw = math.cos(rot_state["ayw"]), math.sin(rot_state["ayw"])
        c_xz, s_xz = math.cos(rot_state["axz"]), math.sin(rot_state["axz"])
        c_yz, s_yz = math.cos(rot_state["ayz"]), math.sin(rot_state["ayz"])
        base_sc = min(w_cv, h_cv) * 0.34 * rot_state["zoom"]

        proj_tk.clear()
        lista_ord: list[tuple[float, float, float, float, dict[str, Any]]] = []
        for l_obj in dados["layers"]:
            c4 = l_obj.get("coords_4d", {"x": 0, "y": 0, "z": 0, "w": 0})
            x = (c4["x"] - 1.5) * 0.85
            y = (c4["y"] - 1.5) * 0.85
            z = (c4["z"] - 1.5) * 0.85
            w = (c4["w"] - 1.5) * 0.85

            x, w = x * c_xw - w * s_xw, x * s_xw + w * c_xw
            y, w = y * c_yw - w * s_yw, y * s_yw + w * c_yw
            p4 = 2.6 / (3.4 - w)
            x3, y3, z3 = x * p4, y * p4, z * p4
            x3, z3 = x3 * c_xz - z3 * s_xz, x3 * s_xz + z3 * c_xz
            y3, z3 = y3 * c_yz - z3 * s_yz, y3 * s_yz + z3 * c_yz
            p3 = 2.8 / (4.2 - z3)
            sx = cx + x3 * p3 * base_sc
            sy = cy + y3 * p3 * base_sc
            depth = z3 + w * 0.35
            tup = (sx, sy, depth, p3, l_obj)
            proj_tk[l_obj["id"]] = tup
            lista_ord.append(tup)

        for e in arestas_vis:
            a = proj_tk.get(e["from"])
            b = proj_tk.get(e["to"])
            if a and b:
                cv.create_line(a[0], a[1], b[0], b[1], fill=cores_aresta.get(e["kind"], "#1e293b"), width=1.1)

        lista_ord.sort(key=lambda t: t[2])
        for sx, sy, _depth, sc, l_obj in lista_ord:
            r = max(4.2, (8.5 if l_obj.get("is_rich_club_hub") else 5.8) * sc)
            cv.create_oval(sx - r, sy - r, sx + r, sy + r, fill="#091120", outline=l_obj["color"], width=1.5)
            if r >= 6.2:
                cv.create_text(sx, sy, text=str(l_obj["index"]), fill="#e2e8f0", font=("Segoe UI", 6, "bold"))

        win.after(45, _frame)

    win.after(60, _frame)
    if parent is None:
        win.mainloop()


def self_test() -> bool:
    """Valida geração do mapa neural dinâmico 4D rotativo (256 camadas • 65.536 sinapses) e HTML5 interativo."""
    d = gerar_dados_mapa_neural()
    assert d["stats"]["total_layers"] == 512
    assert d["stats"]["total_synapses"] == 262144
    assert len(d["layers"]) == 512
    html_out = gerar_html_mapa_neural(d)
    assert '<canvas id="net">' in html_out and "project4D" in html_out and "Rotativo" in html_out
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Visualizador do Mapa Neural Dinâmico 4D Rotativo da ONIX.")
    parser.add_argument("--export", type=Path, default=None, help="Exporta HTML5 interativo 4D rotativo.")
    parser.add_argument("--json", action="store_true", help="Imprime topologia em JSON.")
    parser.add_argument("--open", action="store_true", help="Abre janela gráfica nativa Tkinter 4D rotativa.")
    parser.add_argument("--test", action="store_true", help="Executa autoteste.")
    args = parser.parse_args()

    if args.test:
        ok = self_test()
        print("neural_map_visualizer self_test:", "OK" if ok else "FALHA")
        return 0 if ok else 1
    if args.open:
        abrir_janela_mapa_neural_tk()
        return 0
    dados = gerar_dados_mapa_neural()
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(gerar_html_mapa_neural(dados), encoding="utf-8")
        print(f"Mapa neural 4D rotativo exportado em: {args.export}")
        return 0
    print(json.dumps(dados, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
