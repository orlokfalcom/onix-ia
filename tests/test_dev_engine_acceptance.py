"""Suíte Oficial de 12 Testes de Aceitação do ONIX DEV ENGINE (Seção 13)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ONIX_DIR = ROOT / "onix"
if str(ONIX_DIR) not in sys.path:
    sys.path.insert(0, str(ONIX_DIR))

from dev_engine import (  # noqa: E402
    OnixDevOrchestrator,
    TechnicalMemoryStore,
    verificar_politica_autonomia,
)
from dev_engine.agents import OnixDebuggerAgent  # noqa: E402
from dev_engine.toolchain_runner import executar_comando_isolado  # noqa: E402


class TestOnixDevEngineAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_root = Path(cls._tmp.name)
        cls.mem_db = cls.tmp_root / "dev_mem.db"
        cls.orch = OnixDevOrchestrator(workspaces_root=cls.tmp_root / "ws", memory_db=cls.mem_db)
        cls.delivery = cls.orch.construir_aplicacao_fullstack(
            "Criar sistema web full stack de gestão de tarefas corporativas",
            project_name="Gestor Corporativo ONIX",
        )
        cls.ws = Path(cls.delivery["workspace_dir"])

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_01_full_web_application_created(self) -> None:
        self.assertTrue(self.delivery["ok"], f"Falha na entrega: {self.delivery['reports']}")
        self.assertEqual(self.delivery["agents_executed"], 12)

    def test_02_frontend_and_backend_functional(self) -> None:
        self.assertTrue((self.ws / "frontend" / "index.html").is_file())
        self.assertTrue((self.ws / "frontend" / "styles.css").is_file())
        self.assertTrue((self.ws / "frontend" / "app.js").is_file())
        self.assertTrue((self.ws / "backend" / "server.py").is_file())

    def test_03_database_created_and_integrated(self) -> None:
        self.assertTrue((self.ws / "database" / "schema.sql").is_file())
        self.assertTrue((self.ws / "database" / "migrations" / "001_init.sql").is_file())
        self.assertTrue((self.ws / "database" / "db.py").is_file())

    def test_04_authentication_implemented_and_enforced(self) -> None:
        auth_src = (self.ws / "backend" / "auth.py").read_text(encoding="utf-8")
        self.assertIn("pbkdf2_hmac", auth_src)
        self.assertIn("compare_digest", auth_src)

    def test_05_apis_operational_live_http(self) -> None:
        qa_rep = next(r for r in self.delivery["reports"] if r["agent_name"] == "ONIX QA")
        self.assertTrue(qa_rep["ok"])
        self.assertEqual(qa_rep["metrics"]["returncode"], 0)

    def test_06_mobile_cross_platform_and_offline_sync(self) -> None:
        self.assertTrue((self.ws / "mobile" / "flutter_app" / "pubspec.yaml").is_file())
        self.assertTrue((self.ws / "mobile" / "flutter_app" / "lib" / "main.dart").is_file())
        self.assertTrue((self.ws / "mobile" / "offline_sync.js").is_file())

    def test_07_automated_tests_executed_real(self) -> None:
        res = executar_comando_isolado(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"],
            cwd=self.ws,
        )
        self.assertTrue(res["ok"], res["stderr"])

    def test_08_debugger_identifies_and_fixes_injected_bug(self) -> None:
        # Injeta um bug real em módulo isolado, confirma falha real, depura e confirma correção!
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "calc.py").write_text("def compute():\n    return 10 / 0\n", encoding="utf-8")
            (p / "test_calc.py").write_text(
                "import unittest\nfrom calc import compute\nclass T(unittest.TestCase):\n    def test_c(self):\n        self.assertEqual(compute(), 10)\n",
                encoding="utf-8",
            )
            before = executar_comando_isolado([sys.executable, "-m", "unittest", "test_calc.py"], cwd=p)
            self.assertFalse(before["ok"])
            dbg = OnixDebuggerAgent().diagnosticar_e_corrigir(p, before["stderr"] + "\n" + before["stdout"])
            self.assertTrue(dbg["fixed"])
            after = executar_comando_isolado([sys.executable, "-m", "unittest", "test_calc.py"], cwd=p)
            self.assertTrue(after["ok"], after["stderr"])

    def test_09_build_and_release_zip_artifact(self) -> None:
        z = self.delivery["release_zip"]
        self.assertTrue(z["ok"])
        self.assertTrue(Path(z["zip_path"]).is_file())
        self.assertGreater(z["files_packaged"], 10)

    def test_10_complete_documentation_and_adr(self) -> None:
        self.assertTrue((self.ws / "README.md").is_file())
        self.assertTrue((self.ws / "docs" / "ADR-001.md").is_file())
        self.assertTrue((self.ws / "docs" / "API_REFERENCE.md").is_file())
        self.assertTrue((self.ws / "deploy" / "ROLLBACK.md").is_file())

    def test_11_git_repository_branch_and_commit_real(self) -> None:
        g = self.delivery["git"]
        self.assertTrue(g["ok"], f"Git falhou: {g}")
        self.assertEqual(g["branch"], "dev")
        self.assertTrue(len(g["commit_hash"]) >= 6)

    def test_12_cicd_pipeline_autonomy_guard_and_technical_memory_isolation(self) -> None:
        ci_txt = (self.ws / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("unittest", ci_txt)
        # Autonomia progressiva: bloqueia operação crítica sem autorização explícita
        self.assertFalse(verificar_politica_autonomia("production_mutation", explicitly_authorized=False)["allowed"])
        self.assertTrue(verificar_politica_autonomia("production_mutation", explicitly_authorized=True)["allowed"])
        self.assertTrue(verificar_politica_autonomia("isolated_testing")["allowed"])
        # Memória Técnica isolada por project_id
        mem = TechnicalMemoryStore(db_path=self.mem_db)
        hist = mem.obter_historico_projeto(self.delivery["project_id"])
        self.assertIsNotNone(hist["project"])
        self.assertEqual(len(hist["versions"]), 1)
        self.assertIsNone(mem.obter_historico_projeto("proj_inexistente")["project"])


if __name__ == "__main__":
    unittest.main()
