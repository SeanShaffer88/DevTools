"""The built-in PNG codec must match what Pillow produces, byte for byte."""

from __future__ import annotations

import base64
import unittest

from helpers import make_frame  # noqa: F401  (adds the repo root to sys.path)

from anchorpivot import pngio
from anchorpivot.image import RGBAImage

# (png bytes, expected RGBA bytes) pairs produced with Pillow.
GOLDEN = {
    "gray8": (
        "iVBORw0KGgoAAAANSUhEUgAAAAYAAAAFCAAAAABDM8I6AAAALElEQVR4nGNUkpCQkJBgmvDr169fvxjXSEhKmEowRklISEhIsNz9+vXr168AzD4N0PO5J5cAAAAASUVORK5CYII=",
        "IiIi/zo6Ov9SUlL/ampq/4KCgv+ampr/srKy/zQ0NP9MTEz/ZGRk/3x8fP+UlJT/rKys/8TExP/d3d3/9fX1/yoqKv9CQkL/Wlpa/3Jycv+Kior/oqKi/7q6uv/S0tL/Nzc3/09PT/9nZ2f/f39//5eXl/+vr6//",
    ),
    "palette_trns": (
        "iVBORw0KGgoAAAANSUhEUgAAAAYAAAAFBAMAAACUdoDVAAAAGFBMVEUAKFoYJ80ZVmSybaPkmyF3AYtDdd9EpHa95U+vAAAACHRSTlMA/////////9XKVDIAAAAcSURBVHicY2SSC2BgZTBmYGAQZGBjYGBgYHABAAujAQVPPHJ0AAAAAElFTkSuQmCC",
        "AChaABlWZP8ZVmT/AChaAESkdv8AKFoAAChaAHcBi/8AKFoAAChaALJto/+ybaP/AChaAAAoWgAAKFoAAChaABgnzf8YJ83/AChaAEN13/8AKFoAAChaAAAoWgAAKFoAAChaAAAoWgAAKFoAAChaAOSbIf/kmyH/",
    ),
    "rgb8": (
        "iVBORw0KGgoAAAANSUhEUgAAAAYAAAAFCAIAAADpOgqxAAAAJ0lEQVR4nGNk0IgSlGdHRixpu7TQhBjPzFmHLmQUdgNdaIYAE5oQADicC1RBSjTQAAAAAElFTkSuQmCC",
        "ACha/xFHYf8iZmj/M4Vv/0Skdv9Vw33/ZuKE/3cBi/+IIJL/mT+Z/6peoP+7faf/zJyu/927tf/u2rz///nD/xAYyv8hN9H/MlbY/0N13/9UlOb/ZbPt/3bS9P+H8fv/mBAC/6kvCf+6ThD/y20X/9yMHv/tqyX/",
    ),
    "gray_alpha8": (
        "iVBORw0KGgoAAAANSUhEUgAAAAYAAAAFCAQAAADMUVVtAAAAMklEQVR4nGNUYpD4L8EgwSjxX4KBaQLDLzhkXMMg8V+SQYLR9L8EA2MUkjKWuwxf4RAAW/sTzayfJJkAAAAASUVORK5CYII=",
        "IiIiADo6Ov9SUlL/ampqAIKCgv+ampr/srKyADQ0NP9MTEz/ZGRkAHx8fP+UlJT/rKysAMTExP/d3d3/9fX1ACoqKv9CQkL/WlpaAHJycv+Kior/oqKiALq6uv/S0tL/Nzc3AE9PT/9nZ2f/f39/AJeXl/+vr6//",
    ),
    "interlaced_rgba": (
        "iVBORw0KGgoAAAANSUhEUgAAAAYAAAAFCAYAAABmWJ3mAAAANUlEQVR4nGNk0IhiEJRn/y8oz84gKM/OCGOzpO3SYoAKomDGM3PWYdXBaBR2A7vEDAEmrBIAp1wTUNFqtlEAAAAASUVORK5CYII=",
        "AChaABFHYf8iZmj/M4VvAESkdv9Vw33/ZuKEAHcBi/+IIJL/mT+ZAKpeoP+7faf/zJyuAN27tf/u2rz///nDABAYyv8hN9H/MlbYAEN13/9UlOb/ZbPtAHbS9P+H8fv/mBACAKkvCf+6ThD/y20XANyMHv/tqyX/",
    ),
}


class PngDecodeTests(unittest.TestCase):
    def test_golden_files(self):
        for name, (png_b64, rgba_b64) in GOLDEN.items():
            with self.subTest(name=name):
                image = pngio.decode_png(base64.b64decode(png_b64))
                self.assertEqual(bytes(image.data), base64.b64decode(rgba_b64))
                self.assertEqual((image.width, image.height), (6, 5))

    def test_roundtrip_random_like_data(self):
        image = RGBAImage.new(29, 17)
        for i in range(0, len(image.data), 4):
            image.data[i] = (i * 7) % 256
            image.data[i + 1] = (i * 13) % 256
            image.data[i + 2] = (i * 29) % 256
            image.data[i + 3] = 0 if (i // 4) % 5 == 0 else 255
        blob = pngio.encode_png(image)
        back = pngio.decode_png(blob)
        self.assertEqual(bytes(back.data), bytes(image.data))
        self.assertEqual(back.size, image.size)

    def test_rejects_non_png(self):
        with self.assertRaises(pngio.PNGError):
            pngio.decode_png(b"not a png at all")

    def test_encoded_file_starts_with_signature(self):
        blob = pngio.encode_png(RGBAImage.new(2, 2, (1, 2, 3, 4)))
        self.assertTrue(blob.startswith(pngio.PNG_SIGNATURE))
        self.assertIn(b"IEND", blob)


class ImageTests(unittest.TestCase):
    def test_crop_outside_is_transparent(self):
        img = RGBAImage.new(4, 4, (10, 20, 30, 255))
        crop = img.crop(-2, -2, 4, 4)
        self.assertEqual(crop.get_pixel(0, 0), (0, 0, 0, 0))
        self.assertEqual(crop.get_pixel(3, 3), (10, 20, 30, 255))

    def test_paste_reports_clipping(self):
        dst = RGBAImage.new(4, 4)
        src = RGBAImage.new(4, 4, (255, 0, 0, 255))
        self.assertFalse(dst.paste(src, 0, 0))
        self.assertTrue(dst.paste(src, 2, 0))

    def test_alpha_plane(self):
        img = make_frame((8, 8), ground=6, height=3, width=2, center_x=4)
        alpha = img.alpha_bytes()
        self.assertEqual(len(alpha), 64)
        self.assertEqual(sum(1 for a in alpha if a), 6)


if __name__ == "__main__":
    unittest.main()
