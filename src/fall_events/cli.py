"""Command line entry point. Subcommands are added as the steps are built."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from . import __version__
from . import config as cfgmod
from . import freeze
from .adapters.yolo_pose import DEFAULT_MODEL  # module imports only numpy at top level
from . import labels as lab
from .schema import read_poses

DATA = Path(__file__).resolve().parents[2] / "data"


def _check_poses(args: argparse.Namespace) -> int:
    frames = read_poses(args.poses)
    n_persons = sum(len(f.persons) for f in frames)
    print(f"{args.poses}: {len(frames)} frames, {n_persons} person detections, OK")
    return 0


def _check_labels(args: argparse.Namespace) -> int:
    cfg, sha = cfgmod.load(args.config)
    d_max, min_tail = cfg["scoring"]["d_max_s"], cfg["scoring"]["min_tail_s"]
    manifest = {r["clip_id"]: r for r in csv.DictReader(open(DATA / "manifest.csv"))}
    ids = args.clips or [c for c, r in manifest.items() if r["split"] == args.split]
    bad = unchecked = 0
    counts = {"fall": 0, "fall (short tail, scored)": 0, "fall (censored)": 0, "nonfall": 0, "neither": 0}
    for cid in ids:
        path = DATA / cid / "labels_events.csv"
        if not path.exists():
            print(f"{cid:24s} MISSING labels_events.csv")
            bad += 1
            continue
        dur = float(manifest[cid]["duration_s"]) if manifest.get(cid, {}).get("duration_s") else None
        evs = lab.read(path)
        notes = []
        for ev in evs:
            for prob in lab.problems(ev, cid, dur):
                print(f"{cid:24s} PROBLEM: {ev.label}: {prob}")
                bad += 1
            unchecked += not ev.checked
            status = lab.tail_status(ev, dur, d_max, min_tail) if ev.kind == "fall" and dur is not None and ev.ground is not None else "full"
            if status == "censored":
                counts["fall (censored)"] += 1
                notes.append(f"censored: {dur - ev.ground:.2f} s after ground < {min_tail}")
            elif status == "short":
                counts["fall (short tail, scored)"] += 1
                notes.append(f"short tail: window ends at clip end, {dur - ev.ground:.2f} s after ground")
            else:
                counts[ev.kind] += 1
        summary = ", ".join(f"{e.label}" for e in evs) or "no events"
        print(f"{cid:24s} {summary}{'  [' + '; '.join(notes) + ']' if notes else ''}")
    print("\nTotals: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    print(f"Rows checked: {'all' if not unchecked else f'{unchecked} still checked=n'}")
    if bad:
        print("\nFAIL")
        return 1
    if unchecked:
        print("\nNOT YET: open each clip, fix any row, then set checked=y")
        return 1
    print("\nPASS")
    return 0


def _resolve_clip(args: argparse.Namespace) -> tuple[Path, Path]:
    """--clip ID uses data/ID/clip.mp4 and refuses clips whose manifest split isn't dev (before the freeze)."""
    if args.clip:
        split = {r["clip_id"]: r["split"] for r in csv.DictReader(open(DATA / "manifest.csv"))}.get(args.clip)
        if split is None:
            raise SystemExit(f"{args.clip}: not in data/manifest.csv")
        if split != "dev":
            if not getattr(args, "allow_heldout", False):
                raise SystemExit(f"{args.clip}: split is {split!r}, not dev; add --allow-heldout (only works after the freeze)")
            freeze.check(split, cfgmod.load(getattr(args, "config", None))[1])
        return DATA / args.clip / "clip.mp4", DATA / args.clip
    if not args.video:
        raise SystemExit("give --clip <id> or --video <file>")
    return Path(args.video), Path(args.out_dir or ".")


def _split_clips(split: str) -> list[str]:
    freeze.check(split, cfgmod.load(None)[1])
    return [r["clip_id"] for r in csv.DictReader(open(DATA / "manifest.csv")) if r["split"] == split]


def _each_clip(args: argparse.Namespace, one) -> int:
    if args.split:
        for cid in _split_clips(args.split):
            args.clip = cid
            one(args)
        return 0
    return one(args)


