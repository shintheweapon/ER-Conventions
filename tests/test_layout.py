"""The normal-map layout check."""

import unittest

from checks import layout


class TestSlopeTest(unittest.TestCase):
    """The layout test on a synthetic height field: dR/dv matches dG/du in the DirectX layout."""

    @staticmethod
    def correlation(red, green):
        import numpy as np
        # Rows run along +V (row 0 at the top), columns along +U
        return layout.correlation(np.gradient(red, axis=0), np.gradient(green, axis=1))

    @staticmethod
    def height_field():
        import numpy as np
        size = 128
        v, u = np.mgrid[0:size, 0:size] / size
        height = (0.04 * np.sin(2 * np.pi * 3 * u) * np.cos(2 * np.pi * 2 * v)
                  + 0.08 * np.exp(-((u - 0.3) ** 2 + (v - 0.6) ** 2) / 0.01)
                  - 0.05 * np.exp(-((u - 0.7) ** 2 + (v - 0.25) ** 2) / 0.005))
        dh_dv, dh_du = np.gradient(height, 1.0 / size)
        scale = np.sqrt(1 + dh_du ** 2 + dh_dv ** 2)
        return (-dh_du / scale + 1) / 2, (-dh_dv / scale + 1) / 2

    def test_directx_layout_passes(self):
        red, green = self.height_field()
        self.assertGreater(self.correlation(red, green), 0.9)

    def test_inverted_green_fails(self):
        red, green = self.height_field()
        self.assertLess(self.correlation(red, 1 - green), -0.9)


class TestLayoutTest(unittest.TestCase):
    """The layout test run on whole maps and tiles, and the committed results."""

    def test_directx_map_is_directx_positive(self):
        red, green = TestSlopeTest.height_field()
        pairing, directx, _ = layout.test(red, green)
        self.assertEqual((pairing, directx > 0), (layout.DIRECTX, True))
        self.assertEqual(layout.test_map(red, green)["outcome"], "directx+")

    def test_swapped_map_is_swapped(self):
        # Red stores the V component and green the U component
        red, green = TestSlopeTest.height_field()
        self.assertEqual(layout.test(green, red)[0], layout.SWAPPED)

    def test_inverted_green_is_directx_negative(self):
        red, green = TestSlopeTest.height_field()
        self.assertEqual(layout.test_map(red, 1 - green)["outcome"], "directx-")

    def test_both_channels_inverted_look_the_same_to_the_test(self):
        # The test fixes the pairing and green's sign relative to red, not the overall sign
        red, green = TestSlopeTest.height_field()
        original = layout.test_map(red, green)
        inverted = layout.test_map(1 - red, 1 - green)
        self.assertEqual(inverted["outcome"], original["outcome"])
        self.assertAlmostEqual(inverted["directx"], original["directx"])

    def test_flat_tiles_are_skipped_and_a_flat_map_is_untestable(self):
        import numpy as np
        flat = np.full((512, 256), 0.5)
        self.assertEqual(layout.tiles(flat, flat)["skipped"], 2)
        result = layout.test_map(flat, flat)
        self.assertEqual(result["outcome"], layout.UNTESTABLE)
        self.assertIsNone(result["directx"])

    def test_summary(self):
        tiles = {"directx+": 1, "directx-": 0, "swapped+": 0, "swapped-": 0, "skipped": 0}
        maps = [{"name": "WP_A_1_n.dds", "directx": 0.6, "swapped": 0.2, "outcome": "directx+", "tiles": tiles},
                {"name": "wp_a_2_n.dds", "directx": -0.4, "swapped": -0.1, "outcome": "directx-", "tiles": tiles},
                {"name": "WP_A_3_n.dds", "directx": None, "swapped": None, "outcome": "untestable", "tiles": tiles},
                {"name": "FG_A_1_n.dds", "directx": 0.2, "swapped": 0.3, "outcome": "swapped+", "tiles": tiles}]
        rows = layout.summary(maps)
        self.assertEqual([row["prefix"] for row in rows], ["WP", "FG"])
        self.assertEqual((rows[0]["tested"], rows[0]["untestable"]), (2, 1))
        self.assertEqual(rows[0]["count"]["directx+"], 1)
        self.assertAlmostEqual(rows[0]["directx_median"], 0.1)

    def test_committed_results_have_no_paths(self):
        for entry in layout.load()["maps"]:
            with self.subTest(name=entry["name"]):
                self.assertNotRegex(entry["name"], r"[\\/:]")
