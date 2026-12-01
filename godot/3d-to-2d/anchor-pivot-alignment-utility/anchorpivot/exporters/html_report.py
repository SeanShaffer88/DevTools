"""Self-contained HTML inspector: before/after, overlays, onion-skin, tables."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from ..diagnostics import Issue
from ..layout import Layout
from ..solver import Solution
from ..sources import ImageCache, Project
from ..version import __version__

DEFAULT_MAX_EMBED_MB = 24.0


def build_report_data(
    project: Project,
    solution: Solution,
    layout: Layout,
    issues: Sequence[Issue],
    *,
    cache: Optional[ImageCache] = None,
    max_embed_mb: float = DEFAULT_MAX_EMBED_MB,
    report_dir: Optional[Path] = None,
) -> Dict[str, object]:
    cache = cache or ImageCache()
    images: Dict[str, str] = {}
    budget = int(max_embed_mb * 1024 * 1024)
    used = 0
    embedded = True

    def image_key(path: Path) -> str:
        nonlocal used, embedded
        key = str(path)
        if key in images:
            return key
        try:
            blob = path.read_bytes()
        except OSError:
            images[key] = ""
            return key
        if embedded and used + len(blob) <= budget and path.suffix.lower() == ".png":
            images[key] = "data:image/png;base64," + base64.b64encode(blob).decode("ascii")
            used += len(blob)
        else:
            embedded = False
            rel = path
            if report_dir is not None:
                try:
                    rel = Path(path).resolve().relative_to(Path(report_dir).resolve())
                except ValueError:
                    rel = Path(path).resolve()
            images[key] = str(rel).replace("\\", "/")
        return key

    anims: List[Dict[str, object]] = []
    for anim in solution.animations:
        source = project.animation(anim.name)
        frames: List[Dict[str, object]] = []
        for frame in anim.frames:
            ref = next((r for r in (source.frames if source else []) if r.index == frame.index), None)
            if ref is None:
                continue
            rect = ref.source_rect(cache)
            placement = layout.placement(anim.name, frame.index)
            metrics = frame.metrics
            frames.append(
                {
                    "index": frame.index,
                    "label": frame.label,
                    "img": image_key(ref.path),
                    "rect": [rect.x0, rect.y0, rect.width, rect.height],
                    "size": [metrics.width, metrics.height],
                    "anchor": [round(v, 3) for v in frame.anchor],
                    "anchorRel": [round(v, 3) for v in frame.anchor_rel],
                    "offset": [round(v, 3) for v in frame.offset],
                    "spriteOffset": [round(v, 3) for v in frame.sprite_offset],
                    "place": [placement.dx, placement.dy],
                    "sub": [round(v, 3) for v in placement.residual],
                    "content": metrics.content.to_dict(),
                    "body": metrics.body.to_dict(),
                    "ground": round(metrics.ground, 3),
                    "footX": round(metrics.foot_x, 3),
                    "centroid": [round(v, 3) for v in metrics.centroid],
                    "contact": frame.contact,
                    "flags": list(frame.flags),
                    "empty": metrics.empty,
                }
            )
        anims.append(
            {
                "name": anim.name,
                "fps": anim.fps,
                "loop": anim.loop,
                "policy": {"x": anim.policy[0], "y": anim.policy[1]},
                "anchorRel": [round(v, 3) for v in anim.anchor_rel],
                "groundRel": round(anim.ground_rel, 3),
                "offset": [round(v, 3) for v in anim.offset],
                "before": {k: round(v, 3) for k, v in anim.before.items()},
                "after": {k: round(v, 3) for k, v in anim.after.items()},
                "rootMotion": {k: round(v, 3) for k, v in anim.root_motion.items()},
                "contactFrames": anim.contact_frames,
                "canvas": list(layout.canvas_for(anim.name)),
                "pivot": [round(v, 3) for v in layout.pivot_for(anim.name)],
                "frames": frames,
            }
        )

    return {
        "project": solution.project,
        "generator": f"anchor-pivot {__version__}",
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "canonical": [round(v, 3) for v in solution.canonical],
        "reference": solution.reference,
        "options": solution.options.to_dict(),
        "layout": layout.to_dict(),
        "cross": {k: round(v, 3) for k, v in (solution.cross or {}).items()},
        "animations": anims,
        "issues": [i.to_dict() for i in issues],
        "images": images,
        "embedded": embedded,
    }


def write_html_report(
    path: Path,
    project: Project,
    solution: Solution,
    layout: Layout,
    issues: Sequence[Issue],
    *,
    cache: Optional[ImageCache] = None,
    max_embed_mb: float = DEFAULT_MAX_EMBED_MB,
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = build_report_data(
        project,
        solution,
        layout,
        issues,
        cache=cache,
        max_embed_mb=max_embed_mb,
        report_dir=path.parent,
    )
    html = _TEMPLATE.replace("/*__DATA__*/", json.dumps(data))
    path.write_text(html, encoding="utf-8")
    return path


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anchor &amp; Pivot report</title>
<style>
:root{
  --bg:#0e1116; --panel:#161b23; --panel2:#1d2430; --line:#2a3340; --ink:#e6edf3;
  --muted:#8b99ab; --accent:#63d2ff; --good:#54d98c; --warn:#ffcb6b; --bad:#ff7b72; --pivot:#ff4d8d;
  --mono:"SFMono-Regular",Consolas,"Liberation Mono",Menlo,monospace;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{padding:18px 22px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#131922,#0e1116)}
h1{margin:0 0 4px;font-size:18px;letter-spacing:.2px}
h1 span{color:var(--accent)}
.sub{color:var(--muted);font-size:12.5px}
.wrap{padding:18px 22px;max-width:1500px;margin:0 auto}
.cards{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 4px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px;min-width:150px}
.card .k{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.6px}
.card .v{font-size:19px;font-family:var(--mono)}
.v.good{color:var(--good)} .v.warn{color:var(--warn)} .v.bad{color:var(--bad)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px;margin:16px 0}
.panel h2{margin:0 0 10px;font-size:14px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted)}
.controls{display:flex;flex-wrap:wrap;gap:14px;align-items:center}
.controls label{display:flex;gap:6px;align-items:center;font-size:12.5px;color:var(--muted)}
button{background:var(--panel2);border:1px solid var(--line);color:var(--ink);border-radius:7px;padding:6px 12px;cursor:pointer;font-size:13px}
button:hover{border-color:var(--accent)}
button.on{background:#17364a;border-color:var(--accent);color:var(--accent)}
input[type=range]{width:160px;accent-color:var(--accent)}
select{background:var(--panel2);border:1px solid var(--line);color:var(--ink);border-radius:7px;padding:5px 8px}
.stage{display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start}
.slot{background:
    linear-gradient(45deg,#1a1f27 25%,transparent 25%,transparent 75%,#1a1f27 75%),
    linear-gradient(45deg,#1a1f27 25%,#141821 25%,#141821 75%,#1a1f27 75%);
  background-size:16px 16px;background-position:0 0,8px 8px;
  border:1px solid var(--line);border-radius:8px;padding:0;overflow:hidden}
.slotwrap{display:flex;flex-direction:column;gap:6px;align-items:center}
.slotwrap .name{font-size:12px;color:var(--muted);font-family:var(--mono)}
.badge{display:inline-block;padding:1px 7px;border-radius:99px;font-size:11px;border:1px solid var(--line);color:var(--muted)}
.badge.good{color:var(--good);border-color:#24583c} .badge.warn{color:var(--warn);border-color:#5c4a22} .badge.bad{color:var(--bad);border-color:#5e2a2a}
table{width:100%;border-collapse:collapse;font-size:12.5px;font-family:var(--mono)}
th,td{text-align:right;padding:5px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:500;text-transform:uppercase;font-size:10.5px;letter-spacing:.6px}
tbody tr:hover{background:#1a212c;cursor:pointer}
tr.sel{background:#17364a}
.issues{display:flex;flex-direction:column;gap:7px;max-height:340px;overflow:auto}
.issue{display:flex;gap:10px;align-items:flex-start;padding:8px 10px;border-radius:8px;background:var(--panel2);border-left:3px solid var(--line)}
.issue.error{border-left-color:var(--bad)} .issue.warn{border-left-color:var(--warn)} .issue.info{border-left-color:var(--accent)}
.issue .scope{color:var(--muted);font-family:var(--mono);font-size:11px;min-width:150px}
.issue .hint{color:var(--muted);font-size:12px;font-style:italic}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--muted);font-size:12px;margin-top:8px}
.legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:1100px){.grid2{grid-template-columns:1fr}}
.foot{color:var(--muted);font-size:11.5px;padding:10px 22px 28px}
code{font-family:var(--mono);background:var(--panel2);padding:1px 5px;border-radius:4px;font-size:12px}
</style>
</head>
<body>
<header>
  <h1>Anchor &amp; Pivot report — <span id="proj"></span></h1>
  <div class="sub" id="meta"></div>
</header>
<div class="wrap">
  <div class="cards" id="cards"></div>

  <div class="panel">
    <h2>Alignment stage</h2>
    <div class="controls">
      <button id="play">⏸ Pause</button>
      <label>view
        <select id="view">
          <option value="split">before + after</option>
          <option value="before">before only</option>
          <option value="after">after only</option>
        </select>
      </label>
      <label>zoom <input type="range" id="zoom" min="1" max="8" step="1" value="3"><span id="zoomv">3x</span></label>
      <label>speed <input type="range" id="speed" min="1" max="24" step="1" value="10"><span id="speedv">10 fps</span></label>
      <label>frame <input type="range" id="frame" min="0" max="0" step="1" value="0"><span id="framev">0</span></label>
      <button id="t-ground" class="on">ground line</button>
      <button id="t-pivot" class="on">pivot</button>
      <button id="t-bbox">bbox</button>
      <button id="t-onion">onion skin</button>
      <button id="t-canvas" class="on">canvas</button>
    </div>
    <div class="legend">
      <span><i style="background:#63d2ff"></i>canonical ground line</span>
      <span><i style="background:#ff4d8d"></i>pivot</span>
      <span><i style="background:#54d98c"></i>content bbox</span>
      <span><i style="background:#ffcb6b"></i>measured ground of this frame</span>
      <span>“before” = frames dropped in with a centred pivot · “after” = this tool's alignment</span>
    </div>
    <div class="stage" id="stage"></div>
  </div>

  <div class="grid2">
    <div class="panel">
      <h2>Per animation</h2>
      <table id="animtbl"><thead><tr>
        <th>animation</th><th>frames</th><th>ground Δ</th><th>x Δ</th><th>hop</th><th>drift</th><th>policy</th><th>fix</th>
      </tr></thead><tbody></tbody></table>
      <div class="legend"><span>Δ = distance from the canonical pivot before alignment · hop/drift = movement inside the animation · fix = shift applied</span></div>
    </div>
    <div class="panel">
      <h2>Findings</h2>
      <div class="issues" id="issues"></div>
    </div>
  </div>

  <div class="panel">
    <h2>Frames — <span id="curanim"></span></h2>
    <table id="frametbl"><thead><tr>
      <th>#</th><th>source</th><th>content</th><th>ground</th><th>foot x</th><th>anchor (rel)</th><th>offset</th><th>sprite offset</th><th>contact</th><th>flags</th>
    </tr></thead><tbody></tbody></table>
  </div>
</div>
<div class="foot" id="foot"></div>

<script>
const DATA = /*__DATA__*/;
const $ = (id) => document.getElementById(id);
const imgs = {};
let ready = false, playing = true, t0 = performance.now(), cur = 0, selAnim = 0;
const state = {zoom:3, speed:10, view:'split', ground:true, pivot:true, bbox:false, onion:false, canvas:true};

function loadImages(done){
  const keys = Object.keys(DATA.images);
  let left = keys.length;
  if(!left){ done(); return; }
  keys.forEach(k=>{
    const im = new Image();
    im.onload = im.onerror = ()=>{ if(--left===0) done(); };
    im.src = DATA.images[k];
    imgs[k] = im;
  });
}

function maxFrames(){ return Math.max(1, ...DATA.animations.map(a=>a.frames.length)); }
function fmt(v, d=2){ return (v>=0?'+':'') + Number(v).toFixed(d); }
function abs2(v){ return Number(Math.abs(v)).toFixed(2); }

function cls(v, warn, bad){ const a=Math.abs(v); return a>=bad?'bad':(a>=warn?'warn':'good'); }

function buildCards(){
  const c = DATA.cross||{};
  const before = c.ground_spread_before||0, after = c.ground_spread_after||0;
  const xb = c.anchor_x_spread_before||0;
  const frames = DATA.animations.reduce((n,a)=>n+a.frames.length,0);
  const errs = DATA.issues.filter(i=>i.level==='error').length;
  const warns = DATA.issues.filter(i=>i.level==='warn').length;
  const cards = [
    ['animations', DATA.animations.length, ''],
    ['frames', frames, ''],
    ['sheet ground spread', abs2(before)+' px', cls(before,0.5,1.5)],
    ['after alignment', abs2(after)+' px', cls(after,0.5,1.5)],
    ['horizontal spread', abs2(xb)+' px', cls(xb,0.5,1.5)],
    ['output canvas', DATA.layout.canvas.join('×'), ''],
    ['pivot', DATA.layout.pivot.map(v=>Number(v).toFixed(1)).join(', '), ''],
    ['findings', errs+' err / '+warns+' warn', errs?'bad':(warns?'warn':'good')],
  ];
  $('cards').innerHTML = cards.map(([k,v,c2])=>
    `<div class="card"><div class="k">${k}</div><div class="v ${c2}">${v}</div></div>`).join('');
}

function drawSlot(cv, anim, frameIdx, mode){
  const z = state.zoom, ctx = cv.getContext('2d');
  const canvas = anim.canvas, pivot = anim.pivot;
  const frames = anim.frames; if(!frames.length) return;
  const f = frames[Math.min(frameIdx, frames.length-1)];
  const W = mode==='after' ? canvas[0] : f.size[0];
  const H = mode==='after' ? canvas[1] : f.size[1];
  const px = mode==='after' ? pivot[0] : f.size[0]/2;
  const py = mode==='after' ? pivot[1] : f.size[1]/2;
  cv.width = W*z; cv.height = H*z;
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0,0,cv.width,cv.height);

  const img = imgs[f.img];
  const drawFrame = (fr, alpha) => {
    const dx = mode==='after' ? fr.place[0] : 0;
    const dy = mode==='after' ? fr.place[1] : 0;
    ctx.globalAlpha = alpha;
    if(img && img.width) ctx.drawImage(img, fr.rect[0], fr.rect[1], fr.rect[2], fr.rect[3], dx*z, dy*z, fr.rect[2]*z, fr.rect[3]*z);
    ctx.globalAlpha = 1;
  };
  if(state.onion){
    frames.forEach((fr,i)=>{ if(i!==frameIdx && fr.size[0]===f.size[0]) drawFrame(fr, 0.14); });
  }
  drawFrame(f, 1);

  const line = (x0,y0,x1,y1,color,dash)=>{
    ctx.save(); ctx.strokeStyle=color; ctx.lineWidth=1; if(dash) ctx.setLineDash(dash);
    ctx.beginPath(); ctx.moveTo(x0+0.5,y0+0.5); ctx.lineTo(x1+0.5,y1+0.5); ctx.stroke(); ctx.restore();
  };
  if(state.canvas){ ctx.save(); ctx.strokeStyle='#2a3340'; ctx.strokeRect(0.5,0.5,cv.width-1,cv.height-1); ctx.restore(); }
  if(state.bbox && !f.empty){
    const c = f.content, dx = (mode==='after'?f.place[0]:0), dy = (mode==='after'?f.place[1]:0);
    ctx.save(); ctx.strokeStyle='#54d98c'; ctx.setLineDash([3,3]);
    ctx.strokeRect((c.x+dx)*z+0.5,(c.y+dy)*z+0.5,c.w*z-1,c.h*z-1); ctx.restore();
  }
  if(state.ground){
    // canonical ground: the pivot row (y of the pivot) drawn across the slot
    const gy = py*z;
    line(0, gy, cv.width, gy, '#63d2ff');
    if(!f.empty){
      const my = (f.ground + (mode==='after'?f.place[1]:0))*z;
      if(Math.abs(my-gy) > 0.6) line(0, my, cv.width, my, '#ffcb6b', [4,3]);
    }
  }
  if(state.pivot){
    const x = px*z, y = py*z;
    ctx.save(); ctx.strokeStyle='#ff4d8d'; ctx.lineWidth=1;
    ctx.beginPath(); ctx.moveTo(x-6,y); ctx.lineTo(x+6,y); ctx.moveTo(x,y-6); ctx.lineTo(x,y+6); ctx.stroke();
    ctx.globalAlpha=.7; ctx.beginPath(); ctx.arc(x,y,3,0,6.283); ctx.stroke(); ctx.restore();
  }
}

function buildStage(){
  const stage = $('stage'); stage.innerHTML='';
  DATA.animations.forEach((anim,ai)=>{
    const modes = state.view==='split' ? ['before','after'] : [state.view];
    modes.forEach(mode=>{
      const wrap = document.createElement('div'); wrap.className='slotwrap';
      const holder = document.createElement('div'); holder.className='slot';
      const cv = document.createElement('canvas'); cv.dataset.anim=ai; cv.dataset.mode=mode;
      holder.appendChild(cv);
      const name = document.createElement('div'); name.className='name';
      const d = (anim.before.ground_rel||0) - DATA.canonical[1];
      const tag = mode==='before'
        ? `<span class="badge ${Math.abs(d)>0.5?'warn':'good'}">${fmt(d)} px</span>`
        : `<span class="badge good">aligned</span>`;
      name.innerHTML = `${anim.name} · ${mode} ${tag}`;
      wrap.appendChild(holder); wrap.appendChild(name);
      wrap.onclick = ()=>{ selAnim=ai; buildFrameTable(); };
      stage.appendChild(wrap);
    });
  });
  render();
}

function render(){
  document.querySelectorAll('#stage canvas').forEach(cv=>{
    const anim = DATA.animations[+cv.dataset.anim];
    drawSlot(cv, anim, cur % Math.max(1,anim.frames.length), cv.dataset.mode);
  });
  $('framev').textContent = cur;
}

function buildAnimTable(){
  const tb = $('animtbl').querySelector('tbody');
  tb.innerHTML = DATA.animations.map((a,i)=>{
    const dy = (a.before.ground_rel||0) - DATA.canonical[1];
    const dx = (a.before.anchor_x||0) - DATA.canonical[0];
    const hop = a.before.hop_inlier||0, drift = a.before.drift_inlier||0;
    return `<tr data-i="${i}" class="${i===selAnim?'sel':''}">
      <td>${a.name}</td><td>${a.frames.length}</td>
      <td class="v ${cls(dy,0.5,1.5)}">${fmt(dy)}</td>
      <td class="v ${cls(dx,0.5,1.5)}">${fmt(dx)}</td>
      <td>${abs2(hop)}</td><td>${abs2(drift)}</td>
      <td>${a.policy.x}/${a.policy.y}</td>
      <td>${fmt(a.offset[0])}, ${fmt(a.offset[1])}</td></tr>`;
  }).join('');
  tb.querySelectorAll('tr').forEach(tr=>tr.onclick=()=>{ selAnim=+tr.dataset.i; buildAnimTable(); buildFrameTable(); });
}

function buildFrameTable(){
  const a = DATA.animations[selAnim]; if(!a) return;
  $('curanim').textContent = a.name;
  const tb = $('frametbl').querySelector('tbody');
  tb.innerHTML = a.frames.map(f=>`<tr data-i="${f.index}" class="${f.index===cur%a.frames.length?'sel':''}">
    <td>${f.index}</td><td>${f.label}</td>
    <td>${f.content.w}×${f.content.h} @ ${f.content.x},${f.content.y}</td>
    <td>${Number(f.ground).toFixed(2)}</td><td>${Number(f.footX).toFixed(2)}</td>
    <td>${f.anchorRel.map(v=>Number(v).toFixed(2)).join(', ')}</td>
    <td>${f.offset.map(v=>fmt(v)).join(', ')}</td>
    <td>${f.spriteOffset.map(v=>fmt(v)).join(', ')}</td>
    <td>${f.contact?'yes':'—'}</td><td>${f.flags.join(' ')||'—'}</td></tr>`).join('');
  tb.querySelectorAll('tr').forEach(tr=>tr.onclick=()=>{ cur=+tr.dataset.i; playing=false; $('play').textContent='▶ Play'; $('frame').value=cur; render(); buildFrameTable(); });
  buildAnimTable();
}

function buildIssues(){
  const box = $('issues');
  if(!DATA.issues.length){ box.innerHTML='<div class="issue info"><div>Nothing to report — every sheet agrees on the pivot.</div></div>'; return; }
  box.innerHTML = DATA.issues.map(i=>`<div class="issue ${i.level}">
      <div class="scope">${i.scope}</div>
      <div><div>${i.message}</div>${i.hint?`<div class="hint">${i.hint}</div>`:''}</div>
    </div>`).join('');
}

function tick(now){
  if(playing){
    const step = 1000/Math.max(1,state.speed);
    if(now - t0 >= step){ t0 = now; cur = (cur+1) % maxFrames(); $('frame').value = cur; render(); }
  }
  requestAnimationFrame(tick);
}

function bind(){
  $('play').onclick = ()=>{ playing=!playing; $('play').textContent = playing?'⏸ Pause':'▶ Play'; };
  $('view').onchange = e=>{ state.view=e.target.value; buildStage(); };
  $('zoom').oninput = e=>{ state.zoom=+e.target.value; $('zoomv').textContent=state.zoom+'x'; render(); };
  $('speed').oninput = e=>{ state.speed=+e.target.value; $('speedv').textContent=state.speed+' fps'; };
  const fr = $('frame'); fr.max = maxFrames()-1;
  fr.oninput = e=>{ cur=+e.target.value; playing=false; $('play').textContent='▶ Play'; render(); buildFrameTable(); };
  [['t-ground','ground'],['t-pivot','pivot'],['t-bbox','bbox'],['t-onion','onion'],['t-canvas','canvas']].forEach(([id,key])=>{
    $(id).onclick = ()=>{ state[key]=!state[key]; $(id).classList.toggle('on', state[key]); render(); };
  });
  document.addEventListener('keydown', e=>{
    if(e.key===' '){ e.preventDefault(); $('play').click(); }
    if(e.key==='ArrowRight'){ cur=(cur+1)%maxFrames(); playing=false; $('play').textContent='▶ Play'; $('frame').value=cur; render(); buildFrameTable(); }
    if(e.key==='ArrowLeft'){ cur=(cur-1+maxFrames())%maxFrames(); playing=false; $('play').textContent='▶ Play'; $('frame').value=cur; render(); buildFrameTable(); }
  });
}

$('proj').textContent = DATA.project;
$('meta').innerHTML = `${DATA.generated} · ${DATA.generator} · anchor <code>${DATA.options.anchor}</code> · mode <code>${DATA.options.mode}</code>`
  + (DATA.reference?` · reference <code>${DATA.reference}</code>`:'')
  + (DATA.embedded?'':' · <b>images linked, not embedded</b> (keep this file next to the art)');
$('foot').textContent = 'Canonical anchor (relative to frame centre): '
  + DATA.canonical.map(v=>Number(v).toFixed(3)).join(', ')
  + ' · space = play/pause, ←/→ = step frame.';
buildCards(); buildIssues(); bind(); buildStage(); buildFrameTable();
loadImages(()=>{ ready=true; render(); });
requestAnimationFrame(tick);
</script>
</body>
</html>
"""
