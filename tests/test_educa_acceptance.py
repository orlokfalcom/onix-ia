"""Suíte Oficial de Projetos-Piloto e Aceitação do ONIX EDUCA (Seção 17)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ONIX_DIR = ROOT / "onix"
SKILLS_DIR = ONIX_DIR / "skills"
for p in (str(ONIX_DIR), str(SKILLS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from educa import (  # noqa: E402
    EDUCA_AGENTS,
    EDUCATION_LEVELS,
    KNOWLEDGE_AREAS,
    OnixEducaOrchestrator,
)


class TestOnixEducaAcceptance(unittest.TestCase):
    def test_01_catalog_coverage_15_agents_7_levels_12_areas(self) -> None:
        self.assertEqual(len(EDUCA_AGENTS), 15)
        self.assertEqual(len(EDUCATION_LEVELS), 7)
        self.assertEqual(len(KNOWLEDGE_AREAS), 12)

    def test_02_pilot_projects_across_all_education_levels(self) -> None:
        """Executa projetos-piloto reais cobrindo todos os níveis exigidos na Seção 17."""
        pilots = [
            ("Brincadeiras Sensoriais e Ritmo", "educacao_infantil", "linguagens", "Artes"),
            ("Frações no Cotidiano", "fundamental_iniciais", "matematica_exatas", "Matemática"),
            ("Pensamento Computacional e Algoritmos", "fundamental_finais", "tecnologia_computacao", "Programação"),
            ("Ecologia, Energia e Preparação ENEM", "ensino_medio", "ciencias_natureza", "Biologia"),
            ("Segurança de Redes e Automação Industrial", "educacao_profissional", "tecnologia_computacao", "Redes"),
            ("Metodologia Científica e Bioética em Saúde", "ensino_superior", "saude_biologicas", "Saúde Coletiva"),
            ("Ciência de Dados e Governança LGPD", "corporativo", "tecnologia_computacao", "Ciência de Dados"),
        ]
        with tempfile.TemporaryDirectory() as td:
            orch = OnixEducaOrchestrator(output_root=Path(td))
            for topic, level, area, disc in pilots:
                rep = orch.produzir(topic=topic, level=level, area=area, discipline=disc)
                self.assertTrue(rep["ok"], f"Piloto falhou ({level}): {rep['quality_report']}")
                self.assertEqual(len(rep["stages"]), 8)
                self.assertTrue(rep["quality_report"]["ok"])
                self.assertEqual(rep["quality_report"]["passed"], 13)
                # Verifica integridade real de DOCX OOXML e SCORM 1.2 ZIP gerados em disco
                files = {Path(f["path"]).name: Path(f["path"]) for f in rep["exports"]["files"]}
                docx_file = next(p for name, p in files.items() if name.endswith(".docx"))
                scorm_file = next(p for name, p in files.items() if name.endswith("_scorm12.zip"))
                with zipfile.ZipFile(docx_file, "r") as zf:
                    self.assertIn("word/document.xml", zf.namelist())
                with zipfile.ZipFile(scorm_file, "r") as zf:
                    self.assertIn("imsmanifest.xml", zf.namelist())
                    self.assertIn("index.html", zf.namelist())

                # Colaboração UTE ativa em tecnologia_computacao
                if area == "tecnologia_computacao":
                    self.assertTrue(rep["ute_collaboration_active"])
                # Aviso ético obrigatório em Saúde
                if area == "saude_biologicas":
                    self.assertIn("protocolos clínicos", rep["curriculum"]["professional_disclaimer"])

    def test_03_live_http_educa_studio_and_api(self) -> None:
        from web_ui import criar_servidor

        srv = criar_servidor("127.0.0.1", 0, lambda *a: {}, lambda x: {}, lambda x: "", lambda: "")
        port = srv.server_address[1]
        srv.timeout = 0.05
        stop = threading.Event()
        th = threading.Thread(target=lambda: [srv.handle_request() for _ in iter(stop.is_set, True)], daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(base + "/api/v1/educa/status", timeout=5) as r:
                self.assertEqual(r.status, 200)
                d = json.loads(r.read().decode("utf-8"))
                self.assertEqual(d["agents_count"], 15)
            with urllib.request.urlopen(base + "/educa", timeout=5) as r:
                self.assertEqual(r.status, 200)
                html = r.read().decode("utf-8")
                self.assertIn("ONIX EDUCA", html)
        finally:
            stop.set()
            th.join(timeout=2.0)
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
