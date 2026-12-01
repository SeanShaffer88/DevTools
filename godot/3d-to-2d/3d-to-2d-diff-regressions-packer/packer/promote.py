"""The gate: only a passing candidate overwrites the Godot-facing asset.

Promotion keeps a timestamped backup of the previous build under
.packer/backups/ so a bad bake that *was* forced through can be rolled back
with `packer rollback`.
"""
from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path

from . import godot
from .config import Config


class GateError(RuntimeError):
    pass


def promote(cfg: Config, asset, report, force: bool = False) -> dict:
    """Copy candidate -> target if the verdict allows it. Returns info dict."""
    verdict = report.verdict if report else "PASS"
    if verdict == "FAIL" and not force:
        raise GateError(
            f"{asset.name}: verdict FAIL — {len(report.regressions)} regression frame(s); "
            "candidate kept in staging, Godot asset untouched (use --force to override)")
    candidate = cfg.abspath(asset.candidate)
    target = cfg.abspath(asset.target)
    if not candidate.exists():
        raise FileNotFoundError(f"candidate not found: {candidate}")
    target.parent.mkdir(parents=True, exist_ok=True)

    backup = None
    if target.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        bdir = cfg.abspath(cfg.state_dir) / "backups" / asset.name
        bdir.mkdir(parents=True, exist_ok=True)
        backup = bdir / f"{stamp}_{target.name}"
        shutil.copy2(target, backup)

    shutil.copy2(candidate, target)
    outputs = godot.write_godot_outputs(cfg, asset, target,
                                        report.to_dict() if report else None)
    # remember last candidate so `check` can diff against the promoted file
    state = cfg.abspath(cfg.state_dir)
    state.mkdir(parents=True, exist_ok=True)
    (state / "last_promoted.json").write_text(
        '{"asset": "%s", "verdict": "%s", "backup": "%s"}\n'
        % (asset.name, verdict, backup or ""), encoding="utf-8")
    return {"asset": asset.name, "promoted": str(target), "backup": str(backup or ""),
            "verdict": verdict, **{k: v for k, v in outputs.items() if k != "manifest_data"},
            "manifest": outputs["manifest"]}


def rollback(cfg: Config, asset) -> Path:
    """Restore the most recent backup over the target."""
    bdir = cfg.abspath(cfg.state_dir) / "backups" / asset.name
    backups = sorted(bdir.glob(f"*_{Path(asset.target).name}")) if bdir.exists() else []
    if not backups:
        raise FileNotFoundError(f"no backups for {asset.name} in {bdir}")
    latest = backups[-1]
    target = cfg.abspath(asset.target)
    shutil.copy2(latest, target)
    godot.write_godot_outputs(cfg, asset, target, None)
    return latest
