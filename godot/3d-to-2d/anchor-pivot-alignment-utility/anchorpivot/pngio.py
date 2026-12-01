"""PNG reading/writing with **zero required dependencies**.

A pure-Python PNG codec is implemented here so the utility can be dropped into
any art pipeline without a ``pip install``.  When Pillow *is* importable it is
used instead (faster, and it also unlocks non-PNG inputs such as TGA/WEBP).

Supported by the pure codec
---------------------------
* colour types 0 (gray), 2 (RGB), 3 (palette), 4 (gray+alpha), 6 (RGBA)
* bit depths 1/2/4/8/16 (16-bit is reduced to 8-bit by keeping the high byte)
* ``tRNS`` transparency for palette and gray/RGB keys
* Adam7 interlacing
* all five scanline filters

Everything is normalised to straight 8-bit RGBA.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import List, Optional, Tuple

from .image import RGBAImage

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

try:  # pragma: no cover - depends on the environment
    from PIL import Image as _PILImage  # type: ignore

    HAVE_PILLOW = True
except Exception:  # pragma: no cover
    _PILImage = None
    HAVE_PILLOW = False

#: Set to ``False`` to force the pure-Python codec (used by the test-suite).
USE_PILLOW = HAVE_PILLOW

IMAGE_SUFFIXES = (".png",)
PILLOW_SUFFIXES = (".png", ".tga", ".bmp", ".webp", ".tif", ".tiff", ".jpg", ".jpeg", ".gif")


class PNGError(ValueError):
    """Raised when a PNG file cannot be decoded."""


# ---------------------------------------------------------------- public API
def supported_suffixes() -> Tuple[str, ...]:
    return PILLOW_SUFFIXES if (USE_PILLOW and HAVE_PILLOW) else IMAGE_SUFFIXES


def load_image(path) -> RGBAImage:
    """Load any supported image file as :class:`RGBAImage`."""
    path = Path(path)
    if USE_PILLOW and HAVE_PILLOW:
        with _PILImage.open(path) as im:  # pragma: no cover - exercised when Pillow exists
            im = im.convert("RGBA")
            return RGBAImage(im.width, im.height, bytearray(im.tobytes()))
    if path.suffix.lower() not in IMAGE_SUFFIXES:
        raise PNGError(
            f"{path.name}: the built-in codec only reads PNG files. "
            "Install Pillow (pip install pillow) to read other formats."
        )
    return decode_png(path.read_bytes())


def save_image(path, image: RGBAImage) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if USE_PILLOW and HAVE_PILLOW and path.suffix.lower() != ".png":  # pragma: no cover
        im = _PILImage.frombytes("RGBA", (image.width, image.height), bytes(image.data))
        im.save(path)
        return
    path.write_bytes(encode_png(image))


# ------------------------------------------------------------------ decoding
def decode_png(blob: bytes) -> RGBAImage:
    if blob[:8] != PNG_SIGNATURE:
        raise PNGError("not a PNG file (bad signature)")

    pos = 8
    width = height = 0
    bit_depth = color_type = interlace = 0
    palette: Optional[bytes] = None
    trns: Optional[bytes] = None
    idat: List[bytes] = []
    size = len(blob)

    while pos + 8 <= size:
        (length,) = struct.unpack(">I", blob[pos : pos + 4])
        ctype = blob[pos + 4 : pos + 8]
        data = blob[pos + 8 : pos + 8 + length]
        pos += 12 + length  # length + type + data + crc
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", data)
        elif ctype == b"PLTE":
            palette = data
        elif ctype == b"tRNS":
            trns = data
        elif ctype == b"IDAT":
            idat.append(data)
        elif ctype == b"IEND":
            break

    if width <= 0 or height <= 0:
        raise PNGError("missing or invalid IHDR chunk")
    if color_type not in (0, 2, 3, 4, 6):
        raise PNGError(f"unsupported colour type {color_type}")
    if bit_depth not in (1, 2, 4, 8, 16):
        raise PNGError(f"unsupported bit depth {bit_depth}")
    if not idat:
        raise PNGError("no image data (IDAT) found")

    raw = zlib.decompress(b"".join(idat))
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    out = bytearray(width * height * 4)

    if interlace == 0:
        samples = _unfilter_pass(raw, width, height, channels, bit_depth)
        _expand_into(out, samples, width, height, 0, 0, 1, 1, width, color_type, bit_depth, palette, trns, channels)
    elif interlace == 1:
        offset = 0
        for x0, y0, dx, dy in _ADAM7:
            pw = (width - x0 + dx - 1) // dx
            ph = (height - y0 + dy - 1) // dy
            if pw <= 0 or ph <= 0:
                continue
            stride = (pw * channels * bit_depth + 7) // 8
            chunk = raw[offset : offset + (stride + 1) * ph]
            offset += (stride + 1) * ph
            samples = _unfilter_pass(chunk, pw, ph, channels, bit_depth)
            _expand_into(out, samples, pw, ph, x0, y0, dx, dy, width, color_type, bit_depth, palette, trns, channels)
    else:
        raise PNGError(f"unsupported interlace method {interlace}")

    return RGBAImage(width, height, out)


_ADAM7 = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)


def _unfilter_pass(raw: bytes, width: int, height: int, channels: int, bit_depth: int) -> bytearray:
    """Undo PNG scanline filtering, returning the concatenated raw scanlines."""
    bits_per_pixel = channels * bit_depth
    stride = (width * bits_per_pixel + 7) // 8
    bpp = max(1, bits_per_pixel // 8)
    out = bytearray(height * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(height):
        if pos >= len(raw):
            break
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos : pos + stride])
        pos += stride
        if len(line) < stride:  # truncated file: pad so we fail soft
            line.extend(b"\x00" * (stride - len(line)))
        if ftype == 0:
            pass
        elif ftype == 1:  # Sub
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            if prev:
                for i in range(stride):
                    line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                up = prev[i]
                ul = prev[i - bpp] if i >= bpp else 0
                p = left + up - ul
                pa = p - left
                if pa < 0:
                    pa = -pa
                pb = p - up
                if pb < 0:
                    pb = -pb
                pc = p - ul
                if pc < 0:
                    pc = -pc
                if pa <= pb and pa <= pc:
                    pred = left
                elif pb <= pc:
                    pred = up
                else:
                    pred = ul
                line[i] = (line[i] + pred) & 0xFF
        else:
            raise PNGError(f"unknown scanline filter {ftype}")
        out[y * stride : (y + 1) * stride] = line
        prev = line
    return out


def _iter_samples(line: bytes, width: int, channels: int, bit_depth: int):
    """Yield ``width * channels`` sample values scaled to 0..255."""
    if bit_depth == 8:
        return memoryview(line)[: width * channels]
    if bit_depth == 16:
        return memoryview(line)[: width * channels * 2][0::2]
    # sub-byte depths
    values = bytearray()
    mask = (1 << bit_depth) - 1
    per_byte = 8 // bit_depth
    scale = 255 // mask
    total = width * channels
    for i in range(total):
        byte = line[i // per_byte]
        shift = 8 - bit_depth * ((i % per_byte) + 1)
        values.append(((byte >> shift) & mask) * scale)
    return values


def _expand_into(
    out: bytearray,
    samples: bytearray,
    width: int,
    height: int,
    x0: int,
    y0: int,
    dx: int,
    dy: int,
    img_width: int,
    color_type: int,
    bit_depth: int,
    palette: Optional[bytes],
    trns: Optional[bytes],
    channels: int,
) -> None:
    stride = (width * channels * bit_depth + 7) // 8
    raw_palette = palette or b""
    for row in range(height):
        line = samples[row * stride : (row + 1) * stride]
        vals = _iter_samples(line, width, channels, bit_depth)
        ty = y0 + row * dy
        if ty >= (len(out) // 4) // img_width:
            break
        base_row = ty * img_width
        if color_type == 6:
            for col in range(width):
                di = (base_row + x0 + col * dx) * 4
                si = col * 4
                out[di : di + 4] = bytes(vals[si : si + 4])
        elif color_type == 2:
            key = None
            if trns and len(trns) >= 6:
                key = (trns[0 if bit_depth == 8 else 1], trns[2 if bit_depth == 8 else 3], trns[4 if bit_depth == 8 else 5])
            for col in range(width):
                di = (base_row + x0 + col * dx) * 4
                si = col * 3
                r, g, b = vals[si], vals[si + 1], vals[si + 2]
                a = 0 if (key is not None and (r, g, b) == key) else 255
                out[di : di + 4] = bytes((r, g, b, a))
        elif color_type == 0:
            key = trns[1] if (trns and len(trns) >= 2 and bit_depth == 8) else None
            for col in range(width):
                di = (base_row + x0 + col * dx) * 4
                v = vals[col]
                a = 0 if (key is not None and v == key) else 255
                out[di : di + 4] = bytes((v, v, v, a))
        elif color_type == 4:
            for col in range(width):
                di = (base_row + x0 + col * dx) * 4
                v = vals[col * 2]
                a = vals[col * 2 + 1]
                out[di : di + 4] = bytes((v, v, v, a))
        elif color_type == 3:
            mask = (1 << bit_depth) - 1
            scale = 255 // mask if bit_depth < 8 else 1
            for col in range(width):
                di = (base_row + x0 + col * dx) * 4
                idx = vals[col] // scale if bit_depth < 8 else vals[col]
                pi = idx * 3
                if pi + 2 < len(raw_palette):
                    r, g, b = raw_palette[pi], raw_palette[pi + 1], raw_palette[pi + 2]
                else:
                    r = g = b = 0
                a = trns[idx] if (trns and idx < len(trns)) else 255
                out[di : di + 4] = bytes((r, g, b, a))


# ------------------------------------------------------------------ encoding
_ABS_TABLE = bytes(min(v, 256 - v) if v else 0 for v in range(256))


def encode_png(image: RGBAImage, *, compress_level: int = 9) -> bytes:
    """Encode an :class:`RGBAImage` as an 8-bit RGBA PNG."""
    if USE_PILLOW and HAVE_PILLOW:  # pragma: no cover - exercised when Pillow exists
        import io

        im = _PILImage.frombytes("RGBA", (image.width, image.height), bytes(image.data))
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=False, compress_level=compress_level)
        return buf.getvalue()

    width, height = image.width, image.height
    stride = width * 4
    data = image.data
    cheap = width * height > 4_000_000
    raw = bytearray()
    prev = bytes(stride)
    for y in range(height):
        line = bytes(data[y * stride : (y + 1) * stride])
        if cheap:
            if line == prev:
                raw.append(2)
                raw.extend(bytes(stride))
            else:
                raw.append(0)
                raw.extend(line)
        else:
            best_type, best_line, best_score = 0, line, _score(line)
            up = bytes((line[i] - prev[i]) & 0xFF for i in range(stride))
            score = _score(up)
            if score < best_score:
                best_type, best_line, best_score = 2, up, score
            sub = bytearray(line[:4])
            sub.extend((line[i] - line[i - 4]) & 0xFF for i in range(4, stride))
            score = _score(sub)
            if score < best_score:
                best_type, best_line, best_score = 1, bytes(sub), score
            raw.append(best_type)
            raw.extend(best_line)
        prev = line

    idat = zlib.compress(bytes(raw), compress_level)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    out = bytearray(PNG_SIGNATURE)
    out += _chunk(b"IHDR", ihdr)
    out += _chunk(b"IDAT", idat)
    out += _chunk(b"IEND", b"")
    return bytes(out)


def _score(line: bytes) -> int:
    return sum(line.translate(_ABS_TABLE))


def _chunk(ctype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)
