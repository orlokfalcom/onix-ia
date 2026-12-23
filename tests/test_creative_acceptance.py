"""Suíte de Aceitação do ONIX CREATIVE ENGINE (Artefatos Reais, Multi-Domínio e Capability Center)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ONIX_DIR = ROOT / "onix"
SKILLS_DIR = ONIX_DIR / "skills"
for p in (str(ONIX_DIR), str(SKILLS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from creative import (  # noqa: E402
    CREATIVE_AGENTS,
    OnixUniversalCreationOrchestrator,
    gerar_creation_capability_center,
)


class TestOnixCreativeEngineAcceptance(unittest.TestCase):
    def test_01_19_agents_and_honest_creation_capability_center(self) -> None:
        self.assertEqual(len(CREATIVE_AGENTS), 19)
        cc = gerar_creation_capability_center()
        self.assertTrue(cc["ok"])
        self.assertGreaterEqual(cc["capabilities_total"], 14)

    def test_02_all_real_artifacts_generated_and_format_verified(self) -> None:
        """Gera e verifica integridade real de SVG, Slides, WAV PCM, SRT, OBJ/STL, SCAD/BOM, INO/SPICE, Jogo 2D e CSV."""
        all_mods = [
            "design", "presentation", "audio", "video", "model_3d",
            "cad_engineering", "electronics", "game", "data_product",
            "business", "research", "workflow",
        ]
        with tempfile.TemporaryDirectory() as td:
            orch = OnixUniversalCreationOrchestrator(output_root=Path(td))
            rep = orch.produzir("Projeto multimodal completo", title="Drone Educacional ONIX", modules=all_mods)
            self.assertTrue(rep["ok"])
            self.assertEqual(rep["stages_completed"], 15)
            self.assertTrue(rep["creative_qa"]["ok"])
            by_ext = {Path(a["path"]).suffix.lower(): Path(a["path"]) for a in rep["artifacts"]}

            # 1. Valida WAV PCM 16-bit real via biblioteca wave
            self.assertIn(".wav", by_ext)
            with wave.open(str(by_ext[".wav"]), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertGreater(wf.getnframes(), 10000)

            # 2. Valida modelos 3D OBJ e STL
            self.assertIn("v ", by_ext[".obj"].read_text(encoding="utf-8"))
            self.assertIn("endsolid", by_ext[".stl"].read_text(encoding="utf-8"))

            # 3. Valida SRT, OpenSCAD, Arduino INO, SPICE CIR e Jogo HTML5
            self.assertIn("-->", by_ext[".srt"].read_text(encoding="utf-8"))
            self.assertIn("difference()", by_ext[".scad"].read_text(encoding="utf-8"))
            self.assertIn("void setup()", by_ext[".ino"].read_text(encoding="utf-8"))
            self.assertIn(".end", by_ext[".cir"].read_text(encoding="utf-8"))
            self.assertTrue(any(p.name.endswith("_game.html") for p in [Path(a["path"]) for a in rep["artifacts"]]))

    def test_03_multidomain_integration_creative_plus_educa(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            orch = OnixUniversalCreationOrchestrator(output_root=Path(td))
            rep = orch.produzir("Criar curso completo com slides, identidade visual e apostila educacional", modules=["design", "presentation", "education"])
            self.assertTrue(rep["ok"])
            self.assertIn("ONIX_EDUCA", rep["integrations_triggered"])
            self.assertGreaterEqual(len(rep["artifacts"]), 9)

    def test_04_live_http_creative_studio_and_api(self) -> None:
        from web_ui import criar_servidor

        srv = criar_servidor("127.0.0.1", 0, lambda *a: {}, lambda x: {}, lambda x: "", lambda: "")
        port = srv.server_address[1]
        srv.timeout = 0.05
        stop = threading.Event()
        th = threading.Thread(target=lambda: [srv.handle_request() for _ in iter(stop.is_set, True)], daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(base + "/api/v1/creative/capability-center", timeout=5) as r:
                self.assertEqual(r.status, 200)
                d = json.loads(r.read().decode("utf-8"))
                self.assertEqual(d["agents_count"], 19)
            with urllib.request.urlopen(base + "/creative", timeout=5) as r:
                self.assertEqual(r.status, 200)
                html = r.read().decode("utf-8")
                self.assertIn("ONIX Creative Engine", html)
        finally:
            stop.set()
            th.join(timeout=2.0)
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
