import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("local_worker", ROOT / "local" / "worker.py")
module = importlib.util.module_from_spec(SPEC)
sys.modules["local_worker"] = module
SPEC.loader.exec_module(module)


class LocalWorkerTests(unittest.TestCase):
    def test_json_parser_accepts_plain_and_fenced_json(self):
        self.assertEqual(module.parse_json('{"title":"test"}')["title"], "test")
        fenced = chr(96) * 3
        self.assertEqual(module.parse_json(fenced + 'json\n{"title":"test"}\n' + fenced)["title"], "test")

    def test_agent_graph_requires_script_scenes(self):
        responses = [
            "Research brief: general principles only.",
            '{"title":"Test","hook":"Hook","narration":"Voiceover","scenes":[{"title":"A","visual":"B","narration_segment":"Voiceover","on_screen_text":"A"},{"title":"B","visual":"C","narration_segment":"Voiceover","on_screen_text":"B"},{"title":"C","visual":"D","narration_segment":"Voiceover","on_screen_text":"C"},{"title":"D","visual":"E","narration_segment":"Voiceover","on_screen_text":"D"}]}',
            '{"visual_bible":"Consistent palette","continuity_rules":["Keep subject consistent"],"scene_notes":["wide","close","medium","wide"]}'
        ]
        with patch.object(module, "ollama", side_effect=responses):
            job = module.build_agents("Test topic", "educational", "English", 60, "")
        self.assertEqual(job["script"]["title"], "Test")
        self.assertEqual(len(job["script"]["scenes"]), 4)
        self.assertEqual(job["direction"]["visual_bible"], "Consistent palette")

    def test_invalid_script_stops_pipeline(self):
        with patch.object(module, "ollama", side_effect=["research", '{"title":"missing scenes"}']):
            with self.assertRaisesRegex(ValueError, "Script validation failed"):
                module.build_agents("Test topic", "cinematic", "English", 60, "")

    def test_supported_styles_are_explicit(self):
        self.assertEqual(set(module.STYLES), {"industrial","cinematic","educational","documentary","social","custom"})


if __name__ == "__main__":
    unittest.main()
