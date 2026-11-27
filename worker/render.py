import json
import os
import subprocess
import textwrap
import urllib.request
from pathlib import Path
from worker.assets import fetch_commons_images
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
ASSETS = OUT / "scenes"
OUT.mkdir(exist_ok=True)
ASSETS.mkdir(exist_ok=True)

def run(cmd):
    subprocess.run(cmd, check=True)

def payload():
    raw = os.environ.get("JOB_PAYLOAD", "{}")
    try:
        data = json.loads(raw)
    except Exception:
        data = {}
    if not data.get("topic") and os.environ.get("MANUAL_TOPIC"):
        data["topic"] = os.environ["MANUAL_TOPIC"]
    return data

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_script(topic, duration, requirements):
    # Deterministic, no-API narration: intentionally avoids fabricated wiring,
    # terminal names, parameter values, ratings or manufacturer-specific claims.
    sections = [
        ("THE ENGINEERING QUESTION", f"Today on Sharif Automation, we examine {topic}. The goal is to understand the engineering purpose of this subject, where it fits in an industrial system, and what an automation engineer should verify before applying it."),
        ("SYSTEM CONTEXT", "Begin with the complete system, not an isolated component. Identify the power path, the control path, the connected machine, and the operating conditions. A correct explanation must distinguish the general operating principle from the exact implementation used by a particular manufacturer."),
        ("HOW TO APPROACH IT", "Break the subject into functional blocks. Ask what enters the system, what processing or control takes place, and what leaves the system. Trace signals and energy conceptually, and use the manufacturer's documentation whenever a terminal, parameter, electrical rating, or protection function is involved."),
        ("PRACTICAL ENGINEERING CHECKS", "During commissioning, compare the installed equipment with the approved drawings and the exact model documentation. Confirm supply conditions, load requirements, protective devices, wiring methods, grounding, control interfaces, and safe isolation procedures. Do not transfer settings from another model without verification."),
        ("TROUBLESHOOTING METHOD", "When a fault occurs, record the exact alarm or symptom first. Check the operating state, recent changes, measured values, and relevant input and output signals. Change one variable at a time, document the result, and never bypass a protective function to force the machine to run."),
        ("KEY TAKEAWAY", "The reliable engineering method is simple: understand the system, verify the exact hardware and documentation, measure before changing settings, and record every commissioning decision. This is how industrial automation work remains safe, repeatable, and maintainable."),
        ("SHARIF AUTOMATION", "For more practical lessons on industrial electrical engineering, PLCs, drives, control panels, and automation systems, follow Sharif Automation. Subscribe for the next engineering walkthrough.")
    ]
    target_words = max(90, min(1800, int(duration / 60 * 155)))
    chosen = []
    for title, text in sections:
        chosen.append((title, text))
    narration = " ".join(t for _, t in chosen)
    words = narration.split()
    if len(words) > target_words:
        narration = " ".join(words[:target_words])
    elif len(words) < target_words:
        extra = "Use the relevant manufacturer's manual, approved electrical drawings, site risk assessment, and applicable standards as the authority for model-specific work. This video is an educational overview, not a substitute for site-specific engineering verification."
        while len(narration.split()) < target_words:
            narration += " " + extra
    return chosen, narration

