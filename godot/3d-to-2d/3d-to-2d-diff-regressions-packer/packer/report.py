"""JSON + self-contained HTML reports (thumbnails inlined as base64)."""
from __future__ import annotations

import base64
import html
import io
import json
from pathlib import Path

from PIL import Image

from . import analyze, diffengine
from .config import Config


def report_json(rep, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rep.to_dict(), indent=2), encoding="utf-8")
    return path


def _b64(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _swatches(palette: list[dict]) -> str:
    if not palette:
        return '<span class="none">empty</span>'
    return "".join(
        f'<span class="sw" title="{c["hex"]} {c["share"]:.0%}" '
        f'style="background:{c["hex"]}"></span>' for c in palette)


_STATUS_COLOR = {"unchanged": "#3fb950", "minor": "#9e8a3c", "changed": "#d29922",
                 "regression": "#f85149"}
_VERDICT_COLOR = {"PASS": "#3fb950", "WARN": "#d29922", "FAIL": "#f85149"}


def report_html(rep, cfg: Config, path, title: str = "") -> Path:
    """Build the visual report. Re-loads sheets to render thumbnails."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    old = new = None
    old_frames = new_frames = []
    try:
        if Path(rep.baseline).exists():
            old = analyze.load_rgba(rep.baseline)
            old_frames = analyze.slice_frames(old, cfg.sheet)
        new = analyze.load_rgba(rep.candidate)
        new_frames = analyze.slice_frames(new, cfg.sheet)
    except Exception:
        pass

    vc = _VERDICT_COLOR.get(rep.verdict, "#888")
    rows = []
    for fd in rep.frames:
        i = fd.index
        thumbs = ["<td class='ph'>—</td>"] * 3
        if i < len(new_frames):
            nf = new_frames[i]
            of = old_frames[i] if i < len(old_frames) else nf
            thumbs = [
                f'<td><img src="{_b64(diffengine.framed_thumbnail(of, fd.bbox_old))}"></td>',
                f'<td><img src="{_b64(diffengine.framed_thumbnail(nf, fd.bbox_new))}"></td>',
                f'<td><img src="{_b64(diffengine.diff_visual(of, nf, cfg.thresholds.pixel_tolerance).resize((96, 96), Image.NEAREST))}"></td>',
            ]
        color = _STATUS_COLOR.get(fd.status, "#888")
        reasons = "<br>".join(html.escape(r) for r in fd.reasons) or "—"
        rows.append(f"""
        <tr>
          <td class="num">{i}<br><small>{html.escape(fd.animation or '')}</small></td>
          {''.join(thumbs)}
          <td><span class="badge" style="background:{color}">{fd.status.upper()}</span>
              <div class="reasons">{reasons}</div></td>
          <td class="num">{fd.changed_ratio:.2%}<br><small>RMSE {fd.rmse}</small></td>
          <td class="num">{fd.bbox_shift:.1f}px<br><small>{fd.bbox_size_delta[0]:+d}×{fd.bbox_size_delta[1]:+d}px size</small></td>
          <td class="num">{fd.palette.get('weighted_drift', 0):.1f}<br>{_swatches(fd.palette_old)} → {_swatches(fd.palette_new)}</td>
          <td class="num">{fd.alpha_old:.0%} → {fd.alpha_new:.0%}</td>
        </tr>""")

    s = rep.summary
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(title or rep.asset)} — sprite regression report</title>
<style>
 body{{font-family:system-ui,Segoe UI,Roboto,sans-serif;background:#0d1117;color:#e6edf3;margin:24px}}
 h1{{font-size:20px}} small{{color:#8b949e}} table{{border-collapse:collapse;width:100%}}
 th,td{{border:1px solid #30363d;padding:6px 8px;vertical-align:top;font-size:13px}}
 th{{background:#161b22;text-align:left}} img{{width:96px;height:96px;image-rendering:pixelated}}
 .num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
 .badge{{color:#0d1117;font-weight:700;padding:2px 8px;border-radius:10px;font-size:11px}}
 .verdict{{font-size:15px;padding:4px 14px}} .reasons{{margin-top:6px;color:#c9d1d9}}
 .sw{{display:inline-block;width:14px;height:14px;border:1px solid #555;border-radius:3px;margin-right:2px}}
 .none{{color:#8b949e}} .ph{{color:#555;text-align:center}} .cards{{display:flex;gap:12px;flex-wrap:wrap;margin:14px 0}}
 .card{{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:10px 14px}}
 .card b{{font-size:20px}}
</style></head><body>
<h1>{html.escape(title or rep.asset)} <span class="badge verdict" style="background:{vc}">{rep.verdict}</span></h1>
<small>baseline: {html.escape(rep.baseline)}<br>candidate: {html.escape(rep.candidate)}<br>
sheet {rep.size_old} → {rep.size_new} · {rep.frame_count} frames ·
sha {rep.sha_old[:10]}… → {rep.sha_new[:10]}…{ ' · identical file' if rep.identical_file else ''}</small>
<div class="cards">
 <div class="card">Regressions<br><b style="color:#f85149">{s.get('regressions', 0)}</b></div>
 <div class="card">Changed<br><b style="color:#d29922">{s.get('changed', 0)}</b></div>
 <div class="card">Minor<br><b>{s.get('minor', 0)}</b></div>
 <div class="card">Unchanged<br><b style="color:#3fb950">{s.get('unchanged', 0)}</b></div>
 <div class="card">Max bbox shift<br><b>{s.get('max_bbox_shift', 0):.1f}px</b></div>
 <div class="card">Max palette drift<br><b>{s.get('max_palette_drift', 0):.1f}</b></div>
</div>
<table><tr><th>#</th><th>Previous</th><th>Candidate</th><th>Diff heat</th><th>Status</th>
<th>Pixels changed</th><th>Crop / bbox shift</th><th>Palette drift</th><th>Alpha cover</th></tr>
{''.join(rows)}
</table>
<p><small>Diff heat: black = identical, red = changed beyond tolerance. Yellow box = content
bounding box. A frame is a regression when its bbox jumps/resizes, content newly touches the
frame edge, it empties/fills, coverage swings, or palette drift crosses the fail threshold —
see packer.toml [thresholds].</small></p>
</body></html>"""
    path.write_text(doc, encoding="utf-8")
    return path
