"""Suíte de Aceitação do ONIX UNIVERSAL TECHNOLOGY ENGINE (UTE)."""

from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ONIX_DIR = ROOT / "onix"
SKILLS_DIR = ONIX_DIR / "skills"
for p in (str(ONIX_DIR), str(SKILLS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from ute import (  # noqa: E402
    COORDINATORS_CATALOG,
    LANGUAGES_CATALOG,
    DomainDefinition,
    OnixUniversalTechnologyEngine,
    UniversalDomainRegistry,
    selecionar_linguagem_ideal,
)
from ute.universal_engine import analisar_dataset_estatistico, avaliar_risco_antifraude  # noqa: E402


class TestOnixUTEAcceptance(unittest.TestCase):
    def test_01_25_domains_10_coordinators_34_languages_and_extensibility(self) -> None:
        reg = UniversalDomainRegistry()
        self.assertEqual(len(reg.list_domains()), 25)
        self.assertEqual(len(COORDINATORS_CATALOG), 10)
        self.assertGreaterEqual(len(LANGUAGES_CATALOG), 34)

        # Prova de extensibilidade sem alterar o núcleo
        reg.register_domain(
            DomainDefinition(
                "D26",
                "BIOINFORMATICA",
                "Bioinformática Computacional",
                "coord_research",
                ("genoma", "dna", "bioinformatica"),
                ("python",),
                ("ute/registry.py",),
                ("Alinhamento de sequências",),
            )
        )
        self.assertEqual(len(reg.list_domains()), 26)
        found = reg.identificar_dominios("analise de genoma e bioinformatica")
        self.assertEqual(found[0].domain_id, "D26")

    def test_02_language_selection_with_technical_justification(self) -> None:
        r_rust = selecionar_linguagem_ideal("sistema critico memory-safe em webassembly")
        self.assertEqual(r_rust["language"], "Rust")
        self.assertTrue(len(r_rust["justification"]) > 15)

        r_sol = selecionar_linguagem_ideal("auditoria de smart contract ethereum web3")
        self.assertEqual(r_sol["language"], "Solidity")

        r_py = selecionar_linguagem_ideal("pipeline de machine learning e deteccao de fraude")
        self.assertEqual(r_py["language"], "Python")

    def test_03_capability_center_honest_maturity_levels(self) -> None:
        ute = OnixUniversalTechnologyEngine()
        cc = ute.capability_center()
        self.assertTrue(cc["ok"])
        self.assertEqual(cc["domains_total"], 25)
        by_id = {d["domain_id"]: d for d in cc["domains"]}
        # Domínios com Python/Git instalados e validados atingem Nível 5
        self.assertEqual(by_id["D01"]["maturity_level"], 5)
        self.assertEqual(by_id["D09"]["maturity_level"], 5)
        # Domínio com ferramenta ausente (ex.: Flutter/Docker/solc) NÃO pode inflar para Nível 5!
        if not cc["toolchain_host"].get("flutter", {}).get("available"):
            self.assertLessEqual(by_id["D04"]["maturity_level"], 2)
            self.assertIn("flutter", by_id["D04"]["missing_tools"])

    def test_04_four_level_orchestrator_and_independent_review(self) -> None:
        ute = OnixUniversalTechnologyEngine()
        res = ute.orchestrate("Projetar arquitetura web segura OWASP com banco SQL, pipeline ETL de dados e detecção de fraude")
        self.assertTrue(res["ok"])
        h = res["hierarchy"]
        self.assertEqual(h["level_1_core"], "ONIX CORE")
        self.assertGreaterEqual(len(h["level_2_coordinators"]), 2)
        self.assertGreaterEqual(len(h["level_3_specialists"]), 2)
        self.assertIsNotNone(res["independent_review"])
        self.assertTrue(res["independent_review"]["required"])

    def test_05_technology_evolution_engine_security_gate(self) -> None:
        ute = OnixUniversalTechnologyEngine()
        # Sem autorização explícita -> nunca auto-instala dependência externa
        ev1 = ute.evaluate_technology(name="Polars", category="data_library", license_spdx="MIT", requires_external_install=True, explicitly_approved=False)
        self.assertTrue(ev1["auto_install_blocked"])
        self.assertFalse(ev1["approved_to_integrate"])
        self.assertEqual(len(ev1["stages"]), 6)

        # Com autorização explícita e origem confiável -> aprovado
        ev2 = ute.evaluate_technology(name="Polars", category="data_library", license_spdx="MIT", requires_external_install=True, explicitly_approved=True)
        self.assertTrue(ev2["approved_to_integrate"])

        # Origem não confiável -> bloqueado mesmo se aprovado
        ev3 = ute.evaluate_technology(name="EvilLib", category="lib", license_spdx="MIT", source_url="https://raw-unverified.example/pkg", explicitly_approved=True)
        self.assertFalse(ev3["approved_to_integrate"])

    def test_06_data_science_and_antifraud_real_engines(self) -> None:
        ds = analisar_dataset_estatistico([10, 11, 10, 12, 11, 10, 95])
        self.assertTrue(ds["ok"])
        self.assertEqual(len(ds["outliers"]), 1)
        self.assertEqual(ds["outliers"][0]["value"], 95.0)

        fr_high = avaliar_risco_antifraude({"amount": 9000, "user_avg_amount": 300, "new_device": True, "unusual_country": True, "tx_count_last_hour": 6})
        self.assertEqual(fr_high["decision"], "BLOQUEAR_REVISAO")
        self.assertGreaterEqual(fr_high["risk_score"], 70.0)

        fr_ok = avaliar_risco_antifraude({"amount": 120, "user_avg_amount": 150, "new_device": False, "unusual_country": False, "tx_count_last_hour": 1})
        self.assertEqual(fr_ok["decision"], "APROVAR")

    def test_07_live_http_capability_center_and_ute_apis(self) -> None:
        from web_ui import criar_servidor

        srv = criar_servidor("127.0.0.1", 0, lambda *a: {}, lambda x: {}, lambda x: "", lambda: "")
        port = srv.server_address[1]
        srv.timeout = 0.05
        stop = threading.Event()
        th = threading.Thread(target=lambda: [srv.handle_request() for _ in iter(stop.is_set, True)], daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(base + "/api/v1/ute/capability-center", timeout=5) as r:
                self.assertEqual(r.status, 200)
                d = json.loads(r.read().decode("utf-8"))
                self.assertEqual(d["domains_total"], 25)
            with urllib.request.urlopen(base + "/ute/capability-center", timeout=5) as r:
                self.assertEqual(r.status, 200)
                html = r.read().decode("utf-8")
                self.assertIn("ONIX Technology Capability Center", html)
        finally:
            stop.set()
            th.join(timeout=2.0)
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
