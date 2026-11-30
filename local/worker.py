from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "worker"))
from local.github_queue import update_queue_job

OUT = ROOT / "output" / "local"
SCENES = OUT / "scenes"
STATUS_FILE = OUT / "status.json"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
PIPER_MODEL = os.environ.get("PIPER_MODEL", "")
PIPER_CONFIG = os.environ.get("PIPER_CONFIG", "")
WIDTH, HEIGHT, FPS = 1920, 1080, 30
CURRENT_JOB = {}

STYLES = {
    "industrial": "Professional industrial engineering explainer. Technical accuracy is mandatory. Never invent wiring, terminals, parameters, ratings or safety procedures.",
    "cinematic": "Cinematic documentary storytelling, atmospheric photography, varied shot scale, restrained text, deliberate camera movement and visual progression.",
    "educational": "Clear educational visual teaching, one concept per scene, diagrams and concise readable labels.",
    "documentary": "Evidence-led documentary pacing, strong visual storytelling, neutral narration, distinguish verified facts from interpretation.",
    "social": "Vertical-first concise storytelling, immediate hook, short scenes and high visual clarity.",
    "custom": "Follow the supplied production brief while preserving factual accuracy and visual continuity."
}

def set_output_dir(path):
    global OUT, SCENES, STATUS_FILE
    OUT = Path(path).resolve()
    SCENES = OUT / "scenes"
    STATUS_FILE = OUT / "status.json"
    OUT.mkdir(parents=True, exist_ok=True)
    SCENES.mkdir(parents=True, exist_ok=True)

def write_status(stage, message, progress, extra=None):
    record = {
        "stage": stage,
        "message": message,
        "progress": max(0, min(100, int(progress))),
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "extra": extra or {}
    }
    OUT.mkdir(parents=True, exist_ok=True)
    STATUS_FILE.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[STATUS]", stage, "-", message, flush=True)
    queue_job_id = os.environ.get("GITHUB_QUEUE_JOB_ID")
    claim_token = os.environ.get("GITHUB_QUEUE_CLAIM_TOKEN")
    if queue_job_id and claim_token:
        try:
            update_queue_job(
                queue_job_id, claim_token,
                {"stage": stage, "progress": record["progress"], "last_note": message},
                message="Video job #%s: %s" % (queue_job_id, stage)
            )
        except Exception as exc:
            print("[GITHUB QUEUE] Progress update unavailable:", str(exc), flush=True)
    return record

def ollama(messages, json_mode=False):
    request_body = {
        "model": OLLAMA_MODEL, "messages": messages, "stream": False,
        "options": {"temperature": 0.15, "num_ctx": 8192}
    }
    if json_mode:
        request_body["format"] = "json"
    body = json.dumps(request_body).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL.rstrip("/") + "/api/chat", data=body,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload["message"]["content"]
    except Exception as exc:
        raise RuntimeError(
            "Local Ollama is unavailable. Start Ollama and verify the qwen2.5:3b model. " + str(exc)
        )

def parse_json(raw):
    raw = str(raw or "").strip()
    fence = chr(96) * 3
    if raw.startswith(fence):
        raw = raw.split("\n", 1)[-1].rsplit(fence, 1)[0].strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Agent did not return a JSON object.")
    return json.loads(raw[start:end + 1])

def run_agent(role, system, context, json_mode=False):
    print("[AGENT]", role, flush=True)
    return ollama([
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(context, ensure_ascii=False)}
    ], json_mode=json_mode)

def _derive_scene_title(scene):
    # Small local models occasionally omit the title key while returning the
    # other scene fields. Normalize common aliases before rejecting the script.
    for key in ("scene_title", "heading", "name"):
        value = str(scene.get(key, "")).strip()
        if value:
            return value[:90].rstrip(" .,:;")
    source = str(scene.get("on_screen_text") or scene.get("visual") or scene.get("narration_segment") or "").strip()
    source = re.sub(r"\s+", " ", source)
    source = re.split(r"(?<=[.!?])\s+", source, maxsplit=1)[0]
    words = source.split()[:8]
    title = " ".join(words).strip(" .,:;")
    return title[:90] or "Scene"


