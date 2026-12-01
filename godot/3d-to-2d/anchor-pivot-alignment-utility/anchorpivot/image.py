"""Minimal RGBA image container used across the toolkit.

The whole utility works on 8-bit RGBA buffers so that it can run with zero
third-party dependencies.  Pillow is used transparently when it is installed
(see :mod:`anchorpivot.pngio`) but nothing in the analysis code depends on it.

Coordinate conventions used everywhere in this project
------------------------------------------------------
* ``x`` grows right, ``y`` grows down (same as Godot / image space).
* Pixel ``(i, j)`` covers the continuous square ``[i, i+1] x [j, j+1]``; its
  centre is ``(i + 0.5, j + 0.5)``.
* Because of that, the *bottom edge* of the lowest opaque row ``j`` is the
  continuous coordinate ``j + 1``.  Anchors are continuous coordinates, so a
  "feet on the floor" anchor sits exactly on the pixel grid line the sprite
  stands on.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

RGBA = Tuple[int, int, int, int]


@dataclass
class RGBAImage:
    """An 8-bit RGBA raster image."""

    width: int
    height: int
    data: bytearray

    # ------------------------------------------------------------------ ctor
    def __post_init__(self) -> None:
        expected = self.width * self.height * 4
        if len(self.data) != expected:
            raise ValueError(
                f"buffer size {len(self.data)} does not match {self.width}x{self.height} RGBA ({expected})"
            )
        if not isinstance(self.data, bytearray):
            self.data = bytearray(self.data)

    @classmethod
    def new(cls, width: int, height: int, color: RGBA = (0, 0, 0, 0)) -> "RGBAImage":
        if width < 0 or height < 0:
            raise ValueError("image dimensions must be non-negative")
        if color == (0, 0, 0, 0):
            data = bytearray(width * height * 4)
        else:
            data = bytearray(bytes(color) * (width * height))
        return cls(width, height, data)

    # ------------------------------------------------------------- accessors
    @property
    def size(self) -> Tuple[int, int]:
        return (self.width, self.height)

    def copy(self) -> "RGBAImage":
        return RGBAImage(self.width, self.height, bytearray(self.data))

    def get_pixel(self, x: int, y: int) -> RGBA:
        i = (y * self.width + x) * 4
        return (self.data[i], self.data[i + 1], self.data[i + 2], self.data[i + 3])

    def set_pixel(self, x: int, y: int, color: RGBA) -> None:
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        i = (y * self.width + x) * 4
        self.data[i : i + 4] = bytes(color)

    def alpha_bytes(self) -> bytes:
        """Return the alpha plane as ``width * height`` bytes (row major)."""
        return bytes(self.data[3::4])

    def row(self, y: int) -> memoryview:
        stride = self.width * 4
        return memoryview(self.data)[y * stride : (y + 1) * stride]

    # ------------------------------------------------------------ operations
    def crop(self, x: int, y: int, width: int, height: int) -> "RGBAImage":
        """Crop a rectangle; areas outside the image come back fully transparent."""
        out = RGBAImage.new(width, height)
        src_stride = self.width * 4
        dst_stride = width * 4
        for row_index in range(height):
            sy = y + row_index
            if sy < 0 or sy >= self.height:
                continue
            sx0 = max(0, x)
            sx1 = min(self.width, x + width)
            if sx1 <= sx0:
                continue
            dx0 = sx0 - x
            s = sy * src_stride + sx0 * 4
            d = row_index * dst_stride + dx0 * 4
            n = (sx1 - sx0) * 4
            out.data[d : d + n] = self.data[s : s + n]
        return out

    def paste(self, src: "RGBAImage", dx: int, dy: int) -> bool:
        """Copy ``src`` over this image (replace, not blend).

        Returns ``True`` when some of the *non transparent* source pixels fell
        outside the destination (i.e. content was clipped).
        """
        clipped = False
        src_stride = src.width * 4
        dst_stride = self.width * 4
        for row_index in range(src.height):
            ty = dy + row_index
            srow = src.data[row_index * src_stride : (row_index + 1) * src_stride]
            if ty < 0 or ty >= self.height:
                if any(srow[3::4]):
                    clipped = True
                continue
            sx0 = max(0, -dx)
            sx1 = min(src.width, self.width - dx)
            if sx1 <= sx0:
                if any(srow[3::4]):
                    clipped = True
                continue
            if sx0 > 0 and any(srow[3 : sx0 * 4 : 4]):
                clipped = True
            if sx1 < src.width and any(srow[sx1 * 4 + 3 :: 4]):
                clipped = True
            d = ty * dst_stride + (dx + sx0) * 4
            n = (sx1 - sx0) * 4
            self.data[d : d + n] = srow[sx0 * 4 : sx0 * 4 + n]
        return clipped

    def composite(self, src: "RGBAImage", dx: int, dy: int, opacity: float = 1.0) -> None:
        """Alpha-blend ``src`` over this image (slow path, used for overlays)."""
        for sy in range(src.height):
            ty = dy + sy
            if ty < 0 or ty >= self.height:
                continue
            for sx in range(src.width):
                tx = dx + sx
                if tx < 0 or tx >= self.width:
                    continue
                si = (sy * src.width + sx) * 4
                sa = src.data[si + 3] * opacity
                if sa <= 0:
                    continue
                self._blend_index((ty * self.width + tx) * 4, src.data[si], src.data[si + 1], src.data[si + 2], sa)

    def _blend_index(self, di: int, r: int, g: int, b: int, a: float) -> None:
        af = a / 255.0
        inv = 1.0 - af
        d = self.data
        d[di] = int(r * af + d[di] * inv + 0.5)
        d[di + 1] = int(g * af + d[di + 1] * inv + 0.5)
        d[di + 2] = int(b * af + d[di + 2] * inv + 0.5)
        d[di + 3] = int(a + d[di + 3] * inv + 0.5)

    # ------------------------------------------------------------- debug draw
    def fill_rect(self, x: int, y: int, w: int, h: int, color: RGBA) -> None:
        for yy in range(y, y + h):
            if yy < 0 or yy >= self.height:
                continue
            for xx in range(x, x + w):
                if xx < 0 or xx >= self.width:
                    continue
                self._blend_index((yy * self.width + xx) * 4, color[0], color[1], color[2], float(color[3]))

    def draw_hline(self, y: int, x0: int, x1: int, color: RGBA) -> None:
        self.fill_rect(min(x0, x1), y, abs(x1 - x0) + 1, 1, color)

    def draw_vline(self, x: int, y0: int, y1: int, color: RGBA) -> None:
        self.fill_rect(x, min(y0, y1), 1, abs(y1 - y0) + 1, color)

    def draw_rect_outline(self, x: int, y: int, w: int, h: int, color: RGBA) -> None:
        if w <= 0 or h <= 0:
            return
        self.draw_hline(y, x, x + w - 1, color)
        self.draw_hline(y + h - 1, x, x + w - 1, color)
        self.draw_vline(x, y, y + h - 1, color)
        self.draw_vline(x + w - 1, y, y + h - 1, color)

    def draw_cross(self, x: int, y: int, color: RGBA, arm: int = 3) -> None:
        self.draw_hline(y, x - arm, x + arm, color)
        self.draw_vline(x, y - arm, y + arm, color)

    # ------------------------------------------------------------ conversions
    def to_rows(self) -> Iterable[memoryview]:
        for y in range(self.height):
            yield self.row(y)


def frame_grid(
    sheet: RGBAImage,
    frame_width: int,
    frame_height: int,
    *,
    columns: Optional[int] = None,
    rows: Optional[int] = None,
    count: Optional[int] = None,
    margin: int = 0,
    spacing: int = 0,
) -> list:
    """Slice ``sheet`` into cells, returning ``(x, y, w, h)`` rectangles."""
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError("frame size must be positive")
    usable_w = sheet.width - 2 * margin + spacing
    usable_h = sheet.height - 2 * margin + spacing
    max_cols = max(0, usable_w // (frame_width + spacing))
    max_rows = max(0, usable_h // (frame_height + spacing))
    cols = columns or max_cols
    rws = rows or max_rows
    rects = []
    for ry in range(rws):
        for rx in range(cols):
            x = margin + rx * (frame_width + spacing)
            y = margin + ry * (frame_height + spacing)
            if x + frame_width > sheet.width or y + frame_height > sheet.height:
                continue
            rects.append((x, y, frame_width, frame_height))
    if count is not None:
        rects = rects[:count]
    return rects
