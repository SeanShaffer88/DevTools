"""Input discovery: folders of frames, sprite sheets and project config files."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .image import RGBAImage, frame_grid
from .mask import Rect
from .pngio import load_image, supported_suffixes

try:  # Python 3.11+
    import tomllib  # type: ignore

    HAVE_TOML = True
except ImportError:  # pragma: no cover - older Python: use the backport if present
    try:
        import tomli as tomllib  # type: ignore

        HAVE_TOML = True
    except ImportError:
        tomllib = None  # type: ignore
        HAVE_TOML = False


DEFAULT_PATTERN = r"^(?P<anim>.*?)[ _\-\.]*(?P<index>\d+)$"
_NATURAL = re.compile(r"(\d+)")

# Hidden index written next to baked sheets (see bake._write_sheet_sidecar).
SHEET_SIDECAR_NAME = ".anchorpivot.json"
SHEET_SIDECAR_FORMAT = "anchor-pivot/sheets/1"


class SourceError(ValueError):
    """Raised when inputs cannot be interpreted as animation frames."""


def natural_key(text: str):
    return [int(part) if part.isdigit() else part.lower() for part in _NATURAL.split(text)]


class ImageCache:
    """Loads each file once; sheets are sliced out of the cached raster."""

    def __init__(self) -> None:
        self._images: Dict[Path, RGBAImage] = {}

    def get(self, path: Path) -> RGBAImage:
        key = Path(path)
        img = self._images.get(key)
        if img is None:
            img = load_image(key)
            self._images[key] = img
        return img

    def clear(self) -> None:
        self._images.clear()


@dataclass
class FrameRef:
    """A frame: either a whole file or a cell inside a sprite sheet."""

    anim: str
    index: int
    path: Path
    rect: Optional[Rect] = None
    label: str = ""

    def __post_init__(self) -> None:
        if not self.label:
            if self.rect is None:
                self.label = self.path.name
            else:
                self.label = f"{self.path.name}#{self.index}"

    def load(self, cache: ImageCache) -> RGBAImage:
        image = cache.get(self.path)
        if self.rect is None:
            return image
        return image.crop(self.rect.x0, self.rect.y0, self.rect.width, self.rect.height)

    def source_rect(self, cache: ImageCache) -> Rect:
        """Rect of this frame inside its source file (whole file when loose)."""
        if self.rect is not None:
            return self.rect
        image = cache.get(self.path)
        return Rect(0, 0, image.width, image.height)

    def to_dict(self, root: Optional[Path] = None) -> Dict[str, object]:
        path = str(self.path if root is None else _relative(self.path, root))
        data: Dict[str, object] = {"path": path, "label": self.label}
        if self.rect is not None:
            data["rect"] = self.rect.to_dict()
        return data


@dataclass
class AnimationInput:
    """One animation (an "idle sheet", a "walk folder", ...)."""

    name: str
    frames: List[FrameRef] = field(default_factory=list)
    fps: float = 10.0
    loop: bool = True
    kind: str = "folder"  # folder | sheet
    sheet_path: Optional[Path] = None
    frame_size: Optional[Tuple[int, int]] = None
    #: True when the pixels were already normalised by ``anchor-pivot bake``:
    #: the cells are trimmed on purpose, so art touching a cell edge is not
    #: a sign of a cropped render.
    trimmed: bool = False
    #: Per-animation overrides, e.g. ``{"motion_y": "preserve"}``.
    overrides: Dict[str, object] = field(default_factory=dict)

    @property
    def frame_count(self) -> int:
        return len(self.frames)


@dataclass
class Project:
    """A character / rig: all the sheets that must agree on one pivot."""

    name: str
    animations: List[AnimationInput] = field(default_factory=list)
    root: Path = field(default_factory=Path)
    defaults: Dict[str, object] = field(default_factory=dict)

    def animation(self, name: str) -> Optional[AnimationInput]:
        for anim in self.animations:
            if anim.name == name:
                return anim
        return None

    @property
    def frame_count(self) -> int:
        return sum(a.frame_count for a in self.animations)


def _relative(path: Path, root: Path) -> Path:
    try:
        return path.resolve().relative_to(Path(root).resolve())
    except Exception:
        return path


def is_image(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in supported_suffixes()


def list_images(folder: Path) -> List[Path]:
    return sorted((p for p in folder.iterdir() if is_image(p)), key=lambda p: natural_key(p.name))


# --------------------------------------------------------------- grid logic
def detect_grid(image: RGBAImage, hint_frames: Optional[int] = None) -> Optional[Tuple[int, int]]:
    """Guess the cell size of a sprite sheet.  Returns ``(w, h)`` or ``None``.

    Order of evidence: an explicit frame count, a square canvas (one frame),
    the classic "strip of square cells" when the pixels back it up, then a
    structural scan of both axes.  When nothing is conclusive the caller is
    told to pass ``--frame-size`` instead of being handed a wrong guess.
    """
    w, h = image.width, image.height
    if hint_frames and hint_frames > 0:
        if w % hint_frames == 0 and (w // hint_frames) > 0:
            return (w // hint_frames, h)
        if h % hint_frames == 0 and (h // hint_frames) > 0:
            return (w, h // hint_frames)
    if w == h:
        return (w, h)  # single frame (or an unguessable NxN grid)

    xs, ys = _axis_profiles(image)
    # Square cells are the overwhelming convention, so try them first - but
    # only accept them when the art really does sit one blob per cell.
    if w > h and w % h == 0 and _split_valid(xs, w // h):
        return (h, h)
    if h > w and h % w == 0 and _split_valid(ys, h // w):
        return (w, w)

    cols, rows = _finest_split(xs), _finest_split(ys)
    if cols > 1 or rows > 1:
        return (w // cols, h // rows)

    # Nothing structural to go on (solid art, say): fall back to square cells.
    if w > h and w % h == 0:
        return (h, h)
    if h > w and h % w == 0:
        return (w, w)
    return None


def _axis_profiles(image: RGBAImage) -> Tuple[List[int], List[int]]:
    """``(columns, rows)`` occupancy of the image as 0/1 lists."""
    from .mask import Mask

    mask = Mask.from_alpha(image.width, image.height, image.alpha_bytes(), 8)
    if mask.empty:
        return ([], [])
    return ([1 if c else 0 for c in mask.col_counts], [1 if c else 0 for c in mask.row_counts])


def _split_valid(profile: Sequence[int], cells: int, min_cell: int = 4) -> bool:
    """True when splitting ``profile`` into ``cells`` looks like frame cells.

    The art must never cross a cell boundary and every cell must hold exactly
    one island of content - an empty or fragmented cell means the split is
    cutting through the artwork rather than between frames.
    """
    length = len(profile)
    if cells < 2 or not length or length % cells:
        return False
    step = length // cells
    if step < min_cell:
        return False
    for i in range(cells):
        lo, hi = i * step, (i + 1) * step
        if i and profile[lo] and profile[lo - 1]:
            return False  # content runs across the boundary
        islands = 0
        prev = 0
        for value in profile[lo:hi]:
            if value and not prev:
                islands += 1
            prev = value
        if islands != 1:  # empty or fragmented: not a clean cell
            return False
    return True


def _finest_split(profile: Sequence[int], max_cells: int = 256) -> int:
    """The largest number of cells this axis splits into cleanly (1 = none)."""
    length = len(profile)
    best = 1
    for cells in range(2, min(max_cells, length) + 1):
        if length % cells == 0 and _split_valid(profile, cells):
            best = cells
    return best


def slice_sheet(
    path: Path,
    image: RGBAImage,
    *,
    name: str,
    frame_size: Optional[Tuple[int, int]] = None,
    grid: Optional[Tuple[int, int]] = None,
    count: Optional[int] = None,
    margin: int = 0,
    spacing: int = 0,
    drop_empty_tail: bool = True,
    fps: float = 10.0,
    loop: bool = True,
    trimmed: bool = False,
) -> AnimationInput:
    if grid and not frame_size:
        cols, rows = grid
        if cols <= 0 or rows <= 0:
            raise SourceError(f"{path.name}: --grid must be positive, got {cols}x{rows}")
        usable_w = image.width - 2 * margin - spacing * (cols - 1)
        usable_h = image.height - 2 * margin - spacing * (rows - 1)
        if usable_w % cols or usable_h % rows:
            raise SourceError(
                f"{path.name}: a {cols}x{rows} grid does not divide the {image.width}x{image.height} sheet evenly"
            )
        frame_size = (usable_w // cols, usable_h // rows)
    if not frame_size:
        guess = detect_grid(image, count)
        if guess is None:
            raise SourceError(
                f"{path.name}: cannot work out the frame size of this {image.width}x{image.height} sheet. "
                "Pass --frame-size WxH, --grid COLSxROWS or --frames N."
            )
        frame_size = guess
    fw, fh = frame_size
    if fw <= 0 or fh <= 0:
        raise SourceError(f"{path.name}: frame size must be positive, got {fw}x{fh}")
    rects = frame_grid(image, fw, fh, count=count, margin=margin, spacing=spacing)
    if not rects:
        raise SourceError(f"{path.name}: frame size {fw}x{fh} does not fit in a {image.width}x{image.height} sheet")
    if drop_empty_tail and count is None:
        while len(rects) > 1:
            x, y, w, h = rects[-1]
            if any(image.crop(x, y, w, h).alpha_bytes()):
                break
            rects.pop()
    frames = [
        FrameRef(anim=name, index=i, path=path, rect=Rect(x, y, x + w, y + h), label=f"{name}#{i}")
        for i, (x, y, w, h) in enumerate(rects)
    ]
    return AnimationInput(
        name=name,
        frames=frames,
        fps=fps,
        loop=loop,
        kind="sheet",
        sheet_path=path,
        frame_size=(fw, fh),
        trimmed=trimmed,
    )


def read_sheet_sidecar(folder: Path) -> Dict[str, Dict[str, object]]:
    """Read ``.anchorpivot.json`` from a baked sheets folder (empty when absent)."""
    path = Path(folder) / SHEET_SIDECAR_NAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or str(data.get("format", "")).split("/")[0] != "anchor-pivot":
        return {}
    sheets = data.get("sheets")
    if not isinstance(sheets, dict):
        return {}
    return {str(k): v for k, v in sheets.items() if isinstance(v, dict)}


def sibling_cell_hint(image: RGBAImage, siblings: Sequence[RGBAImage]) -> Optional[Tuple[int, int]]:
    """Borrow a cell size from sheets that *could* be read on their own.

    A folder of baked strips often packs the art right up to the cell edge,
    which makes a single sheet unreadable.  When a neighbour of the same
    height resolves cleanly and its cell width divides this sheet, reuse it.
    """
    if detect_grid(image) is not None:
        return None  # it reads fine on its own; never second-guess that
    sizes = set()
    for other in siblings:
        if other is image or other.height != image.height:
            continue
        guess = detect_grid(other)
        if guess and guess[1] == other.height and other.width // guess[0] >= 2:
            sizes.add(guess[0])
    if len(sizes) != 1:
        return None
    cell_w = sizes.pop()
    w, h = image.width, image.height
    if cell_w <= 0 or w % cell_w or w // cell_w < 2:
        return None
    alpha = image.alpha_bytes()
    for i in range(w // cell_w):  # every cell must actually hold art
        lo, hi = i * cell_w, (i + 1) * cell_w
        if not any(alpha[row * w + x] for row in range(h) for x in range(lo, hi)):
            return None
    return (cell_w, h)


def looks_like_sheet(image: RGBAImage) -> bool:
    """True when the file is clearly a multi-cell sprite sheet."""
    guess = detect_grid(image)
    if not guess:
        return False
    return (image.width // guess[0]) * (image.height // guess[1]) >= 2


def animation_from_folder(
    folder: Path,
    *,
    name: Optional[str] = None,
    pattern: str = DEFAULT_PATTERN,
    fps: float = 10.0,
    loop: bool = True,
    cache: Optional[ImageCache] = None,
    sheet_options: Optional[Dict[str, object]] = None,
    auto_sheets: bool = True,
) -> List[AnimationInput]:
    """Build animations from the image files directly inside ``folder``.

    Files that match the index pattern (``walk_0003.png``) are collected as
    frames.  Files that do not (``idle.png``) are sliced as sprite sheets when
    they look like one - that is how a folder of exported strips works.
    """
    images = list_images(folder)
    if not images:
        return []
    cache = cache or ImageCache()
    sheet_options = dict(sheet_options or {})
    forced_size = sheet_options.get("frame_size")
    forced_sheets = bool(forced_size or sheet_options.get("grid") or sheet_options.get("count"))
    sidecar = {} if forced_sheets else read_sheet_sidecar(folder)

    def sidecar_entry(path: Path) -> Optional[Dict[str, object]]:
        entry = sidecar.get(path.name)
        if not entry:
            return None
        size = entry.get("frame_size")
        if isinstance(size, (list, tuple)) and len(size) == 2 and int(size[0]) > 0 and int(size[1]) > 0:
            return entry
        return None

    def is_sheet(path: Path) -> bool:
        """A file only counts as a sheet when it really holds several cells."""
        image = cache.get(path)
        entry = sidecar_entry(path)
        if entry is not None:
            size = entry["frame_size"]  # type: ignore[index]
            return (image.width, image.height) != (int(size[0]), int(size[1]))  # type: ignore[index]
        if forced_size:
            fw, fh = int(forced_size[0]), int(forced_size[1])  # type: ignore[index]
            return (image.width, image.height) != (fw, fh) and image.width >= fw and image.height >= fh
        if forced_sheets:
            return True
        return auto_sheets and (looks_like_sheet(image) or sibling_hint(path) is not None)

    hints: Dict[Path, Optional[Tuple[int, int]]] = {}

    def sibling_hint(path: Path) -> Optional[Tuple[int, int]]:
        if path not in hints:
            hints[path] = sibling_cell_hint(cache.get(path), [cache.get(p) for p in images])
        return hints[path]

    regex = re.compile(pattern)
    groups: Dict[str, List[Tuple[int, Path]]] = {}
    loners: List[Path] = []
    for path in images:
        match = regex.match(path.stem)
        if match and not is_sheet(path):
            anim = (match.groupdict().get("anim") or "").strip(" _-.") or (name or folder.name)
            idx_text = match.groupdict().get("index") or "0"
            groups.setdefault(anim, []).append((int(idx_text), path))
        else:
            loners.append(path)

    out: List[AnimationInput] = []
    single = len(groups) == 1 and not loners
    for anim_name in sorted(groups, key=natural_key):
        entries = sorted(groups[anim_name], key=lambda item: (item[0], natural_key(item[1].name)))
        # One group in a folder: the folder *is* the animation (art/hero/walk/*.png).
        final_name = name or (folder.name if single else anim_name)
        frames = [
            FrameRef(anim=final_name, index=i, path=path, label=path.name)
            for i, (_idx, path) in enumerate(entries)
        ]
        out.append(AnimationInput(name=final_name, frames=frames, fps=fps, loop=loop, kind="folder"))

    for path in loners:
        image = cache.get(path)
        anim_name = path.stem
        entry = sidecar_entry(path)
        strip_like = max(image.width, image.height) >= 2 * min(image.width, image.height)
        if entry is None and not forced_sheets and auto_sheets and strip_like and not looks_like_sheet(image):
            if sibling_hint(path) is None:
                raise SourceError(
                    f"{path.name} ({image.width}x{image.height}) looks like a sprite sheet but its cell size is "
                    "ambiguous - pass --frame-size WxH, --grid COLSxROWS or --frames N"
                )
        if is_sheet(path):
            cell = sheet_options.get("frame_size")
            count = sheet_options.get("count")
            anim_fps, anim_loop = fps, loop
            sheet_margin = int(sheet_options.get("margin", 0) or 0)
            sheet_spacing = int(sheet_options.get("spacing", 0) or 0)
            if entry is not None:
                size = entry["frame_size"]  # type: ignore[index]
                cell = (int(size[0]), int(size[1]))  # type: ignore[index]
                count = int(entry.get("frames") or 0) or None
                anim_name = str(entry.get("animation") or anim_name)
                anim_fps = float(entry.get("fps") or fps)
                anim_loop = bool(entry.get("loop", loop))
                sheet_margin = int(entry.get("margin", 0) or 0)
                sheet_spacing = int(entry.get("spacing", 0) or 0)
            elif cell is None and not forced_sheets:
                cell = sibling_hint(path)
            out.append(
                slice_sheet(
                    path,
                    image,
                    name=anim_name,
                    frame_size=cell,  # type: ignore[arg-type]
                    grid=sheet_options.get("grid"),  # type: ignore[arg-type]
                    count=count,  # type: ignore[arg-type]
                    margin=sheet_margin,
                    spacing=sheet_spacing,
                    fps=anim_fps,
                    loop=anim_loop,
                    trimmed=entry is not None,
                )
            )
        else:
            out.append(
                AnimationInput(
                    name=anim_name,
                    frames=[FrameRef(anim=anim_name, index=0, path=path, label=path.name)],
                    fps=fps,
                    loop=loop,
                    kind="folder",
                )
            )
    return out


def discover(
    inputs: Sequence[str],
    *,
    named: Optional[Sequence[str]] = None,
    frame_size: Optional[Tuple[int, int]] = None,
    grid: Optional[Tuple[int, int]] = None,
    frames: Optional[int] = None,
    margin: int = 0,
    spacing: int = 0,
    pattern: str = DEFAULT_PATTERN,
    fps: float = 10.0,
    loop: bool = True,
    project_name: Optional[str] = None,
    cache: Optional[ImageCache] = None,
) -> Project:
    """Turn CLI inputs into a :class:`Project`.

    ``inputs`` may contain folders (loose frames or one sub-folder per
    animation) and sprite sheet images.  ``named`` holds ``name=path`` pairs.
    """
    cache = cache or ImageCache()
    entries: List[Tuple[Optional[str], Path]] = [(None, Path(p)) for p in inputs]
    for item in named or []:
        if "=" not in item:
            raise SourceError(f"--anim expects NAME=PATH, got '{item}'")
        anim_name, _, raw_path = item.partition("=")
        entries.append((anim_name.strip(), Path(raw_path.strip())))
    if not entries:
        raise SourceError("no inputs given")

    sheet_options = {
        "frame_size": frame_size,
        "grid": grid,
        "count": frames,
        "margin": margin,
        "spacing": spacing,
    }
    animations: List[AnimationInput] = []
    roots: List[Path] = []
    for explicit_name, path in entries:
        if not path.exists():
            raise SourceError(f"input not found: {path}")
        if path.is_dir():
            roots.append(path)
            found: List[AnimationInput] = []
            subdirs = sorted((p for p in path.iterdir() if p.is_dir() and list_images(p)), key=lambda p: natural_key(p.name))
            for sub in subdirs:
                found.extend(
                    animation_from_folder(
                        sub, name=sub.name, pattern=pattern, fps=fps, loop=loop, cache=cache, sheet_options=sheet_options
                    )
                )
            found.extend(
                animation_from_folder(
                    path,
                    name=explicit_name if not subdirs else None,
                    pattern=pattern,
                    fps=fps,
                    loop=loop,
                    cache=cache,
                    sheet_options=sheet_options,
                )
            )
            if not found:
                raise SourceError(f"no images found in {path}")
            found.sort(key=lambda a: natural_key(a.name))
            animations.extend(found)
        else:
            roots.append(path.parent)
            image = cache.get(path)
            name = explicit_name or path.stem
            animations.append(
                slice_sheet(
                    path,
                    image,
                    name=name,
                    frame_size=frame_size,
                    grid=grid,
                    count=frames,
                    margin=margin,
                    spacing=spacing,
                    fps=fps,
                    loop=loop,
                )
            )

    animations = _dedupe_names(animations)
    root = _common_root(roots)
    name = project_name or _guess_project_name(animations, root)
    return Project(name=name, animations=animations, root=root)


def _dedupe_names(animations: List[AnimationInput]) -> List[AnimationInput]:
    seen: Dict[str, int] = {}
    for anim in animations:
        if anim.name in seen:
            seen[anim.name] += 1
            anim.name = f"{anim.name}_{seen[anim.name]}"
        else:
            seen[anim.name] = 0
    return animations


def _common_root(paths: Sequence[Path]) -> Path:
    if not paths:
        return Path.cwd()
    resolved = [p.resolve() for p in paths]
    common = resolved[0]
    for p in resolved[1:]:
        while not _is_relative_to(p, common):
            if common.parent == common:
                return common
            common = common.parent
    return common


def _is_relative_to(path: Path, other: Path) -> bool:
    try:
        path.relative_to(other)
        return True
    except ValueError:
        return False


def _guess_project_name(animations: Sequence[AnimationInput], root: Path) -> str:
    names = [a.name for a in animations]
    if len(names) == 1:
        return names[0]
    prefix = _common_prefix(names).strip(" _-.")
    if len(prefix) >= 3:
        return prefix
    return root.name or "character"


def _common_prefix(names: Sequence[str]) -> str:
    if not names:
        return ""
    first = names[0]
    for i, ch in enumerate(first):
        for other in names[1:]:
            if i >= len(other) or other[i] != ch:
                return first[:i]
    return first


# ------------------------------------------------------------------- config
def load_project_config(config_path: Path, cache: Optional[ImageCache] = None) -> Tuple[Project, Dict[str, object]]:
    """Load ``anchorpivot.toml`` / ``.json``.

    Returns the project and the raw settings table so the CLI can merge
    analysis options.
    """
    cache = cache or ImageCache()
    config_path = Path(config_path)
    text = config_path.read_text(encoding="utf-8")
    if config_path.suffix.lower() == ".json":
        data = json.loads(text)
    elif HAVE_TOML:
        data = tomllib.loads(text)  # type: ignore[union-attr]
    else:  # pragma: no cover - Python < 3.11 without tomllib
        raise SourceError(
            "reading a TOML config needs Python 3.11+ or the 'tomli' backport "
            "(pip install tomli) - a .json config works everywhere"
        )

    base = config_path.parent
    root = (base / str(data.get("root", "."))).resolve()
    project_name = str(data.get("name") or root.name)
    defaults = dict(data.get("defaults") or {})
    settings = dict(data.get("settings") or data.get("align") or {})
    settings.update({k: v for k, v in defaults.items()})
    default_fps = float(data.get("fps", 10.0))

    anim_entries = data.get("animation") or data.get("animations") or []
    if isinstance(anim_entries, dict):  # {name: {...}} form
        anim_entries = [dict(value, name=key) for key, value in anim_entries.items()]
    animations: List[AnimationInput] = []
    for entry in anim_entries:
        animations.append(_animation_from_config(entry, root, default_fps, cache))
    if not animations:
        raise SourceError(f"{config_path}: no [[animation]] entries found")
    return Project(name=project_name, animations=_dedupe_names(animations), root=root, defaults=defaults), settings


def _animation_from_config(entry: Dict[str, object], root: Path, default_fps: float, cache: ImageCache) -> AnimationInput:
    name = str(entry.get("name") or "anim")
    fps = float(entry.get("fps", default_fps))
    loop = bool(entry.get("loop", True))
    overrides = {k: v for k, v in entry.items() if k in {"anchor", "motion_x", "motion_y", "weight"}}
    sheet = entry.get("sheet")
    folder = entry.get("folder") or entry.get("frames")
    if sheet:
        path = (root / str(sheet)).resolve()
        if not path.exists():
            raise SourceError(f"animation '{name}': sheet not found: {path}")
        size = entry.get("frame_size")
        frame_size = (int(size[0]), int(size[1])) if size else None
        grid = entry.get("grid")
        grid_tuple = (int(grid[0]), int(grid[1])) if grid else None
        anim = slice_sheet(
            path,
            cache.get(path),
            name=name,
            frame_size=frame_size,
            grid=grid_tuple,
            count=int(entry["count"]) if entry.get("count") else None,
            margin=int(entry.get("margin", 0)),
            spacing=int(entry.get("spacing", 0)),
            fps=fps,
            loop=loop,
        )
        anim.overrides = overrides
        return anim
    if folder:
        path = (root / str(folder)).resolve()
        if path.is_dir():
            found = animation_from_folder(path, name=name, pattern=str(entry.get("pattern", DEFAULT_PATTERN)), fps=fps, loop=loop)
            if not found:
                raise SourceError(f"animation '{name}': no images in {path}")
            anim = found[0]
            anim.name = name
            if len(found) > 1:  # merge every group found in that folder
                merged: List[FrameRef] = []
                for part in found:
                    merged.extend(part.frames)
                for i, frame in enumerate(merged):
                    frame.index = i
                    frame.anim = name
                anim.frames = merged
            anim.overrides = overrides
            return anim
        # glob pattern
        matches = sorted(root.glob(str(folder)), key=lambda p: natural_key(p.name))
        matches = [m for m in matches if is_image(m)]
        if not matches:
            raise SourceError(f"animation '{name}': no files matched {folder}")
        frames = [FrameRef(anim=name, index=i, path=p, label=p.name) for i, p in enumerate(matches)]
        return AnimationInput(name=name, frames=frames, fps=fps, loop=loop, kind="folder", overrides=overrides)
    raise SourceError(f"animation '{name}': needs a 'sheet' or 'frames'/'folder' key")


CONFIG_TEMPLATE = """# anchorpivot.toml -- Anchor & Pivot Alignment Utility
name = "{name}"
root = "."
fps = 12

[settings]
anchor = "feet"            # feet | bottom-center | bbox-center | mass-center | top-center | fixed
mode = "auto"              # auto | rigid | per-frame
axes = "xy"                # which axes may be corrected
alpha_threshold = 8        # alpha >= this counts as content
solid_threshold = 128      # alpha >= this counts as body (ignores soft contact shadows)
foot_band = 3              # rows above the lowest body pixel that count as "the feet"
reference_anim = "idle"    # the sheet everything else is aligned to (optional)
jitter_tolerance = 2.0     # <= this much wobble is treated as render error, not animation
pivot_at = "content"       # content = tight canvas | center = pivot at canvas centre
padding = 0

[[animation]]
name = "idle"
sheet = "raw/idle.png"
frame_size = [64, 64]
loop = true

[[animation]]
name = "walk"
sheet = "raw/walk.png"
frame_size = [64, 64]
loop = true

[[animation]]
name = "attack"
frames = "raw/attack"      # a folder of loose frames works too
loop = false
motion_y = "preserve"      # keep the lunge; only align the sheet as a whole
"""