def wrap(draw, text, fnt, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        candidate = (line + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=fnt)[2] <= max_width:
            line = candidate
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def make_card(index, title, body, topic, width, height, photo=None):
    if photo and Path(photo).exists():
        try:
            source = Image.open(photo).convert("RGB")
            scale = max(width / source.width, height / source.height)
            source = source.resize((int(source.width * scale), int(source.height * scale)), Image.Resampling.LANCZOS)
            left = (source.width - width) // 2
            top = (source.height - height) // 2
            im = source.crop((left, top, left + width, top + height)).filter(ImageFilter.GaussianBlur(radius=max(2, int(width*0.004))))
            im = ImageEnhance.Brightness(im).enhance(0.30)
            overlay = Image.new("RGB", (width, height), (5, 15, 28))
            im = Image.blend(im, overlay, 0.48)
        except Exception:
            im = Image.new("RGB", (width, height), (8, 18, 33))
    else:
        im = Image.new("RGB", (width, height), (8, 18, 33))
    d = ImageDraw.Draw(im)
    # Abstract industrial grid and signal traces; no fabricated equipment or wiring.
    for x in range(0, width, 80):
        d.line((x, 0, x, height), fill=(15, 34, 54), width=1)
    for y in range(0, height, 80):
        d.line((0, y, width, y), fill=(15, 34, 54), width=1)
    d.rounded_rectangle((width*0.06, height*0.08, width*0.94, height*0.92), radius=34, outline=(35, 88, 125), width=3)
    d.rounded_rectangle((width*0.09, height*0.12, width*0.25, height*0.15), radius=10, fill=(37, 148, 220))
    d.text((width*0.09, height*0.19), "SHARIF AUTOMATION", font=font(int(height*0.027), True), fill=(102, 190, 255))
    d.text((width*0.09, height*0.28), f"{index:02d} / 07", font=font(int(height*0.022)), fill=(126, 154, 183))
    title_font = font(int(height*0.045), True)
    y = int(height*0.37)
    for line in wrap(d, title, title_font, int(width*0.78))[:3]:
        d.text((width*0.09, y), line, font=title_font, fill=(238, 246, 255))
        y += int(height*0.065)
    body_font = font(int(height*0.018))
    y += int(height*0.025)
    for line in wrap(d, body, body_font, int(width*0.78))[:6]:
        d.text((width*0.09, y), line, font=body_font, fill=(159, 184, 208))
        y += int(height*0.035)
    d.line((width*0.09, height*0.83, width*0.91, height*0.83), fill=(40, 73, 101), width=2)
    d.text((width*0.09, height*0.85), "INDUSTRIAL AUTOMATION  •  SHARIF AUTOMATION", font=font(int(height*0.016)), fill=(111, 145, 176))
    path = ASSETS / f"scene_{index:02d}.png"
    im.save(path)
    return path

def main():
    data = payload()
    topic = str(data.get("topic") or "").strip()[:500]
    if not topic:
        raise ValueError("A video topic is required.")
    language = str(data.get("language") or "English")
    if language.lower() != "english":
        raise ValueError("The zero-key cloud worker currently supports English narration only. Persian TTS is not configured; no silent language substitution was made.")
    duration = max(30, min(900, int(data.get("duration_seconds") or 180)))
    fmt = "short" if data.get("format") == "short" else "long"
    width, height = (1080, 1920) if fmt == "short" else (1920, 1080)
    sections, narration = make_script(topic, duration, str(data.get("requirements") or ""))
    (OUT / "script.txt").write_text(narration, encoding="utf-8")
    (OUT / "job.json").write_text(json.dumps({"topic":topic,"format":fmt,"duration_seconds":duration,"language":language}, indent=2), encoding="utf-8")

    model = "en_US-lessac-medium"
    base = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/{model}"
    for suffix in [".onnx", ".onnx.json"]:
        dest = OUT / (model + suffix)
        if not dest.exists():
            urllib.request.urlretrieve(base + suffix, dest)
    piper_input = OUT / "narration.txt"
    piper_input.write_text(narration, encoding="utf-8")
    run(["piper", "--model", str(OUT/(model+".onnx")), "--config", str(OUT/(model+".onnx.json")), "--input_file", str(piper_input), "--output_file", str(OUT/"narration.wav")])

    # General-purpose industrial photography is used only as atmospheric b-roll.
    # No stock image is interpreted as a wiring diagram or model-specific technical evidence.
    photo_assets = fetch_commons_images(topic, ASSETS, limit=5)
    cards = []
    for i, (title, body) in enumerate(sections, 1):
        photo = photo_assets[(i - 1) % len(photo_assets)] if photo_assets else None
        cards.append(make_card(i, title, body, topic, width, height, photo=photo))
    audio_probe = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(OUT/"narration.wav")], text=True)
    audio_duration = float(audio_probe.strip())
    # Match the requested runtime while preserving pitch; atempo supports 0.5x–2.0x.
    tempo = max(0.5, min(2.0, audio_duration / duration))
    if abs(tempo - 1.0) > 0.01:
        adjusted = OUT / "narration_adjusted.wav"
        run(["ffmpeg", "-y", "-i", str(OUT/"narration.wav"), "-filter:a", f"atempo={tempo:.4f}", str(adjusted)])
        adjusted.replace(OUT / "narration.wav")
        audio_probe = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(OUT/"narration.wav")], text=True)
        audio_duration = float(audio_probe.strip())
    segment_duration = audio_duration / len(cards)
    clips = []
    for i, card in enumerate(cards, 1):
        clip = OUT / f"clip_{i:02d}.mp4"
        frames = max(1, round(segment_duration * 30))
        run(["ffmpeg","-y","-i",str(card),
             "-vf",f"scale={width}:{height},zoompan=z='min(zoom+0.0005,1.08)':d={frames}:s={width}x{height}:fps=30,format=yuv420p",
             "-an","-c:v","libx264","-preset","veryfast","-crf","22",str(clip)])
        clips.append(clip)
    concat_file = OUT / "concat.txt"
    concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
    silent = OUT / "silent.mp4"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat_file),"-c","copy",str(silent)])
    final = OUT / "final.mp4"
    run(["ffmpeg","-y","-i",str(silent),"-i",str(OUT/"narration.wav"),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(final)])
    probe = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration:stream=width,height","-of","json",str(final)], text=True)
    (OUT/"render_report.json").write_text(probe, encoding="utf-8")
    print("Rendered:", final, "size:", final.stat().st_size, "bytes")

if __name__ == "__main__":
    main()
