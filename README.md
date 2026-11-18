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

## Docs
`docs/EVENT_DEFINITIONS.md` (labels, alert policy), `docs/THRESHOLDS.md` (go/no-go limits), `docs/PAPER_NOTES.md`, `docs/GAPS.md`.

## Commands so far
`fall-events --version`, `fall-events check-poses <poses.jsonl>`. More are added step by step.
