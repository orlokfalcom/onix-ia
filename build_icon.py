#!/usr/bin/env python3
"""
ONIX v6.0 — Gerador Oficial de Ícones do Sistema (build_icon.py)

Gera de forma 100% determinística e sem dependências externas:
  - `onix/assets/onix_icon.svg` : ícone vetorial escalável (Web / Favicon / Docs)
  - `onix/assets/onix_icon.png` : ícone rasterizado 512x512 RGBA com anti-aliasing GDI+
  - `onix/assets/onix_icon.ico` : ícone Windows multi-resolução (16, 32, 48, 64, 128, 256 px)
                                  compatível com `csc.exe /win32icon:`, Explorer e Tkinter.

Uso:
  py -3 build_icon.py
"""

from __future__ import annotations

import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "onix" / "assets"
SVG_PATH = ASSETS_DIR / "onix_icon.svg"
PNG_PATH = ASSETS_DIR / "onix_icon.png"
ICO_PATH = ASSETS_DIR / "onix_icon.ico"

SVG_CONTENT = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <radialGradient id="bgGlow" cx="50%" cy="42%" r="65%">
      <stop offset="0%" stop-color="#13223f"/>
      <stop offset="55%" stop-color="#0a1120"/>
      <stop offset="100%" stop-color="#050811"/>
    </radialGradient>
    <linearGradient id="borderGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.75"/>
      <stop offset="50%" stop-color="#8b5cf6" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.80"/>
    </linearGradient>
    <linearGradient id="neuralGrad" x1="15%" y1="10%" x2="85%" y2="90%">
      <stop offset="0%" stop-color="#22d3ee"/>
      <stop offset="52%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#a855f7"/>
    </linearGradient>
    <linearGradient id="obsidianCore" x1="20%" y1="10%" x2="80%" y2="90%">
      <stop offset="0%" stop-color="#1e293b"/>
      <stop offset="48%" stop-color="#0b1222"/>
      <stop offset="100%" stop-color="#020617"/>
    </linearGradient>
    <radialGradient id="corePulse" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e0f2fe"/>
      <stop offset="38%" stop-color="#22d3ee"/>
      <stop offset="100%" stop-color="#06b6d4" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <!-- Base rounded-square obsidian -->
  <rect x="20" y="20" width="472" height="472" rx="108" fill="url(#bgGlow)" stroke="url(#borderGrad)" stroke-width="10"/>

  <!-- Halo neural externo -->
  <circle cx="256" cy="256" r="176" fill="none" stroke="url(#neuralGrad)" stroke-width="6" stroke-opacity="0.32"/>

  <!-- Hexagono externo (anel neural estilizado O) -->
  <polygon points="256,80 408,168 408,344 256,432 104,344 104,168"
           fill="url(#obsidianCore)" stroke="url(#neuralGrad)" stroke-width="18" stroke-linejoin="round"/>

  <!-- Faceta superior vitrea da gema Onix -->
  <polygon points="256,88 400,171 256,256 112,171" fill="#38bdf8" fill-opacity="0.10"/>

  <!-- Conectividade interna 4D / Tesseracto -->
  <g stroke="url(#neuralGrad)" stroke-width="7" stroke-opacity="0.72" stroke-linecap="round">
    <line x1="256" y1="80" x2="256" y2="164"/>
    <line x1="408" y1="168" x2="336" y2="210"/>
    <line x1="408" y1="344" x2="336" y2="302"/>
    <line x1="256" y1="432" x2="256" y2="348"/>
    <line x1="104" y1="344" x2="176" y2="302"/>
    <line x1="104" y1="168" x2="176" y2="210"/>
  </g>

  <!-- Hexagono interno (nucleo 16D) -->
  <polygon points="256,164 336,210 336,302 256,348 176,302 176,210"
           fill="#070d1a" stroke="url(#neuralGrad)" stroke-width="12" stroke-linejoin="round"/>

  <!-- 6 Nos sinapticos luminosos nos vertices -->
  <g>
    <circle cx="256" cy="80" r="16" fill="#22d3ee" stroke="#060a14" stroke-width="5"/>
    <circle cx="408" cy="168" r="16" fill="#38bdf8" stroke="#060a14" stroke-width="5"/>
    <circle cx="408" cy="344" r="16" fill="#818cf8" stroke="#060a14" stroke-width="5"/>
    <circle cx="256" cy="432" r="16" fill="#a855f7" stroke="#060a14" stroke-width="5"/>
    <circle cx="104" cy="344" r="16" fill="#818cf8" stroke="#060a14" stroke-width="5"/>
    <circle cx="104" cy="168" r="16" fill="#22d3ee" stroke="#060a14" stroke-width="5"/>
  </g>

  <!-- Pulso central Onix -->
  <circle cx="256" cy="256" r="64" fill="url(#corePulse)"/>
  <circle cx="256" cy="256" r="24" fill="#e0f2fe" stroke="#06b6d4" stroke-width="6"/>
