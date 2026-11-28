import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "local" / "worker.py"


class LocalWorkerStaticTests(unittest.TestCase):
    def test_worker_has_valid_python_syntax(self):
        source = WORKER.read_text(encoding="utf-8")
        ast.parse(source, filename=str(WORKER))

    def test_worker_declares_agent_stages(self):
        source = WORKER.read_text(encoding="utf-8")
        for role in ("Research", "Script", "Director", "ASSET", "DELIVERED", "QA"):
            self.assertIn(role, source)

    def test_worker_has_no_paid_provider_dependency(self):
        source = WORKER.read_text(encoding="utf-8").lower()
        self.assertNotIn("openai_api_key", source)
        self.assertNotIn("anthropic_api_key", source)
        self.assertIn("ollama", source)
        self.assertIn("piper", source)


if __name__ == "__main__":
    unittest.main()
