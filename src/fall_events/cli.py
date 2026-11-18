"""Command line entry point. Subcommands are added as the steps are built."""

from __future__ import annotations

import argparse

from . import __version__
from .schema import read_poses


def _check_poses(args: argparse.Namespace) -> int:
    frames = read_poses(args.poses)
    n_persons = sum(len(f.persons) for f in frames)
    print(f"{args.poses}: {len(frames)} frames, {n_persons} person detections, OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="fall-events", description="Offline, causal sit-vs-fall event tool.")
    p.add_argument("--version", action="version", version=f"fall-events {__version__}")
    sub = p.add_subparsers(dest="cmd")
    c = sub.add_parser("check-poses", help="validate a poses.jsonl file against the expected format")
    c.add_argument("poses")
    c.set_defaults(func=_check_poses)
    args = p.parse_args(argv)
    if not getattr(args, "func", None):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
