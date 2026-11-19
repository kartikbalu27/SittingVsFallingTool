"""Jev adapter: video -> one frame every 0.5 s -> TypeSafe Jev yes/no -> data/<clip>/jev.csv.

The ONLY file that imports typesafe_sdk (lazily). Same set-up as Weeks 2-3, so answers are comparable:
  * frames: plain resize of the full video frame to 512x384 (no crop), JPEG quality 95, one every 0.5 s
  * model jev-1.14.0 (pinned), header TypeSafe-Danger-Zone-Images: true
  * question "Has the person fallen and is the person now on the ground?". This is the Week 2-3 question
    with "the man" made neutral, because several Week 4 clips show women. Every clip, old and new, is asked this
    same wording; the Week 2-3 answers are not reused (docs/GAPS.md, gap 36)
Every answer is cached (runs/jev_cache.jsonl, keyed by model + image hash + question), so re-running
costs nothing. A request cap stops a run before it gets expensive. The key is read from the
environment or the repo's .env (TYPESAFE_API_KEY), and is never printed.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "runs" / "jev_cache.jsonl"
MODEL = "jev-1.14.0"
QUESTION = "Has the person fallen and is the person now on the ground?"
HEADERS = {"TypeSafe-Danger-Zone-Images": "true"}
SIZE = (512, 384)
STEP_S = 0.5
PRICE_PER_M_IN = 0.042
COLUMNS = ["time_s", "frame", "p_yes", "answer", "confidence", "latency_s", "in_tokens", "cost_usd", "model", "source"]


def _load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def extract_frames(video: Path, out_dir: Path) -> list[tuple[float, Path]]:
    """One 512x384 JPEG every STEP_S seconds, named tNN.N.jpg (same as clip-eval/frames.py)."""
    from PIL import Image

    fps_txt = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=r_frame_rate", "-of", "csv=p=0", str(video)], capture_output=True, text=True,
                             check=True).stdout.strip()
    num, den = fps_txt.split("/")
    fps = int(num) / int(den)
    w, h = SIZE
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    out_dir.mkdir(parents=True, exist_ok=True)
    out, t = [], 0.0
    while round(t * fps) < len(frames):
        p = out_dir / f"t{t:04.1f}.jpg"
        Image.fromarray(frames[round(t * fps)]).save(p, quality=95)
        out.append((t, p))
        t = round(t + STEP_S, 2)
    return out


def _key(image: Path) -> str:
    return hashlib.sha256(f"{MODEL}|{hashlib.sha256(image.read_bytes()).hexdigest()}|{QUESTION}".encode()).hexdigest()


def _cached(key: str) -> dict | None:
    if not CACHE.exists():
        return None
    hit = None
    for line in CACHE.read_text().splitlines():
        row = json.loads(line)
        if row["key"] == key:
            hit = row["answer"]
    return hit


def ask(image: Path) -> dict:
    from typesafe_sdk import Image, Noul, TypeSafeClient

    _load_env()
    with TypeSafeClient() as client:
        t0 = time.perf_counter()
        res = client.system_one(state={"frame": Image(image)}, questions={"q": Noul(instructions=QUESTION)},
                                model=MODEL, extra_headers=HEADERS)
        lat = time.perf_counter() - t0
    return {"p_yes": res.nouls["q"].noul, "latency_s": lat, "in_tokens": res.usage.input_tokens, "model": res.model}


def run_clip(video: Path, clip_dir: Path, max_requests: int = 100, dry_run: bool = False) -> dict:
    frames = extract_frames(video, clip_dir / "frames")
    todo = [(t, p) for t, p in frames if _cached(_key(p)) is None]
    if dry_run:
        return {"frames": len(frames), "new_calls": len(todo), "est_cost_usd": round(len(todo) * 850 * PRICE_PER_M_IN / 1e6, 5)}
    calls = failed = 0
    rows = []
    for t, p in frames:
        k = _key(p)
        a = _cached(k)
        if a is None:
            if calls >= max_requests:
                raise SystemExit(f"stopped: request cap of {max_requests} reached; re-run to continue (answers so far are cached)")
            calls += 1
            try:
                a = ask(p)
            except Exception as e:  # noqa: BLE001  record and move on; a re-run retries it
                failed += 1
                print(f"  {t:4.1f} s: Jev call failed ({type(e).__name__}); will retry on the next run")
                rows.append({"time_s": t, "frame": p.name, "p_yes": "", "answer": "error", "confidence": "",
                             "latency_s": "", "in_tokens": "", "cost_usd": "", "model": MODEL, "source": "week4"})
                continue
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with CACHE.open("a") as f:
                f.write(json.dumps({"key": k, "answer": a}) + "\n")
        py = a["p_yes"]
        rows.append({"time_s": t, "frame": p.name, "p_yes": round(py, 4), "answer": "yes" if py >= 0.5 else "no",
                     "confidence": round(max(py, 1 - py), 4), "latency_s": round(a["latency_s"], 3),
                     "in_tokens": a["in_tokens"], "cost_usd": round(a["in_tokens"] * PRICE_PER_M_IN / 1e6, 8),
                     "model": a.get("model", MODEL), "source": "week4"})
    with open(clip_dir / "jev.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return {"frames": len(frames), "new_calls": calls, "failed": failed}
