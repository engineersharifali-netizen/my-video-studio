import json
import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from local import worker
from local.github_queue import get_token, update_queue_job, _encrypt_payload, _decrypt_payload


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

    def test_validate_script_recovers_missing_scene_title(self):
        script = {
            "narration": "A VFD changes motor speed by changing frequency.",
            "scenes": [
                {
                    "visual": "A variable frequency drive beside an induction motor",
                    "narration_segment": "A VFD changes motor speed.",
                    "on_screen_text": "Variable frequency control"
                }
            ] * 4
        }
        normalized = worker.validate_script(script)
        self.assertEqual(normalized["scenes"][0]["title"], "Variable frequency control")

    def test_validate_script_reconstructs_missing_narration_from_scene_segments(self):
        segment = "The drive changes the output frequency."
        script = {
            "scenes": [
                {"title": "Frequency", "visual": "A VFD", "narration_segment": segment,
                 "on_screen_text": "Output frequency", "image_search_query": "VFD"},
            ] * 4
        }
        normalized = worker.validate_script(script)
        self.assertEqual(normalized["narration"], " ".join([segment] * 4))

    def test_validate_script_accepts_voiceover_alias(self):
        script = {
            "voiceover": "A VFD controls motor speed.",
            "scenes": [{
                "title": "Speed control", "visual": "A VFD and motor",
                "narration_segment": "A VFD controls motor speed.",
                "on_screen_text": "Motor speed", "image_search_query": "VFD motor"
            }] * 4
        }
        normalized = worker.validate_script(script)
        self.assertEqual(normalized["narration"], script["voiceover"])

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



    def test_github_queue_payload_is_aes_gcm_encrypted(self):
        payload = {"topic": "private topic text", "status": "queued"}
        with patch.dict(os.environ, {"GITHUB_TOKEN": "unit-test-token"}, clear=False):
            encrypted = _encrypt_payload(payload)
            raw = base64.b64decode(encrypted)
            self.assertNotIn(b"private topic text", raw)
            self.assertEqual(_decrypt_payload(encrypted), payload)

    def test_github_queue_payload_rejects_tampering(self):
        payload = {"topic": "tamper test"}
        with patch.dict(os.environ, {"GITHUB_TOKEN": "unit-test-token"}, clear=False):
            raw = bytearray(base64.b64decode(_encrypt_payload(payload)))
            raw[-1] ^= 1
            with self.assertRaises(Exception):
                _decrypt_payload(base64.b64encode(raw).decode("ascii"))


    def test_github_queue_payload_is_aes_gcm_encrypted(self):
        payload = {"topic": "private topic text", "status": "queued"}
        with patch.dict(os.environ, {"GITHUB_TOKEN": "unit-test-token"}, clear=False):
            encrypted = _encrypt_payload(payload)
            raw = base64.b64decode(encrypted)
            self.assertNotIn(b"private topic text", raw)
            self.assertEqual(_decrypt_payload(encrypted), payload)

    def test_github_queue_payload_rejects_tampering(self):
        payload = {"topic": "tamper test"}
        with patch.dict(os.environ, {"GITHUB_TOKEN": "unit-test-token"}, clear=False):
            raw = bytearray(base64.b64decode(_encrypt_payload(payload)))
            raw[-1] ^= 1
            with self.assertRaises(Exception):
                _decrypt_payload(base64.b64encode(raw).decode("ascii"))

    def test_github_queue_helper_is_loaded_without_remote_calls(self):
        self.assertTrue(callable(update_queue_job))

    def test_queue_update_requires_claim_token(self):
        self.assertFalse(update_queue_job("123", "", {"stage": "test"}))

    def test_scene_card_renders_a_real_image_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker.set_output_dir(tmp)
            path = worker.render_card(
                1,
                {"title": "Rectifier", "on_screen_text": "AC to DC conversion"},
                "VFD operation", "educational", None, 4, 640, 360
            )
            self.assertTrue(Path(path).exists())
            from PIL import Image
            with Image.open(path) as image:
                self.assertEqual(image.size, (640, 360))


    def test_ffmpeg_zoompan_expression_produces_mp4(self):
        import shutil
        import subprocess
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("FFmpeg is not installed in this environment.")
        with tempfile.TemporaryDirectory() as tmp:
            worker.set_output_dir(tmp)
            card = worker.render_card(
                1, {"title": "Motion test", "on_screen_text": "Zoom pan"},
                "Test", "cinematic", None, 1, 640, 360
            )
            output = Path(tmp) / "smoke.mp4"
            vf = "zoompan=z='max(1.075-0.00045*on,1.0)':d=30:s=640x360:fps=30,format=yuv420p"
            subprocess.run([
                "ffmpeg", "-y", "-loop", "1", "-i", str(card), "-vf", vf,
                "-t", "1", "-an", "-c:v", "libx264", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", str(output)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            probe = subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(output)
            ], text=True)
            self.assertGreater(float(probe.strip()), 0.5)

    def test_studio_server_imports_and_exposes_health_route(self):
        from local.studio_server import app
        paths = {route.path for route in app.routes}
        self.assertIn("/api/health", paths)
        self.assertIn("/api/jobs", paths)


if __name__ == "__main__":
    unittest.main()
