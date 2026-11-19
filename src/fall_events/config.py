"""Loads configs/default.yaml (or another file) and reports its sha256."""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

DEFAULT = Path(__file__).resolve().parents[2] / "configs" / "default.yaml"


def load(path: str | Path | None = None) -> tuple[dict, str]:
    p = Path(path) if path else DEFAULT
    raw = p.read_bytes()
    return yaml.safe_load(raw), hashlib.sha256(raw).hexdigest()
