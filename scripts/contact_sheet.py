"""Contact sheets for labelling: one frame every STEP seconds, stamped with its time.

    python scripts/contact_sheet.py [clip_id ...]     # default: every dev clip in data/manifest.csv

Writes data/<clip_id>/contact_sheet.jpg. Refuses clips not marked `dev` unless --allow-heldout is given,
so held-out clips can't be looked at by accident before the freeze.
"""

import csv
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from fall_events import config, freeze  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STEP, COLS, THUMB_W = 0.25, 8, 240


def sheet(clip_id: str) -> Path:
    path = ROOT / "data" / clip_id / "clip.mp4"
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    thumbs, t = [], 0.0
    while round(t * fps) < n:
        cap.set(cv2.CAP_PROP_POS_FRAMES, round(t * fps))
        ok, img = cap.read()
        if not ok:
            break
        h, w = img.shape[:2]
        img = cv2.resize(img, (THUMB_W, round(h * THUMB_W / w)))
        cv2.rectangle(img, (0, 0), (62, 20), (0, 0, 0), -1)
        cv2.putText(img, f"{t:5.2f}", (3, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        thumbs.append(img)
        t = round(t + STEP, 2)
    th, tw = thumbs[0].shape[:2]
    rows = -(-len(thumbs) // COLS)
    out = np.zeros((rows * th, COLS * tw, 3), np.uint8)
    for i, im in enumerate(thumbs):
        r, c = divmod(i, COLS)
        out[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = im
    dest = path.parent / "contact_sheet.jpg"
    cv2.imwrite(str(dest), out, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(f"{clip_id:24s} {n} frames @ {fps:g} fps, {len(thumbs)} thumbs -> {dest.relative_to(ROOT)}")
    return dest


def main(argv: list[str]) -> None:
    allow = "--allow-heldout" in argv
    ids = [a for a in argv if not a.startswith("--")]
    split = {r["clip_id"]: r["split"] for r in csv.DictReader(open(ROOT / "data" / "manifest.csv"))}
    if not ids:
        ids = [c for c, s in split.items() if s == "dev"]
    for c in ids:
        if split.get(c) != "dev":
            if not allow:
                sys.exit(f"{c}: split is {split.get(c)!r}, not dev; add --allow-heldout (only works after the freeze)")
            freeze.check(split.get(c), config.load()[1])
        sheet(c)


if __name__ == "__main__":
    main(sys.argv[1:])
