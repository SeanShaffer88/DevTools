"""Silhouette measurement: ground line, feet, blobs, soft shadows."""

from __future__ import annotations

import unittest

from helpers import make_frame

from anchorpivot.image import RGBAImage
from anchorpivot.mask import Mask, filter_mask
from anchorpivot.measure import MeasureOptions, measure_frame


class MaskTests(unittest.TestCase):
    def test_profiles_and_bbox(self):
        img = make_frame((16, 16), ground=10, height=4, width=3, center_x=8)
        mask = Mask.from_alpha(16, 16, img.alpha_bytes(), 8)
        self.assertEqual(mask.bbox.as_tuple(), (6, 6, 9, 10))
        self.assertEqual(mask.area, 12)
        self.assertEqual(mask.centroid(), (7.5, 8.0))
        self.assertEqual(mask.touches_edges(), (False, False, False, False))

    def test_components(self):
        img = make_frame((16, 16), ground=10, height=4, width=3, center_x=8, speck=(14, 14))
        mask = Mask.from_alpha(16, 16, img.alpha_bytes(), 8)
        comps = mask.components()
        self.assertEqual(len(comps), 2)
        self.assertEqual(comps[0].area, 12)
        self.assertEqual(comps[1].area, 1)
        filtered, _ = filter_mask(mask, largest_only=True)
        self.assertEqual(filtered.area, 12)
        self.assertEqual(filtered.bbox.as_tuple(), (6, 6, 9, 10))

    def test_edge_detection(self):
        img = RGBAImage.new(4, 4, (255, 255, 255, 255))
        mask = Mask.from_alpha(4, 4, img.alpha_bytes(), 8)
        self.assertEqual(mask.touches_edges(), (True, True, True, True))


class MeasureTests(unittest.TestCase):
    def test_ground_and_feet(self):
        img = make_frame((32, 32), ground=24, height=10, width=6, center_x=16)
        m = measure_frame(img, MeasureOptions())
        self.assertFalse(m.empty)
        self.assertEqual(m.ground, 24.0)
        self.assertEqual(m.top, 14.0)
        self.assertAlmostEqual(m.foot_x, 16.0)
        self.assertEqual(m.content.as_tuple(), (13, 14, 19, 24))

    def test_soft_shadow_does_not_move_the_ground(self):
        img = make_frame((32, 32), ground=24, height=10, shadow=True, shadow_depth=3)
        m = measure_frame(img, MeasureOptions())
        self.assertEqual(m.ground, 24.0, "a 60-alpha contact shadow must not count as body")
        self.assertEqual(m.content.y1, 27, "but it is still part of the content rect")

    def test_shadow_counts_when_threshold_disabled(self):
        img = make_frame((32, 32), ground=24, height=10, shadow=True, shadow_depth=3)
        m = measure_frame(img, MeasureOptions(solid_threshold=0))
        self.assertEqual(m.ground, 27.0)

    def test_offcenter_feet(self):
        img = make_frame((32, 32), ground=20, center_x=10.0, width=4)
        m = measure_frame(img, MeasureOptions())
        self.assertAlmostEqual(m.foot_x, 10.0)
        self.assertEqual(m.ground, 20.0)

    def test_empty_frame(self):
        m = measure_frame(RGBAImage.new(16, 16), MeasureOptions())
        self.assertTrue(m.empty)
        self.assertEqual(m.ground, 16.0)

    def test_clipped_frame_flags_edges(self):
        img = make_frame((16, 16), ground=16, height=16, width=4, center_x=8)
        m = measure_frame(img, MeasureOptions())
        self.assertTrue(m.clipped)
        self.assertEqual(m.touches, (False, True, False, True))

    def test_stray_blob_can_be_filtered(self):
        img = make_frame((32, 32), ground=24, height=10, speck=(28, 29))
        loose = measure_frame(img, MeasureOptions())
        self.assertEqual(loose.ground, 30.0, "the speck below the feet defines the ground by default")
        clean = measure_frame(img, MeasureOptions(largest_component_only=True))
        self.assertEqual(clean.ground, 24.0)
        self.assertEqual(clean.components, 2, "the blob count is still reported")


if __name__ == "__main__":
    unittest.main()
