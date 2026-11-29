from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DIR = ROOT / "local"
OUTPUT_ROOT = ROOT / "output" / "jobs"
UI_FILE = LOCAL_DIR / "studio.html"
CLOUD_API = os.environ.get("SHARIF_CLOUD_API", "https://sharif-automation.hatchable.site/api").rstrip("/")
LOCAL_URL = os.environ.get("LOCAL_STUDIO_URL", "http://127.0.0.1:8766").rstrip("/")
POLL_SECONDS = 12
ACTIVE_JOB: Optional[subprocess.Popen] = None
ACTIVE_JOB_ID: Optional[str] = None
ACTIVE_LOCK = threading.Lock()
STOP_EVENT = threading.Event()
CLOUD_THREAD = None

def load_dotenv():
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value

load_dotenv()
app = FastAPI(title="Sharif Automation Video Studio", version="0.4.0")

class JobInput(BaseModel):
    topic: str = Field(min_length=3, max_length=500)
    style: str = "industrial"
    language: str = "English"
    duration: int = Field(default=180, ge=20, le=900)
    format: str = "long"
    brief: str = Field(default="", max_length=5000)

def read_status(job_id):
    folder = OUTPUT_ROOT / str(job_id)
    status_path = folder / "status.json"
    if status_path.exists():
        try:
            return json.loads(status_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"stage": "queued", "message": "Waiting for local worker.", "progress": 0}

def cloud_request(path, payload=None):
    token = os.environ.get("LOCAL_WORKER_TOKEN", "").strip()
    if not token:
        return None
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        CLOUD_API + path, data=data, method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        print("[CLOUD]", path, exc.code, detail, flush=True)
    except Exception as exc:
        print("[CLOUD]", path, str(exc), flush=True)
    return None

def is_busy():
    global ACTIVE_JOB, ACTIVE_JOB_ID
    with ACTIVE_LOCK:
        if ACTIVE_JOB is not None and ACTIVE_JOB.poll() is None:
            return True
        ACTIVE_JOB = None
        ACTIVE_JOB_ID = None
        return False

def start_job(payload, job_id=None, claim_token=None):
    global ACTIVE_JOB, ACTIVE_JOB_ID
    with ACTIVE_LOCK:
        if ACTIVE_JOB is not None and ACTIVE_JOB.poll() is None:
            raise RuntimeError("Another video is currently being rendered. Wait for it to finish.")
        jid = str(job_id or uuid.uuid4().hex[:12])
        folder = OUTPUT_ROOT / jid
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "status.json").write_text(json.dumps({
            "stage": "queued", "message": "Job accepted by local studio.",
            "progress": 1, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S")
        }, indent=2), encoding="utf-8")
        cmd = [
            sys.executable, str(LOCAL_DIR / "worker.py"),
            "--topic", str(payload.get("topic", "")),
            "--style", str(payload.get("style", "industrial")),
            "--language", str(payload.get("language", "English")),
            "--duration", str(int(payload.get("duration_seconds", payload.get("duration", 180)))),
            "--format", str(payload.get("format", "long")),
            "--brief", str(payload.get("requirements", payload.get("brief", ""))),
            "--output-dir", str(folder)
        ]
        env = os.environ.copy()
        if job_id is not None:
            env["CLOUD_JOB_ID"] = str(job_id)
            env["CLOUD_CLAIM_TOKEN"] = str(claim_token or "")
            env["SHARIF_CLOUD_API"] = CLOUD_API
            env["LOCAL_STUDIO_URL"] = LOCAL_URL
        log = open(folder / "worker.log", "a", encoding="utf-8")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            ACTIVE_JOB = subprocess.Popen(
                cmd, cwd=str(ROOT), env=env, stdout=log, stderr=subprocess.STDOUT,
                creationflags=flags
            )
        finally:
            log.close()
        ACTIVE_JOB_ID = jid
        print("[LOCAL] Started job", jid, "PID", ACTIVE_JOB.pid, flush=True)
        return jid

def cloud_worker_loop():
    print("[CLOUD] Local queue worker started.", flush=True)
    while not STOP_EVENT.is_set():
        token = os.environ.get("LOCAL_WORKER_TOKEN", "").strip()
        if token and not is_busy():
            claim = cloud_request("/worker/claim", {})
            job = (claim or {}).get("job")
            if job:
                try:
                    start_job(job, job_id=job.get("id"), claim_token=job.get("claim_token"))
                except Exception as exc:
                    print("[CLOUD] Could not start claimed job:", str(exc), flush=True)
        STOP_EVENT.wait(POLL_SECONDS)
    print("[CLOUD] Local queue worker stopped.", flush=True)