def validate_script(script):
    if not isinstance(script, dict):
        raise ValueError("Script validation failed: expected a JSON object.")
    # Normalize common voiceover aliases emitted by smaller local models.
    if not str(script.get("narration", "")).strip():
        for key in ("voiceover", "voice_over", "narration_text", "full_narration", "script_text"):
            candidate = script.get(key)
            if isinstance(candidate, str) and candidate.strip():
                script["narration"] = candidate.strip()
                break
    scenes = script.get("scenes")
    # If the model supplied scene narration but omitted the full narration,
    # reconstruct it from the scene segments rather than discarding valid work.
    if not str(script.get("narration", "")).strip() and isinstance(scenes, list):
        segments = [str(scene.get("narration_segment", "")).strip()
                    for scene in scenes if isinstance(scene, dict)]
        segments = [segment for segment in segments if segment]
        if len(segments) >= 4:
            script["narration"] = " ".join(segments)
            print("[SCRIPT QA] Full narration reconstructed from scene segments.", flush=True)
    if not str(script.get("narration", "")).strip():
        raise ValueError("Script validation failed: narration is missing.")
    scenes = script.get("scenes")
    if not isinstance(scenes, list) or not 4 <= len(scenes) <= 12:
        raise ValueError("Script validation failed: expected 4 to 12 scenes.")
    for index, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict):
            raise ValueError("Scene %s is not an object." % index)
        if not str(scene.get("title", "")).strip():
            scene["title"] = _derive_scene_title(scene)
            print("[SCRIPT QA] Scene %s title normalized to: %s" % (index, scene["title"]), flush=True)
        for field in ("title", "visual", "narration_segment", "on_screen_text"):
            if not str(scene.get(field, "")).strip():
                raise ValueError("Scene %s is missing %s." % (index, field))
    return script

def build_agents(topic, style, language, duration, brief):
    context = {
        "topic": topic, "style": style, "style_guide": STYLES[style],
        "language": language, "duration_seconds": duration, "brief": brief
    }
    write_status("research", "Research Agent is preparing claims and source leads.", 8)
    research = run_agent(
        "Research Agent",
        "Research cautiously from your knowledge. Return a concise evidence brief with key claims, confidence labels (high/medium/low), uncertainty flags and suggested source names or URLs only when you are confident they exist. Never invent citations, URLs, model-specific specifications or exact technical values. For industrial engineering, separate general principles from manufacturer-specific facts. Output structured JSON.",
        context
    )
    write_status("script", "Script Agent is writing narration and scene structure.", 20)
    script_system = """Return one JSON object only. Required top-level keys: title (string), hook (string), narration (string), scenes (array). Write the complete voiceover in narration. Create 6-8 scenes. Every scene must contain title, visual, narration_segment, on_screen_text, image_search_query as non-empty strings. narration_segment text must appear verbatim in narration. Do not put the narration only inside scenes. Use the requested language and duration. No invented technical values, wiring, terminals, parameters or unsafe instructions."""
    script_context = {**context, "research": research}
    script_raw = ""
    script = None
    last_error = None
    for attempt in range(2):
        try:
            if attempt == 0:
                script_raw = run_agent("Script Agent", script_system, script_context, json_mode=True)
            else:
                print("[SCRIPT QA] Requesting one structured repair from Script Agent.", flush=True)
                repair_context = {
                    **script_context,
                    "invalid_previous_output": script_raw[:12000],
                    "validation_error": str(last_error),
                    "repair_instruction": "Return a complete corrected JSON object. Ensure narration is a non-empty top-level string and every scene has all required fields. Do not explain."
                }
                script_raw = run_agent("Script Agent Repair", script_system, repair_context, json_mode=True)
            script = validate_script(parse_json(script_raw))
            break
        except Exception as exc:
            last_error = exc
            if attempt == 1:
                raise ValueError("Script Agent failed schema validation after one repair attempt: " + str(last_error))
    if script is None:
        raise ValueError("Script Agent did not produce a valid script.")
    write_status("director", "Director Agent is defining shot language and continuity.", 32)
    direction_raw = run_agent(
        "Director Agent",
        "Return ONLY valid JSON with keys visual_bible, continuity_rules, scene_notes. scene_notes must be an array with one note per scene, including shot_size, camera_motion, composition, lighting and transition. Preserve the facts and scene order. Do not add technical claims.",
        {**context, "script": script}
    )
    direction = parse_json(direction_raw)
    write_status("editorial_qa", "Editorial QA Agent is checking consistency and unsupported claims.", 42)
    qa_raw = run_agent(
        "Editorial QA Agent",
        "Review the research brief and script for unsupported claims, contradictions, repetition, unsafe instructions and mismatch between narration and scenes. Return ONLY JSON with keys score_100, issues, required_fixes, publishable. Do not claim external fact verification. If the subject is model-specific engineering, flag any unverified terminal, parameter, rating or wiring claim.",
        {**context, "research": research, "script": script, "direction": direction}
    )
    editorial_qa = parse_json(qa_raw)
    if editorial_qa.get("publishable") is False and editorial_qa.get("required_fixes"):
        raise ValueError("Editorial QA blocked the script: " + "; ".join(map(str, editorial_qa["required_fixes"][:5])))
    package = {
        "topic": topic, "style": style, "language": language,
        "format": CURRENT_JOB.get("format", "long"),
        "duration_target": duration, "research": research,
        "script": script, "direction": direction, "editorial_qa": editorial_qa,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S")
    }
    (OUT / "job.json").write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    return package

