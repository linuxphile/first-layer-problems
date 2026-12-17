import math
import unittest

from lamp import geo
from lamp.params import Params


class GeoTests(unittest.TestCase):
    def setUp(self):
        geo.reset_scene()

    def _plate_with_hole(self):
        return geo.difference(geo.box(-10, 10, -10, 10, 0, 10), geo.cyl(8, -1, 11))

    def test_difference_is_manifold(self):
        r = geo.mesh_report(self._plate_with_hole())
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)
        expected = 4000 - math.pi * 16 * 10
        self.assertAlmostEqual(r["volume"] / expected, 1.0, delta=0.01)

    def test_is_inside(self):
        o = self._plate_with_hole()
        self.assertTrue(geo.is_inside(o, (9, 9, 5)))
        self.assertFalse(geo.is_inside(o, (0, 0, 5)))

    def test_tube_bbox(self):
        lo, hi = geo.mesh_report(geo.tube(70, 67.6, 0, 200))["bbox"]
        for got, want in zip(hi - lo, (70, 70, 200)):
            self.assertAlmostEqual(got, want, delta=0.05)

    def test_params_derived(self):
        p = Params()
        self.assertAlmostEqual(p.pocket_d, 61)
        self.assertAlmostEqual(p.groove_od - p.stem_od, 0.4)
        self.assertAlmostEqual(p.stem_od - 2 * p.stem_wall - p.groove_id, 0.4)
        self.assertAlmostEqual(p.stem_z0, 28)
        self.assertAlmostEqual(p.pad_top, 18.8)

    def test_validate_rejects_oversize_switch(self):
        with self.assertRaises(ValueError) as cm:
            Params(switch_l=50, switch_w=18, switch_t=14).validate()
        self.assertIn("switch", str(cm.exception))
