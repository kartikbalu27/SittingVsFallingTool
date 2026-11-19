"""The held-out freeze. configs/FROZEN.sha256 holds the sha256 of configs/default.yaml at the freeze
(git tag `heldout-freeze`). Held-out clips can be run only when that file exists AND the current config
still matches it, so the held-out run can't silently use a changed config."""

from __future__ import annotations

from pathlib import Path

FROZEN = Path(__file__).resolve().parents[2] / "configs" / "FROZEN.sha256"


def frozen_sha() -> str | None:
    return FROZEN.read_text().strip() if FROZEN.exists() else None


def check(split: str, config_sha: str) -> None:
    """Raise SystemExit unless `split` may be used with this config."""
    if split == "dev":
        return
    f = frozen_sha()
    if f is None:
        raise SystemExit(f"split {split!r}: held-out and demo clips are not used before the freeze (Step 7)")
    if f != config_sha:
        raise SystemExit(f"split {split!r}: the config (sha {config_sha[:12]}) is not the frozen one ({f[:12]}); "
                         "held-out results must use the frozen config")
