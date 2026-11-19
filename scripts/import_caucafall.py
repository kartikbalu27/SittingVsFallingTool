"""Import the 16 chosen CAUCAFall clips (rule fixed in docs/CLIP_PLAN.md before any viewing).

    python scripts/import_caucafall.py "<path to .../CAUCAFall>" "<path to Week 4/Clips/caucafall/selected>"

For each (subject, activity): copies the original .avi to `selected/`, converts it to
cf_s<N>_<activity>/clip.mp4 (H.264, same size and frame rate, no other change) — under the repo's
data/ for dev clips, and under `<selected>/../heldout_mp4/` (outside the repo) for held-out clips — and
writes data/caucafall_sources.csv with the sha256 of each original and converted file.
Only metadata is read (ffprobe); no frames are inspected.
"""

import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

DOI = "10.17632/7w7fccy7ky.5"
SUBJECTS = {1: "dev", 2: "dev", 3: "heldout", 4: "heldout"}
ACTIVITIES = {"fall_forward": "Fall forward", "fall_backward": "Fall backwards",
              "sitting": "Sit down", "kneeling": "Kneel"}
ROOT = Path(__file__).resolve().parent.parent


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(p: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                          "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets:format=duration",
                          "-of", "json", str(p)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"w": s["width"], "h": s["height"], "fps": round(int(num) / int(den), 3),
            "frames": int(s["nb_read_packets"]), "duration_s": round(float(d["format"]["duration"]), 2)}


def main(src_root: Path, selected: Path) -> None:
    selected.mkdir(parents=True, exist_ok=True)
    rows = []
    for subj, split in SUBJECTS.items():
        for act_id, folder in ACTIVITIES.items():
            vids = sorted((src_root / f"Subject.{subj}" / folder).glob("*.avi"))
            if not vids:
                sys.exit(f"missing: Subject.{subj}/{folder} (rule: use the next subject number; edit SUBJECTS)")
            avi = vids[0]  # rule: first .avi by filename
            clip_id = f"cf_s{subj}_{act_id}"
            kept = selected / avi.name
            shutil.copy2(avi, kept)
            # Held-out clips stay outside the repo until the freeze (Step 7): next to `selected/`.
            base = ROOT / "data" if split == "dev" else selected.parent / "heldout_mp4"
            out = base / clip_id / "clip.mp4"
            out.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(avi), "-c:v", "libx264", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-an", str(out)], check=True)
            a, m = probe(avi), probe(out)
            if a["frames"] != m["frames"]:
                sys.exit(f"{clip_id}: frame count changed in conversion ({a['frames']} -> {m['frames']})")
            rows.append({"clip_id": clip_id, "split": split, "subject": subj, "activity_folder": folder,
                         "source_file": f"Subject.{subj}/{folder}/{avi.name}", "doi": DOI,
                         "avi_sha256": sha256(kept), "mp4_sha256": sha256(out), **a})
            print(f"{clip_id:22s} {split:8s} {a['w']}x{a['h']} {a['fps']} fps {a['frames']} frames {a['duration_s']} s")
    with open(ROOT / "data" / "caucafall_sources.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\n{len(rows)} clips imported; sources in data/caucafall_sources.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