def _poses_one(args: argparse.Namespace) -> int:
    from .adapters import yolo_pose  # only this command needs ultralytics

    video, outdir = _resolve_clip(args)
    out = Path(args.out) if args.out and not args.split else outdir / "poses.jsonl"
    meta = yolo_pose.extract(video, out, model_path=args.model, device=args.device)
    name = args.clip or video.name
    print(f"{name:24s} {meta['frames']} frames at {meta['fps']:g} fps | steady {meta['pose_fps_steady']} "
          f"frames/s on {meta['device']} (overall {meta['pose_fps_overall']}, incl. start-up) -> {out}")
    return 0


def _poses(args: argparse.Namespace) -> int:
    return _each_clip(args, _poses_one)


def _overlay_one(args: argparse.Namespace) -> int:
    from . import overlay

    video, outdir = _resolve_clip(args)
    poses = Path(args.poses) if args.poses and not args.split else outdir / "poses.jsonl"
    out = Path(args.out) if args.out and not args.split else outdir / "overlay.mp4"
    print(f"wrote {overlay.render(video, poses, out)}")
    return 0


def _overlay(args: argparse.Namespace) -> int:
    return _each_clip(args, _overlay_one)


def _quality(args: argparse.Namespace) -> int:
    from . import quality

    cfg, sha = cfgmod.load(args.config)
    det = cfg["detector"]
    manifest = {r["clip_id"]: r for r in csv.DictReader(open(DATA / "manifest.csv"))}
    ids = args.clips or _split_clips(args.split)
    cols = ["clip", "frames", "no person", "2+ boxes", "duplicates", "no torso", "no head", "IDs", "ID changes",
            "longest gap s", "fall-window torso", "pose fps (steady)"]
    rows = []
    for cid in ids:
        p = DATA / cid / "poses.jsonl"
        if not p.exists():
            print(f"{cid}: no poses.jsonl (run `fall-events poses --clip {cid}`)")
            continue
        falls = []
        lp = DATA / cid / "labels_events.csv"
        if lp.exists():
            falls = [(e.onset, e.ground) for e in lab.read(lp) if e.label == "fall"]
        q = quality.summarise_file(p, kp_min=det["kp_min_conf"], det_min=det["det_min_conf"],
                                   dup_overlap=det["dup_overlap"], falls=falls, persist_s=det["persist_s"])
        sp = quality.meta_speed(p)
        pct = lambda k: f"{q[k]} ({100 * q[k] / q['frames']:.0f}%)" if q[k] else "0"
        rows.append([cid, q["frames"], pct("no_person"), pct("multi_box"), pct("duplicate_boxes"),
                     pct("main_no_torso"), pct("main_no_head"), len(q["track_ids"]), q["id_changes"],
                     q["longest_gap_s"], ", ".join(f"{100 * c:.0f}%" for c in q["fall_window_torso"] if c is not None) or "-",
                     sp.get("fps_steady", "-")])
    md = ["# Pose data quality (" + ("selected clips" if args.clips else args.split) + ")", "",
          f"Pose model and tracker from each clip's `poses.jsonl.meta.json`. Config sha256 `{sha[:12]}`: "
          f"keypoint min conf {det['kp_min_conf']}, box min conf {det['det_min_conf']}, duplicate overlap {det['dup_overlap']}.",
          "", "- **no person**: frames with no person box. **2+ boxes**: frames with more than one box; "
          "**duplicates**: of those, two boxes on one person.",
          "- **no torso / no head**: the main box lacks a shoulder or a hip / any head point.",
          "- **ID changes**: the main person's track ID changed (a broken track). Every dev clip has one person.",
          "- **fall-window torso**: share of frames from onset to ground + P with torso keypoints, per labelled fall.",
          "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join(str(v) for v in r) + " |" for r in rows]
    tag = "selected" if args.clips else args.split
    out = Path(args.out) if args.out else DATA.parent / "reports" / f"pose_quality_{tag}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md[-len(rows) - 2:]))
    print(f"\nwrote {out}")
    return 0


def _detect(args: argparse.Namespace) -> int:
    import json
    import time

    from . import detector

    cfg, sha = cfgmod.load(args.config)
    if args.clip:
        _resolve_clip(args)  # applies the held-out guard
        poses = DATA / args.clip / "poses.jsonl"
    elif args.poses:
        poses = Path(args.poses)
    else:
        raise SystemExit("give --poses <file> or --clip <id>")
    frames = read_poses(poses)
    t0 = time.perf_counter()
    events = detector.run(frames, cfg)
    ms = 1000 * (time.perf_counter() - t0) / max(len(frames), 1)
    rows = [e.row(sha) for e in events]
    out = Path(args.out) if args.out else (DATA / args.clip / "events.jsonl" if args.clip else Path("events.jsonl"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    alerts = [r for r in rows if r["alert"]]
    print(f"{poses}: {len(frames)} frames, {len(rows)} event(s), {len(alerts)} alert(s); "
          f"event logic {ms:.2f} ms/frame; config {sha[:12]} -> {out}")
    for r in rows:
        ev = r["evidence"]
        when = f"ALERT at {r['alert_time_s']:.2f} s" if r["alert"] else f"no alert ({ev.get('closed')})"
        print(f"  track {r['track_id']} {r['event_type']:14s} start {r['event_start_s']:.2f} s  {when}  score {r['score']}")
    return 0


def _jev_one(args: argparse.Namespace) -> int:
    from .adapters import jev  # only this command needs typesafe-sdk

    video, outdir = _resolve_clip(args)
    r = jev.run_clip(video, outdir, max_requests=args.max_requests, dry_run=args.dry_run)
    name = args.clip or video.name
    if args.dry_run:
        print(f"{name:24s} {r['frames']} frames, {r['new_calls']} new call(s) needed, about ${r['est_cost_usd']}")
    else:
        print(f"{name:24s} {r['frames']} frames, {r['new_calls']} new call(s), {r['failed']} failed -> {outdir / 'jev.csv'}")
    return 0


def _jev(args: argparse.Namespace) -> int:
    return _each_clip(args, _jev_one)


def _run(args: argparse.Namespace) -> int:
    """New clip, one command: poses -> events -> overlay. Nothing in data/ is touched."""
    import json
    import time

    from . import detector, overlay
    from .adapters import yolo_pose

    video, out_dir = Path(args.video), Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg, sha = cfgmod.load(args.config)
    meta = yolo_pose.extract(video, out_dir / "poses.jsonl", model_path=args.model, device=args.device)
    frames = read_poses(out_dir / "poses.jsonl")
    t0 = time.perf_counter()
    events = detector.run(frames, cfg)
    ms = 1000 * (time.perf_counter() - t0) / max(len(frames), 1)
    rows = [e.row(sha) for e in events]
    (out_dir / "events.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    if not args.no_overlay:
        overlay.render(video, out_dir / "poses.jsonl", out_dir / "overlay.mp4", cfg["detector"]["kp_min_conf"])
    print(f"{video.name}: {meta['frames']} frames at {meta['fps']:g} fps; pose {meta['pose_fps_steady']} frames/s "
          f"(steady) on {meta['device']}; event logic {ms:.3f} ms/frame; config {sha[:12]}")
    alerts = [r for r in rows if r["alert"]]
    print(f"{len(rows)} event(s), {len(alerts)} alert(s) -> {out_dir / 'events.jsonl'}")
    for r in rows:
        ev = r["evidence"]
        when = f"ALERT at {r['alert_time_s']:.2f} s" if r["alert"] else f"no alert ({ev.get('closed')})"
        print(f"  track {r['track_id']} (raw {r['raw_track_ids']}) {r['event_type']}: start {r['event_start_s']:.2f} s, "
              f"{when}, score {r['score']}, path/peak speed {ev.get('path', '-')}/{ev['peak_head_speed']}")
    return 0


def _reproduce(args: argparse.Namespace) -> int:
    """Every metric from committed files (poses.jsonl, labels, jev.csv): no network, no GPU."""
    from . import report

    rc = report.evaluate_split("dev", None, DATA, write=True)
    if freeze.frozen_sha():
        has = [r["clip_id"] for r in csv.DictReader(open(DATA / "manifest.csv"))
               if r["split"] == "heldout" and (DATA / r["clip_id"] / "poses.jsonl").exists()]
        if has:
            rc |= report.evaluate_split("heldout", None, DATA, write=True)
    return rc


def _evaluate(args: argparse.Namespace) -> int:
    from . import report

    return report.evaluate_split(args.split, args.config, DATA, write=not args.no_write)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="fall-events", description="Offline, causal sit-vs-fall event tool.")
    p.add_argument("--version", action="version", version=f"fall-events {__version__}")
    sub = p.add_subparsers(dest="cmd")

    def clip_args(c):
        c.add_argument("--clip", help="clip ID in data/ (dev clips only before the freeze)")
        c.add_argument("--video", help="any video file (alternative to --clip)")
        c.add_argument("--out-dir", help="folder for outputs when using --video (default: current folder)")
        c.add_argument("--allow-heldout", action="store_true", help="only after the freeze (Step 7)")
        c.add_argument("--split", help="run every clip in this split (dev only before the freeze)")

    c = sub.add_parser("poses", help="run YOLO pose + tracking on a video -> poses.jsonl (needs the [yolo] extra)")
    clip_args(c)
    c.add_argument("--out", help="poses.jsonl path (default: <folder>/poses.jsonl)")
    c.add_argument("--model", default=str(DEFAULT_MODEL), help="pose weights (default: models/yolo11n-pose.pt)")
    c.add_argument("--device", default=None, help="mps, cuda or cpu (default: best available)")
    c.set_defaults(func=_poses)
    c = sub.add_parser("overlay", help="draw boxes, IDs and keypoints onto the video, to check tracking")
    clip_args(c)
    c.add_argument("--poses", help="poses.jsonl (default: <folder>/poses.jsonl)")
    c.add_argument("--out", help="overlay.mp4 path (default: <folder>/overlay.mp4)")
    c.set_defaults(func=_overlay)
    c = sub.add_parser("detect", help="run the causal fall rule on a poses.jsonl -> events.jsonl (offline)")
    c.add_argument("--poses", help="any poses.jsonl in the team format")
    c.add_argument("--clip", help="clip ID in data/ (dev only before the freeze)")
    c.add_argument("--allow-heldout", action="store_true", help="only after the freeze (Step 7)")
    c.add_argument("--out", help="events.jsonl path (default: next to the input, or ./events.jsonl)")
    c.add_argument("--config", default=None)
    c.set_defaults(func=_detect, video=None, out_dir=None, split=None)
    c = sub.add_parser("jev", help="ask Jev about one frame every 0.5 s -> jev.csv (paid API; cached; needs [jev])")
    clip_args(c)
    c.add_argument("--dry-run", action="store_true", help="count the calls needed; no API calls")
    c.add_argument("--max-requests", type=int, default=100)
    c.set_defaults(func=_jev)
    c = sub.add_parser("run", help="NEW CLIP, ONE COMMAND: video -> poses.jsonl, events.jsonl, overlay.mp4 (needs [yolo])")
    c.add_argument("--video", required=True)
    c.add_argument("--out-dir", required=True)
    c.add_argument("--config", default=None)
    c.add_argument("--model", default=str(DEFAULT_MODEL))
    c.add_argument("--device", default=None)
    c.add_argument("--no-overlay", action="store_true")
    c.set_defaults(func=_run)
    c = sub.add_parser("reproduce", help="rebuild every report from committed files (offline, no GPU)")
    c.set_defaults(func=_reproduce)
    c = sub.add_parser("evaluate", help="event-level results for a split -> reports/<split>.md (offline)")
    c.add_argument("--split", default="dev")
    c.add_argument("--config", default=None)
    c.add_argument("--no-write", action="store_true", help="print only")
    c.set_defaults(func=_evaluate)
    c = sub.add_parser("quality", help="pose data-quality summary: missing people/keypoints, duplicate boxes, broken tracks")
    c.add_argument("clips", nargs="*", help="clip IDs (default: every clip in --split)")
    c.add_argument("--split", default="dev")
    c.add_argument("--config", default=None)
    c.add_argument("--out", help="markdown path (default: reports/pose_quality_<split>.md)")
    c.set_defaults(func=_quality)
    c = sub.add_parser("check-poses", help="validate a poses.jsonl file against the expected format")
    c.add_argument("poses")
    c.set_defaults(func=_check_poses)
    c = sub.add_parser("check-labels", help="check the event labels against docs/EVENT_DEFINITIONS.md")
    c.add_argument("clips", nargs="*", help="clip IDs (default: every clip in --split)")
    c.add_argument("--split", default="dev")
    c.add_argument("--config", default=None)
    c.set_defaults(func=_check_labels)
    args = p.parse_args(argv)
    if not getattr(args, "func", None):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
