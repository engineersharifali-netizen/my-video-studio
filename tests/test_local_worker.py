import json
import tempfile
import unittest
from pathlib import Path

from local import worker


class LocalWorkerTests(unittest.TestCase):
    def test_default_model_matches_low_memory_windows_pc(self):
        self.assertEqual(worker.OLLAMA_MODEL, "qwen2.5:3b")

    def test_parse_json_with_markdown_fence(self):
        fence = chr(96) * 3
        raw = fence + "json\n{\"title\":\"VFD\",\"scenes\":[]}\n" + fence
        value = worker.parse_json(raw)
        self.assertEqual(value["title"], "VFD")

    def test_validate_script_requires_scene_fields(self):
        script = {
            "narration": "A short narration.",
            "scenes": [{
                "title": "Input", "visual": "A power source",
                "narration_segment": "A short narration.",
                "on_screen_text": "Power input"
            }] * 4
        }
        self.assertEqual(len(worker.validate_script(script)["scenes"]), 4)

    def test_validate_script_rejects_missing_narration(self):
        with self.assertRaises(ValueError):
            worker.validate_script({"narration": "", "scenes": []})

    def test_status_is_written_to_job_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker.set_output_dir(tmp)
            record = worker.write_status("test", "test status", 50)
            saved = json.loads((Path(tmp) / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["stage"], "test")
            self.assertEqual(record["progress"], 50)

    def test_studio_server_imports_and_exposes_health_route(self):
        from local.studio_server import app
        paths = {route.path for route in app.routes}
        self.assertIn("/api/health", paths)
        self.assertIn("/api/jobs", paths)


if __name__ == "__main__":
    unittest.main()
