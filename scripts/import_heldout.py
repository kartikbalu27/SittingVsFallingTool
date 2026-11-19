"""Step 8: bring the held-out clips into the repo. Works only after the freeze (configs/FROZEN.sha256).

    python scripts/import_heldout.py

Flow held-out clips: Fortune AI Docs/Week 4/Clips/heldout/<id>.mp4 -> data/<id>/clip.mp4
CAUCAFall held-out clips: Week 4/Clips/caucafall/heldout_mp4/<id>/clip.mp4 -> data/<id>/clip.mp4
Fills duration_s in data/manifest.csv for those rows (from ffprobe). No model is run.
"""

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from fall_events import config, freeze  # noqa: E402

CLIPS = Path("/Users/venkatbalu/Documents/Fortune AI Docs/Week 4/Clips")
freeze.check("heldout", config.load()[1])
rows = list(csv.DictReader(open(ROOT / "data" / "manifest.csv")))
for r in rows:
    if r["split"] != "heldout":
        continue
    cid = r["clip_id"]
    src = CLIPS / "heldout" / f"{cid}.mp4" if r["source"] == "flow" else CLIPS / "caucafall" / "heldout_mp4" / cid / "clip.mp4"
    if not src.exists():
        sys.exit(f"missing: {src}")
    dst = ROOT / "data" / cid / "clip.mp4"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(dst)],
                                  capture_output=True, text=True, check=True).stdout)
    r["duration_s"] = f"{float(d['format']['duration']):.2f}"
    print(f"{cid:24s} {r['duration_s']} s <- {src}")
w = csv.DictWriter(open(ROOT / "data" / "manifest.csv", "w", newline=""), fieldnames=list(rows[0].keys()))
w.writeheader()
w.writerows(rows)
