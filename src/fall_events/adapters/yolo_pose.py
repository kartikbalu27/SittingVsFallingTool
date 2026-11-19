"""Pose adapter: video -> poses.jsonl in the team's per-frame YOLO format.

The ONLY file in the package that imports ultralytics (imported lazily inside `extract`).
Runs a YOLO pose model with ByteTrack on every frame, at the clip's own frame rate.
`frame_record` is a pure function (numpy in, dict out) so the format can be tested offline.

Output line (one per frame, like the team's example):
  {"frame_idx", "timestamp_s", "objects": [{"class","bbox","confidence","track_id"}],
   "poses": [{"person_idx","keypoints": [[x,y,conf] x 17]}], "frame_w", "frame_h"}
`poses[i].person_idx` is the index of the matching entry in `objects`. `track_id` is null when
the tracker has not yet assigned an ID. A sidecar `<out>.meta.json` records versions, device,
model hash and runtime.
"""

from __future__ import annotations

import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np

DEFAULT_MODEL = Path(__file__).resolve().parents[3] / "models" / "yolo11n-pose.pt"
TRACKER = "bytetrack.yaml"
WARMUP_FRAMES = 10  # excluded from the steady-state speed (model load, GPU set-up)


def frame_record(frame_idx: int, fps: float, w: int, h: int, boxes: np.ndarray, confs: np.ndarray,
                 ids: np.ndarray | None, kps: np.ndarray) -> dict:
    """boxes (N,4) xyxy, confs (N,), ids (N,) or None, kps (N,17,3) -> one team-format record."""
    objects, poses = [], []
    for i in range(len(boxes)):
        tid = None if ids is None else int(ids[i])
        objects.append({"class": "person", "bbox": [round(float(v), 1) for v in boxes[i]],
                        "confidence": round(float(confs[i]), 3), "track_id": tid})
        poses.append({"person_idx": i, "keypoints": [[round(float(x), 1), round(float(y), 1), round(float(c), 3)]
                                                     for x, y, c in kps[i]]})
    return {"frame_idx": frame_idx, "timestamp_s": round(frame_idx / fps, 4), "objects": objects,
            "poses": poses, "frame_w": w, "frame_h": h}


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pick_device(requested: str | None = None) -> str:
    if requested:
        return requested
    import torch
    return "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"


def extract(video: str | Path, out: str | Path, model_path: str | Path = DEFAULT_MODEL,
            device: str | None = None, conf: float = 0.25, imgsz: int = 640) -> dict:
    """Run pose + tracking on every frame of `video`; write `out` (jsonl) and `out`.meta.json."""
    import cv2
    import torch
    import ultralytics
    from ultralytics import YOLO

    video, out, model_path = Path(video), Path(out), Path(model_path)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    device = pick_device(device)
    model = YOLO(str(model_path))

    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    stamps = []  # time each frame's result became available
    n = 0
    with open(out, "w") as f:
        # persist=True keeps the tracker state across frames; classes=[0] = person only.
        for n, r in enumerate(model.track(source=str(video), stream=True, persist=True, tracker=TRACKER,
                                          classes=[0], conf=conf, imgsz=imgsz, device=device, verbose=False)):
            b, k = r.boxes, r.keypoints
            if b is None or len(b) == 0:
                rec = frame_record(n, fps, w, h, np.zeros((0, 4)), np.zeros(0), None, np.zeros((0, 17, 3)))
            else:
                ids = b.id.cpu().numpy() if b.id is not None else None
                rec = frame_record(n, fps, w, h, b.xyxy.cpu().numpy(), b.conf.cpu().numpy(), ids,
                                   k.data.cpu().numpy())
            f.write(json.dumps(rec) + "\n")
            stamps.append(time.perf_counter())
        n += 1
    elapsed = time.perf_counter() - t0
    steady = (len(stamps) - 1 - WARMUP_FRAMES) / (stamps[-1] - stamps[WARMUP_FRAMES]) \
        if len(stamps) > WARMUP_FRAMES + 1 else None

    meta = {"video": video.name, "frames": n, "expected_frames": n_frames, "fps": fps, "frame_w": w, "frame_h": h,
            "model": model_path.name, "model_sha256": _sha256(model_path), "tracker": TRACKER,
            "conf": conf, "imgsz": imgsz, "device": device, "ultralytics": ultralytics.__version__,
            "torch": torch.__version__, "machine": platform.machine(), "platform": platform.platform(),
            "elapsed_s": round(elapsed, 2), "pose_fps_overall": round(n / elapsed, 2),
            "pose_fps_steady": round(steady, 2) if steady else None, "warmup_frames_excluded": WARMUP_FRAMES,
            "note": "overall includes model load and GPU set-up; steady excludes the first warmup frames"}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=2))
    return meta
