from __future__ import annotations

import base64
import hashlib
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

REPOSITORY = "engineersharifali-netizen/my-video-studio"
BRANCH = "main"
API = "https://api.github.com"
AAD = b"sharif-video-queue-v1"

def get_token():
    return (os.environ.get("GITHUB_TOKEN") or os.environ.get("GITHUB_ACTIONS_TOKEN") or "").strip()

def _key():
    token = get_token()
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not configured in the local .env file.")
    return hashlib.sha256(token.encode("utf-8")).digest()

def _encrypt_payload(payload):
    nonce = os.urandom(12)
    plaintext = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    encrypted = AESGCM(_key()).encrypt(nonce, plaintext, AAD)
    return base64.b64encode(nonce + encrypted).decode("ascii")

def _decrypt_payload(encoded):
    raw = base64.b64decode(str(encoded).replace("\n", "").replace("\r", ""))
    if len(raw) < 29:
        raise ValueError("Encrypted queue payload is too short.")
    nonce, encrypted = raw[:12], raw[12:]
    plaintext = AESGCM(_key()).decrypt(nonce, encrypted, AAD)
    return json.loads(plaintext.decode("utf-8"))

def _request(method, path, payload=None):
    token = get_token()
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not configured in the local .env file.")
    url = API + path
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "SharifAutomation-LocalVideoWorker"
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:700]
        if exc.code == 409:
            return None
        raise RuntimeError("GitHub API %s %s: %s" % (exc.code, path, detail))

def _contents_path(path):
    return "/repos/%s/contents/%s?ref=%s" % (
        REPOSITORY, urllib.parse.quote(path, safe="/"), BRANCH
    )

def get_queue_job(job_id):
    result = _request("GET", _contents_path("queue/jobs/%s.json" % job_id))
    if not result or not result.get("content"):
        return None
    return result, _decrypt_payload(result["content"])

def put_queue_job(path, payload, sha=None, message="Update video job"):
    encoded = _encrypt_payload(payload)
    body = {"message": message, "content": encoded, "branch": BRANCH}
    if sha:
        body["sha"] = sha
    return _request("PUT", "/repos/%s/contents/%s" % (
        REPOSITORY, urllib.parse.quote(path, safe="/")
    ), body)

def claim_next_job():
    try:
        listing = _request("GET", _contents_path("queue/jobs"))
    except RuntimeError as exc:
        if "GitHub API 404" in str(exc):
            return None
        raise
    if not isinstance(listing, list):
        return None
    for item in sorted(listing, key=lambda x: x.get("name", "")):
        name = item.get("name", "")
        if not name.endswith(".json"):
            continue
        job_id = name[:-5]
        if not job_id.isdigit():
            continue
        try:
            file_data, job = get_queue_job(job_id)
            if not job or job.get("status") != "queued":
                continue
            claim_token = uuid.uuid4().hex
            job.update({
                "status": "running",
                "stage": "local_worker_claimed",
                "progress": 2,
                "claim_token": claim_token,
                "worker_id": os.environ.get("COMPUTERNAME", "windows-local-worker"),
                "started_at": datetime.now(timezone.utc).isoformat()
            })
            saved = put_queue_job(
                "queue/jobs/%s.json" % job_id, job, sha=file_data.get("sha"),
                message="Claim local video job #%s" % job_id
            )
            if saved:
                return job
        except Exception as exc:
            print("[GITHUB QUEUE] Skipping %s: %s" % (name, exc), flush=True)
    return None

def update_queue_job(job_id, claim_token, updates, message=None):
    if not job_id or not claim_token:
        return False
    file_data, job = get_queue_job(job_id)
    if not file_data or not job:
        return False
    if job.get("claim_token") != claim_token:
        print("[GITHUB QUEUE] Claim token mismatch for job", job_id, flush=True)
        return False
    job.update(updates)
    job["updated_at"] = datetime.now(timezone.utc).isoformat()
    saved = put_queue_job(
        "queue/jobs/%s.json" % job_id, job, sha=file_data.get("sha"),
        message=message or "Update local video job #%s" % job_id
    )
    return bool(saved)