@app.on_event("startup")
def on_startup():
    global CLOUD_THREAD
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    if os.environ.get("LOCAL_WORKER_TOKEN", "").strip():
        CLOUD_THREAD = threading.Thread(target=cloud_worker_loop, daemon=True)
        CLOUD_THREAD.start()
    else:
        print("[CLOUD] Queue polling disabled: LOCAL_WORKER_TOKEN is not configured.", flush=True)

@app.on_event("shutdown")
def on_shutdown():
    STOP_EVENT.set()

@app.get("/", response_class=HTMLResponse)
def home():
    if not UI_FILE.exists():
        raise HTTPException(500, "Studio interface file is missing.")
    return HTMLResponse(UI_FILE.read_text(encoding="utf-8"))

@app.get("/api/health")
def health():
    import shutil as sh
    ollama_ok = False
    model_present = False
    try:
        with urllib.request.urlopen(os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/tags", timeout=3) as response:
            tags = json.loads(response.read().decode("utf-8"))
            ollama_ok = True
            model_present = any("qwen2.5:3b" in str(m.get("name", "")) for m in tags.get("models", []))
    except Exception:
        pass
    piper_model = os.environ.get("PIPER_MODEL", "")
    return {
        "ollama": ollama_ok, "qwen_3b": model_present,
        "ffmpeg": bool(sh.which("ffmpeg")), "ffprobe": bool(sh.which("ffprobe")),
        "piper": bool(sh.which("piper")),
        "piper_voice": bool(piper_model and Path(piper_model).exists()),
        "cloud_queue": bool(os.environ.get("LOCAL_WORKER_TOKEN", "").strip()),
        "render_mode": "licensed-photo-motion-graphics",
        "gpu_video_generation": False
    }

@app.get("/api/jobs")
def list_jobs():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    items = []
    for folder in OUTPUT_ROOT.iterdir():
        if not folder.is_dir():
            continue
        status = read_status(folder.name)
        job_file = folder / "job.json"
        job = {}
        if job_file.exists():
            try:
                job = json.loads(job_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        items.append({
            "id": folder.name, "status": status,
            "topic": job.get("topic", folder.name),
            "video_ready": (folder / "final.mp4").exists(),
            "updated_at": status.get("updated_at", "")
        })
    return {"jobs": sorted(items, key=lambda x: x.get("updated_at", ""), reverse=True)}

@app.post("/api/jobs")
def create_job(payload: JobInput):
    if payload.style not in {"industrial", "cinematic", "educational", "documentary", "social", "custom"}:
        raise HTTPException(400, "Unsupported style.")
    if payload.format not in {"long", "short"}:
        raise HTTPException(400, "Format must be long or short.")
    if is_busy():
        raise HTTPException(409, "A render is already running on this PC.")
    data = payload.model_dump()
    jid = start_job(data)
    return {"id": jid, "status": "queued", "message": "Production started on this PC."}

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    folder = OUTPUT_ROOT / job_id
    if not folder.exists():
        raise HTTPException(404, "Job not found.")
    status = read_status(job_id)
    job = {}
    if (folder / "job.json").exists():
        try:
            job = json.loads((folder / "job.json").read_text(encoding="utf-8"))
        except Exception:
            pass
    log_path = folder / "worker.log"
    tail = ""
    if log_path.exists():
        tail = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-35:])
    return {
        "id": job_id, "status": status, "job": job,
        "video_ready": (folder / "final.mp4").exists(), "log": tail
    }

@app.get("/api/jobs/{job_id}/video")
def get_video(job_id: str):
    path = OUTPUT_ROOT / job_id / "final.mp4"
    if not path.exists():
        raise HTTPException(404, "Video is not ready.")
    return FileResponse(path, media_type="video/mp4", filename="sharif-automation-%s.mp4" % job_id)

@app.get("/api/jobs/{job_id}/download")
def download_video(job_id: str):
    path = OUTPUT_ROOT / job_id / "final.mp4"
    if not path.exists():
        raise HTTPException(404, "Video is not ready.")
    return FileResponse(path, media_type="video/mp4", filename="sharif-automation-%s.mp4" % job_id)

@app.get("/api/jobs/{job_id}/captions")
def get_captions(job_id: str):
    path = OUTPUT_ROOT / job_id / "captions.srt"
    if not path.exists():
        raise HTTPException(404, "Captions are not ready.")
    return FileResponse(path, media_type="application/x-subrip", filename="captions.srt")
