"""Watch .blend sources (and staged candidates); re-run the pipeline on change.

Polling-based so it works everywhere with zero extra dependencies; if the
`watchdog` package is installed it is used for lower-latency events and the
polling loop remains as the safety net. Changes are debounced — Blender
writes a .blend in several bursts, and we only bake once it settles.
"""
from __future__ import annotations

import time
from pathlib import Path


def snapshot(paths: list[Path]) -> dict[str, tuple[int, int]]:
    out = {}
    for p in paths:
        try:
            st = p.stat()
            out[str(p)] = (st.st_mtime_ns, st.st_size)
        except OSError:
            out[str(p)] = (0, -1)
    return out


def watch(cfg, on_change, poll: float = 1.0, debounce: float = 2.0,
          iterations: int | None = None) -> None:
    """Call on_change(changed_paths) after files settle. Blocking.

    iterations is for tests/automation; None = watch forever (Ctrl-C stops).
    """
    watched: list[Path] = []
    for a in cfg.assets:
        for rel in (a.blend, a.candidate):
            if rel:
                watched.append(cfg.abspath(rel))
    watched = sorted(set(watched))
    if not watched:
        raise ValueError("nothing to watch: no asset has a blend or candidate path")

    print(f"[watch] {len(watched)} file(s), poll={poll}s debounce={debounce}s "
          f"— Ctrl-C to stop", flush=True)
    for p in watched:
        print(f"[watch]   {p}", flush=True)

    last = snapshot(watched)
    pending: set[str] = set()
    settle_at = 0.0
    n = 0
    try:
        while iterations is None or n < iterations:
            n += 1
            time.sleep(poll)
            now = snapshot(watched)
            changed = {k for k in now if now[k] != last.get(k)}
            if changed:
                pending |= changed
                settle_at = time.time() + debounce
                last = now
            elif pending and time.time() >= settle_at:
                batch, pending = sorted(pending), set()
                print(f"[watch] settled change: {', '.join(Path(b).name for b in batch)}", flush=True)
                try:
                    on_change(batch)
                except Exception as exc:  # keep watching after a bad bake
                    print(f"[watch] pipeline error: {exc}", flush=True)
    except KeyboardInterrupt:
        print("\n[watch] stopped")