</svg>
"""

CSHARP_RENDERER = r'''
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;

namespace OnixIconRenderer
{
    internal static class Program
    {
        private static GraphicsPath RoundedRect(RectangleF bounds, float radius)
        {
            float d = radius * 2f;
            var path = new GraphicsPath();
            path.AddArc(bounds.X, bounds.Y, d, d, 180, 90);
            path.AddArc(bounds.Right - d, bounds.Y, d, d, 270, 90);
            path.AddArc(bounds.Right - d, bounds.Bottom - d, d, d, 0, 90);
            path.AddArc(bounds.X, bounds.Bottom - d, d, d, 90, 90);
            path.CloseFigure();
            return path;
        }

        private static PointF[] HexPoints(float cx, float cy, float r)
        {
            var pts = new PointF[6];
            for (int i = 0; i < 6; i++)
            {
                double ang = (Math.PI / 180.0) * (60.0 * i - 90.0);
                pts[i] = new PointF(cx + (float)(r * Math.Cos(ang)), cy + (float)(r * Math.Sin(ang)));
            }
            return pts;
        }

        private static Bitmap RenderIcon(int size)
        {
            // Renderiza em 512px e faz downsample de alta qualidade para nitidez perfeita em 16px/32px
            int canvas = 512;
            var hi = new Bitmap(canvas, canvas, PixelFormat.Format32bppArgb);
            using (var g = Graphics.FromImage(hi))
            {
                g.SmoothingMode = SmoothingMode.HighQuality;
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                g.CompositingQuality = CompositingQuality.HighQuality;
                g.Clear(Color.Transparent);

                // 1. Base rounded-square obsidiana com brilho radial
                var rect = new RectangleF(20, 20, 472, 472);
                using (var basePath = RoundedRect(rect, 108))
                using (var bgBrush = new PathGradientBrush(basePath))
                {
                    bgBrush.CenterPoint = new PointF(256, 210);
                    bgBrush.CenterColor = Color.FromArgb(255, 22, 38, 72);
                    bgBrush.SurroundColors = new[] { Color.FromArgb(255, 6, 10, 20) };
                    g.FillPath(bgBrush, basePath);

                    using (var borderBrush = new LinearGradientBrush(
                        new PointF(20, 20), new PointF(492, 492),
                        Color.FromArgb(215, 56, 189, 248),
                        Color.FromArgb(215, 168, 85, 247)))
                    using (var borderPen = new Pen(borderBrush, 12f))
                    {
                        g.DrawPath(borderPen, basePath);
                    }
                }

                // 2. Halo orbital externo
                using (var haloPen = new Pen(Color.FromArgb(75, 34, 211, 238), 7f))
                {
                    g.DrawEllipse(haloPen, 256 - 178, 256 - 178, 356, 356);
                }

                PointF[] outerHex = HexPoints(256, 256, 174);
                PointF[] innerHex = HexPoints(256, 256, 92);

                // 3. Preenchimento gema Onix + faceta vitrea
                using (var coreBrush = new LinearGradientBrush(
                    new PointF(100, 80), new PointF(412, 432),
                    Color.FromArgb(255, 30, 41, 66),
                    Color.FromArgb(255, 4, 8, 20)))
                {
                    g.FillPolygon(coreBrush, outerHex);
                }

                using (var facetBrush = new SolidBrush(Color.FromArgb(30, 56, 189, 248)))
                {
                    g.FillPolygon(facetBrush, new[] { outerHex[0], outerHex[1], new PointF(256, 256), outerHex[5] });
                }

                // 4. Tratos neurais radiais 4D/16D
                using (var neuralBrush = new LinearGradientBrush(
                    new PointF(80, 80), new PointF(432, 432),
                    Color.FromArgb(255, 34, 211, 238),
                    Color.FromArgb(255, 168, 85, 247)))
                {
                    using (var spokePen = new Pen(neuralBrush, 9f))
                    {
                        spokePen.StartCap = LineCap.Round;
                        spokePen.EndCap = LineCap.Round;
                        for (int i = 0; i < 6; i++)
                            g.DrawLine(spokePen, outerHex[i], innerHex[i]);
                    }

                    // Hexagono externo brilhante
                    using (var outerPen = new Pen(neuralBrush, size <= 32 ? 26f : 19f))
                    {
                        outerPen.LineJoin = LineJoin.Round;
                        g.DrawPolygon(outerPen, outerHex);
                    }

                    // Hexagono interno
                    using (var innerFill = new SolidBrush(Color.FromArgb(255, 7, 13, 28)))
                        g.FillPolygon(innerFill, innerHex);
                    using (var innerPen = new Pen(neuralBrush, size <= 32 ? 18f : 13f))
                    {
                        innerPen.LineJoin = LineJoin.Round;
                        g.DrawPolygon(innerPen, innerHex);
                    }
                }

                // 5. 6 nos sinapticos luminosos nos vertices
                Color[] nodeColors = {
                    Color.FromArgb(255, 34, 211, 238),
                    Color.FromArgb(255, 56, 189, 248),
                    Color.FromArgb(255, 129, 140, 248),
                    Color.FromArgb(255, 168, 85, 247),
                    Color.FromArgb(255, 129, 140, 248),
                    Color.FromArgb(255, 34, 211, 238)
                };
                float nodeR = size <= 32 ? 22f : 17f;
                for (int i = 0; i < 6; i++)
                {
                    var p = outerHex[i];
                    using (var b = new SolidBrush(nodeColors[i]))
                    using (var rim = new Pen(Color.FromArgb(255, 6, 10, 20), 6f))
                    {
                        g.FillEllipse(b, p.X - nodeR, p.Y - nodeR, nodeR * 2, nodeR * 2);
                        g.DrawEllipse(rim, p.X - nodeR, p.Y - nodeR, nodeR * 2, nodeR * 2);
                    }
                }

                // 6. Nucleo central luminoso
                using (var glowPath = new GraphicsPath())
                {
                    glowPath.AddEllipse(256 - 68, 256 - 68, 136, 136);
                    using (var glowBrush = new PathGradientBrush(glowPath))
                    {
                        glowBrush.CenterColor = Color.FromArgb(230, 186, 230, 253);
                        glowBrush.SurroundColors = new[] { Color.FromArgb(0, 6, 182, 212) };
                        g.FillEllipse(glowBrush, 256 - 68, 256 - 68, 136, 136);
                    }
                }
                float coreR = size <= 32 ? 32f : 25f;
                using (var cb = new SolidBrush(Color.FromArgb(255, 224, 242, 254)))
                using (var cp = new Pen(Color.FromArgb(255, 6, 182, 212), 7f))
                {
                    g.FillEllipse(cb, 256 - coreR, 256 - coreR, coreR * 2, coreR * 2);
                    g.DrawEllipse(cp, 256 - coreR, 256 - coreR, coreR * 2, coreR * 2);
                }
            }

            if (size == canvas) return hi;

            var scaled = new Bitmap(size, size, PixelFormat.Format32bppArgb);
            using (var gs = Graphics.FromImage(scaled))
            {
                gs.SmoothingMode = SmoothingMode.HighQuality;
                gs.InterpolationMode = InterpolationMode.HighQualityBicubic;
                gs.PixelOffsetMode = PixelOffsetMode.HighQuality;
                gs.CompositingQuality = CompositingQuality.HighQuality;
                gs.DrawImage(hi, new Rectangle(0, 0, size, size), new Rectangle(0, 0, canvas, canvas), GraphicsUnit.Pixel);
            }
            hi.Dispose();
            return scaled;
        }

        private static int Main(string[] args)
        {
            if (args.Length < 1) return 1;
            string outDir = args[0];
            Directory.CreateDirectory(outDir);
            int[] sizes = { 16, 32, 48, 64, 128, 256, 512 };
            foreach (int s in sizes)
            {
                using (var bmp = RenderIcon(s))
                {
                    bmp.Save(Path.Combine(outDir, "onix_" + s + ".png"), ImageFormat.Png);
                }
            }
            return 0;
        }
    }
}
'''


def _encontrar_csc() -> Path:
    for cand in (
        Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
    ):
        if cand.is_file():
            return cand
    found = shutil.which("csc")
    if found:
        return Path(found)
    raise FileNotFoundError("csc.exe (.NET Framework) não encontrado.")


def _empacotar_ico_multi_resolucao(pngs_por_tamanho: list[tuple[int, bytes]], destino: Path) -> None:
    """Cria arquivo `.ico` oficial Windows embutindo frames PNG (16..256 px) 100% Python stdlib."""
    count = len(pngs_por_tamanho)
    header = struct.pack("<HHH", 0, 1, count)  # Reserved=0, Type=1 (ICO), Count=N
    offset = 6 + 16 * count
    entries: list[bytes] = []
    blobs: list[bytes] = []
    for size, data in pngs_por_tamanho:
        dim = 0 if size >= 256 else size
        entries.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        blobs.append(data)
        offset += len(data)
    destino.write_bytes(header + b"".join(entries) + b"".join(blobs))


def gerar_icones() -> dict[str, str]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    SVG_PATH.write_text(SVG_CONTENT.strip() + "\n", encoding="utf-8")

    if os.name != "nt":
        raise RuntimeError("A renderização PNG/ICO via GDI+ requer Windows.")

    csc = _encontrar_csc()
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        src = td / "OnixIconRenderer.cs"
        exe = td / "OnixIconRenderer.exe"
        out_dir = td / "pngs"
        src.write_text(CSHARP_RENDERER, encoding="utf-8")
        proc = subprocess.run(
            [str(csc), "/nologo", "/optimize+", "/target:exe", "/r:System.Drawing.dll", f"/out:{exe}", str(src)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Erro ao compilar renderizador de ícone:\n{proc.stdout}\n{proc.stderr}")

        run_p = subprocess.run([str(exe), str(out_dir)], capture_output=True, text=True, check=False)
        if run_p.returncode != 0:
            raise RuntimeError(f"Erro ao renderizar PNGs:\n{run_p.stdout}\n{run_p.stderr}")

        shutil.copy2(out_dir / "onix_512.png", PNG_PATH)
        frames = [(s, (out_dir / f"onix_{s}.png").read_bytes()) for s in (16, 32, 48, 64, 128, 256)]
        _empacotar_ico_multi_resolucao(frames, ICO_PATH)

    return {
        "svg": str(SVG_PATH),
        "png": str(PNG_PATH),
        "ico": str(ICO_PATH),
        "ico_sha256": hashlib.sha256(ICO_PATH.read_bytes()).hexdigest()[:16],
    }


if __name__ == "__main__":
    res = gerar_icones()
    print(f"[OK] Ícones ONIX v6.0 gerados em {ASSETS_DIR}:")
    print(f"     SVG: {SVG_PATH} ({SVG_PATH.stat().st_size / 1024:.1f} KB)")
    print(f"     PNG: {PNG_PATH} ({PNG_PATH.stat().st_size / 1024:.1f} KB)")
    print(f"     ICO: {ICO_PATH} ({ICO_PATH.stat().st_size / 1024:.1f} KB | SHA-256: {res['ico_sha256']}...)")