def font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def wrap_text(draw, text, fnt, max_width):
    lines, line = [], ""
    for word in str(text or "").split():
        candidate = (line + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=fnt)[2] <= max_width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines

def render_card(index, scene, topic, style, photo, count, width, height):
    if photo and Path(photo).exists():
        source = Image.open(photo).convert("RGB")
        scale = max(width / source.width, height / source.height)
        source = source.resize(
            (int(source.width * scale), int(source.height * scale)),
            Image.Resampling.LANCZOS
        )
        left = (source.width - width) // 2
        top = (source.height - height) // 2
        image = source.crop((left, top, left + width, top + height))
        image = ImageEnhance.Color(image).enhance(0.88)
        image = ImageEnhance.Brightness(image).enhance(0.78)
        image = image.filter(ImageFilter.GaussianBlur(radius=0.35))
    else:
        image = Image.new("RGB", (width, height), (8, 18, 31))
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(height):
        alpha = int(30 + 175 * (y / max(1, height - 1)))
        od.line((0, y, width, y), fill=(2, 9, 18, alpha))
    image = Image.alpha_composite(image.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(image, "RGBA")
    margin = int(width * 0.075)
    brand_size = max(18, int(min(width, height) * 0.025))
    title_size = max(34, int(min(width, height) * (0.058 if width > height else 0.066)))
    body_size = max(19, int(min(width, height) * 0.026))
    small_size = max(15, int(min(width, height) * 0.018))
    draw.text((margin, int(height * 0.10)), "SHARIF AUTOMATION", font=font(brand_size, True), fill=(120, 205, 255, 255))
    draw.text((margin, int(height * 0.16)), "%02d / %02d" % (index, count), font=font(small_size), fill=(205, 219, 232, 230))
    title = str(scene.get("title", topic))[:100]
    y = int(height * (0.34 if width > height else 0.31))
    for line in wrap_text(draw, title, font(title_size, True), int(width * 0.82))[:3]:
        draw.text((margin, y), line, font=font(title_size, True), fill=(250, 252, 255, 255))
        y += int(title_size * 1.22)
    key_text = str(scene.get("on_screen_text", "")).strip()[:120]
    if key_text:
        y += int(height * 0.055)
        box_h = int(height * 0.12)
        draw.rounded_rectangle(
            (margin, y, width - margin, min(height - margin, y + box_h)),
            radius=max(12, int(height * 0.018)),
            fill=(5, 24, 39, 205), outline=(65, 160, 210, 210), width=max(2, int(width * 0.0015))
        )
        draw.text((margin + int(width * 0.025), y + int(box_h * 0.27)), key_text,
                  font=font(body_size, True), fill=(230, 244, 255, 255))
    line_y = height - int(height * 0.075)
    draw.line((margin, line_y, width - margin, line_y), fill=(150, 190, 220, 150), width=2)
    progress_x = margin + int((width - 2 * margin) * index / max(1, count))
    draw.line((margin, line_y, progress_x, line_y), fill=(60, 177, 235, 255), width=max(3, int(height * 0.005)))
    path = SCENES / ("scene_%02d.png" % index)
    image.convert("RGB").save(path, quality=94)
    return path

def run_cmd(cmd):
    subprocess.run([str(x) for x in cmd], check=True)

def write_srt(scenes, durations):
    def stamp(seconds):
        millis = int(round(seconds * 1000))
        hours, millis = divmod(millis, 3600000)
        minutes, millis = divmod(millis, 60000)
        seconds_i, millis = divmod(millis, 1000)
        return "%02d:%02d:%02d,%03d" % (hours, minutes, seconds_i, millis)
    cursor = 0.0
    lines = []
    for i, (scene, duration) in enumerate(zip(scenes, durations), 1):
        text = str(scene.get("narration_segment", "")).strip()
        lines.extend([str(i), stamp(cursor) + " --> " + stamp(cursor + duration), text, ""])
        cursor += duration
    (OUT / "captions.srt").write_text("\n".join(lines), encoding="utf-8")

def report_cloud_completion(ok, report=None, error=None):
    job_id = os.environ.get("GITHUB_QUEUE_JOB_ID")
    claim_token = os.environ.get("GITHUB_QUEUE_CLAIM_TOKEN")
    if not (job_id and claim_token):
        return
    local_url = os.environ.get("LOCAL_STUDIO_URL", "http://127.0.0.1:8766").rstrip("/")
    payload = {
        "status": "review_required" if ok else "failed",
        "stage": "final_video_review" if ok else "worker_failed",
        "progress": 100 if ok else 0,
        "result_url": local_url + "/api/jobs/" + str(job_id) + "/video" if ok else None,
        "error": str(error or "")[:1500],
        "claim_token": None,
        "report": report or {},
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S")
    }
    try:
        saved = update_queue_job(
            job_id, claim_token, payload,
            message=("Video job #%s ready for review" if ok else "Video job #%s failed") % job_id
        )
        print("[GITHUB QUEUE] Completion update:", saved, flush=True)
    except Exception as exc:
        print("[GITHUB QUEUE] Completion callback failed:", str(exc), flush=True)

def render(job):
    global WIDTH, HEIGHT
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg and FFprobe must be installed and available in PATH.")
    if not shutil.which("piper"):
        raise RuntimeError("Piper is missing. Install local/requirements.txt.")
    if not PIPER_MODEL or not Path(PIPER_MODEL).exists():
        raise RuntimeError("Set PIPER_MODEL to an existing local Piper .onnx voice model.")
    fmt = job.get("format", "long")
    WIDTH, HEIGHT = (1080, 1920) if fmt == "short" else (1920, 1080)
    OUT.mkdir(parents=True, exist_ok=True)
    SCENES.mkdir(parents=True, exist_ok=True)
    script = job["script"]
    (OUT / "narration.txt").write_text(script["narration"], encoding="utf-8")
    write_status("voice", "Piper is synthesizing narration.", 50)
    audio = OUT / "narration.wav"
    cmd = ["piper", "--model", PIPER_MODEL, "--input_file", str(OUT / "narration.txt"), "--output_file", str(audio)]
    if PIPER_CONFIG and Path(PIPER_CONFIG).exists():
        cmd += ["--config", PIPER_CONFIG]
    run_cmd(cmd)
    write_status("assets", "Asset Agent is retrieving scene-specific licensed photography.", 60)
    from assets import fetch_commons_images
    photos = []
    scene_photos = []
    attribution = []
    for i, scene in enumerate(script["scenes"], 1):
        query = scene.get("image_search_query") or scene.get("visual") or scene.get("title") or job["topic"]
        folder = SCENES / ("asset_%02d" % i)
        found = fetch_commons_images(query, folder, limit=1, fallback_queries=[job["topic"]])
        photo = found[0] if found else None
        scene_photos.append(photo)
        if photo:
            photos.append(photo)
        attribution_file = folder / "attribution.json"
        if attribution_file.exists():
            try:
                attribution.extend(json.loads(attribution_file.read_text(encoding="utf-8")).get("assets", []))
            except Exception:
                pass
    (SCENES / "attribution.json").write_text(
        json.dumps({"provider": "Wikimedia Commons", "assets": attribution}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    cards = []
    for i, scene in enumerate(script["scenes"], 1):
        cards.append(render_card(i, scene, job["topic"], job["style"], scene_photos[i - 1], len(script["scenes"]), WIDTH, HEIGHT))
    audio_duration = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio)
    ], text=True).strip())
    scenes = script["scenes"]
    weights = [max(1, len(str(s.get("narration_segment", "")).split())) for s in scenes]
    total_weight = sum(weights)
    durations = [audio_duration * w / total_weight for w in weights]
    write_srt(scenes, durations)
    write_status("render", "FFmpeg is animating scenes and assembling the MP4.", 70)
    clips = []
    for i, (card, duration) in enumerate(zip(cards, durations), 1):
        clip = OUT / ("clip_%02d.mp4" % i)
        frames = max(1, round(duration * FPS))
        zoom = "min(zoom+0.00045,1.075)" if i % 2 else "max(1.075-on/%.1f,1.0)" % max(1.0, frames / FPS)
        vf = "zoompan=z='%s':d=%d:s=%dx%d:fps=%d,fade=t=in:st=0:d=0.35,format=yuv420p" % (
            zoom, frames, WIDTH, HEIGHT, FPS
        )
        run_cmd([
            "ffmpeg", "-y", "-loop", "1", "-i", card,
            "-vf", vf, "-t", "%.3f" % duration, "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", clip
        ])
        clips.append(clip)
    concat = OUT / "concat.txt"
    concat.write_text("".join("file '%s'\n" % p.as_posix() for p in clips), encoding="utf-8")
    silent = OUT / "silent.mp4"
    run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat, "-c", "copy", silent])
    final = OUT / "final.mp4"
    music = os.environ.get("BACKGROUND_MUSIC", "")
    if music and Path(music).exists():
        run_cmd([
            "ffmpeg", "-y", "-i", silent, "-i", audio, "-stream_loop", "-1", "-i", music,
            "-filter_complex", "[1:a]volume=1.0[voice];[2:a]volume=0.10[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2[a]",
            "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart", final
        ])
    else:
        run_cmd([
            "ffmpeg", "-y", "-i", silent, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", final
        ])
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate",
        "-of", "json", str(final)
    ], text=True)
    report = json.loads(probe)
    streams = report.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(report.get("format", {}).get("duration", 0) or 0)
    if not final.exists() or final.stat().st_size < 100000 or not video or not audio_stream or duration <= 0:
        raise RuntimeError("Final MP4 failed FFprobe quality checks.")
    report["file_size_bytes"] = final.stat().st_size
    report["qa"] = {"has_video": True, "has_audio": True, "duration_seconds": duration, "passed": True}
    (OUT / "render_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_status("completed", "MP4 rendered and passed FFprobe checks.", 100, {"file_size_bytes": final.stat().st_size, "duration_seconds": duration})
    print("[DELIVERED]", final.resolve(), "size:", final.stat().st_size, flush=True)
    print("[QA]", json.dumps(report), flush=True)
    return report

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--style", choices=STYLES, default="industrial")
    parser.add_argument("--language", default="English")
    parser.add_argument("--duration", type=int, default=180)
    parser.add_argument("--format", choices=("long", "short"), default="long")
    parser.add_argument("--brief", default="")
    parser.add_argument("--output-dir", default=str(ROOT / "output" / "local"))
    args = parser.parse_args()
    if not 20 <= args.duration <= 900:
        raise SystemExit("duration must be 20-900 seconds")
    global CURRENT_JOB
    CURRENT_JOB = {"format": args.format}
    set_output_dir(args.output_dir)
    write_status("starting", "Starting local multi-agent production.", 2)
    try:
        job = build_agents(args.topic, args.style, args.language, args.duration, args.brief)
        job["format"] = args.format
        (OUT / "job.json").write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        print("[RESEARCH]", str(job["research"])[:900], flush=True)
        print("[SCRIPT]", job["script"].get("title"), flush=True)
        print("[DIRECTOR]", job["direction"].get("visual_bible", ""), flush=True)
        report = render(job)
        report_cloud_completion(True, report=report)
    except Exception as exc:
        write_status("failed", str(exc), 0)
        report_cloud_completion(False, error=str(exc))
        raise

if __name__ == "__main__":
    main()
