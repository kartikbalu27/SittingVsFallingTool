"""Draws boxes, track IDs and keypoints from a poses.jsonl onto the video, to check tracking by eye.

Needs OpenCV and ffmpeg (OpenCV comes with the [yolo] extra). Keypoints below `kp_min_conf` are drawn
grey, so missing-keypoint frames are easy to spot. Not used by the event logic.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .schema import read_poses

# COCO-17 skeleton
EDGES = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12),
         (11, 13), (13, 15), (12, 14), (14, 16), (0, 1), (0, 2), (1, 3), (2, 4)]
PALETTE = [(60, 76, 231), (113, 204, 46), (219, 152, 52), (15, 196, 241), (182, 89, 155), (156, 188, 26)]


def render(video: str | Path, poses: str | Path, out: str | Path, kp_min_conf: float = 0.3) -> Path:
    import cv2

    frames = {f.frame_idx: f for f in read_poses(poses)}
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                           "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", str(out)],
                          stdin=subprocess.PIPE)
    scale = max(1, round(h / 360))  # line widths and text scale with the frame size
    i = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        fr = frames.get(i)
        if fr is not None:
            for p in fr.persons:
                col = PALETTE[(p.track_id or 0) % len(PALETTE)] if p.track_id is not None else (160, 160, 160)
                x1, y1, x2, y2 = (int(v) for v in p.bbox)
                cv2.rectangle(img, (x1, y1), (x2, y2), col, scale)
                label = f"ID {p.track_id}" if p.track_id is not None else "no ID"
                cv2.putText(img, f"{label} | box conf {p.confidence:.2f}", (x1, max(12 * scale, y1 - 4 * scale)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4 * scale, col, scale, cv2.LINE_AA)
                if p.keypoints:
                    for a, b in EDGES:
                        (xa, ya, ca), (xb, yb, cb) = p.keypoints[a], p.keypoints[b]
                        if ca >= kp_min_conf and cb >= kp_min_conf:
                            cv2.line(img, (int(xa), int(ya)), (int(xb), int(yb)), col, scale)
                    for x, y, c in p.keypoints:
                        cv2.circle(img, (int(x), int(y)), 2 * scale, col if c >= kp_min_conf else (128, 128, 128), -1)
            if not fr.persons:
                cv2.putText(img, "NO PERSON", (10 * scale, 40 * scale), cv2.FONT_HERSHEY_SIMPLEX, 0.6 * scale,
                            (0, 0, 255), scale, cv2.LINE_AA)
        cv2.rectangle(img, (0, 0), (110 * scale, 18 * scale), (0, 0, 0), -1)
        cv2.putText(img, f"{i / fps:6.2f}s  #{i}", (3 * scale, 13 * scale), cv2.FONT_HERSHEY_SIMPLEX, 0.45 * scale,
                    (255, 255, 255), scale, cv2.LINE_AA)
        ff.stdin.write(img.tobytes())
        i += 1
    cap.release()
    ff.stdin.close()
    ff.wait()
    return out
