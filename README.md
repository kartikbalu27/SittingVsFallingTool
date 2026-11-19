# fall-events

Offline, causal video-event tool: tells a deliberate sit from an accidental fall using person tracks and pose over time.

**Status: Week 4 case study, work in progress. Not validated. Not for use in a live safety workflow.**

## Install (Python 3.12+; developed on 3.14.6, Apple M2)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[yolo,jev,dev]"     # or just `pip install -e .` for the offline core
```
- The core (event logic, evaluation) needs only `numpy` and `PyYAML`.
- `[yolo]` is needed only for `fall-events poses` (Ultralytics, torch, OpenCV). Weights: `models/yolo11n-pose.pt`
  (sha256 `869e83fc…9dc0`, downloaded by Ultralytics on first use, git-ignored).
- `[jev]` is needed only to ask Jev new questions. Evaluation reads saved answers.
- Exact versions: `pyproject.toml` (direct pins) and `requirements.lock` (full freeze).

## Input format
One JSON object per frame, the same as the team's YOLO output. See `examples/team_sample_line.jsonl` and `src/fall_events/schema.py`.

## How the rule works
See the alert-policy table in `docs/EVENT_DEFINITIONS.md` and the docstring of `src/fall_events/detector.py`.

## Docs
`docs/EVENT_DEFINITIONS.md` (labels, alert policy), `docs/THRESHOLDS.md` (go/no-go limits), `docs/PAPER_NOTES.md`, `docs/GAPS.md`.

## Commands so far
| Command | What it does | Needs |
|---|---|---|
| `fall-events poses --video new.mp4 --out-dir out/` | YOLO pose + ByteTrack on every frame -> `poses.jsonl` (+ `.meta.json`: versions, model hash, device, speed) | `[yolo]` |
| `fall-events poses --clip <id>` / `--split dev` | same, for clips in `data/` (dev only before the freeze) | `[yolo]` |
| `fall-events overlay --clip <id>` / `--video ... --out-dir ...` | draws boxes, track IDs and keypoints onto the video, to check tracking by eye | `[yolo]` (OpenCV) + ffmpeg |
| `fall-events detect --poses poses.jsonl --out events.jsonl` | **the fall tool**: causal temporal rule -> one JSON line per event (track ID, start, alert time, type, score, evidence, config sha256) | core only |
| `fall-events detect --clip <id>` | same, for a dev clip in `data/` | core only |
| `fall-events evaluate --split dev` | event-level results against the labels -> `reports/dev.md` + `reports/dev_summary.json` | core only |
| `python scripts/tune_dev.py` | dev-only sensitivity sweep and grid -> `reports/tuning_dev.md` | core only |
| `fall-events quality --split dev` | data-quality table: no person, duplicate boxes, missing torso/head keypoints, broken tracks -> `reports/pose_quality_dev.md` | core only |
| `fall-events check-poses <poses.jsonl>` | validates a pose file against the team format | core only |
| `fall-events check-labels --split dev` | checks event labels against `docs/EVENT_DEFINITIONS.md` | core only |

More are added step by step.
