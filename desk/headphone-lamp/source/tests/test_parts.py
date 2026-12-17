import math
import unittest

from mathutils import Vector

from lamp import geo, parts
from lamp.params import Params


class PartCase(unittest.TestCase):
    def assertInside(self, ob, pts):
        for p in pts:
            self.assertTrue(geo.is_inside(ob, p), f"expected solid at {p}")

    def assertEmpty(self, ob, pts):
        for p in pts:
            self.assertFalse(geo.is_inside(ob, p), f"expected empty at {p}")

    def assertBox(self, ob, lo, hi, delta=0.06):
        blo, bhi = geo.mesh_report(ob)["bbox"]
        for got, want in zip(list(blo) + list(bhi), list(lo) + list(hi)):
            self.assertAlmostEqual(got, want, delta=delta)

    def assertSolid(self, ob):
        r = geo.mesh_report(ob)
        self.assertTrue(r["manifold"], "mesh is not manifold")
        self.assertEqual(r["boundary_edges"], 0)
        self.assertGreater(r["volume"], 0)


class StemPlateTests(PartCase):
    def setUp(self):
        geo.reset_scene()

    def test_stem(self):
        s = parts.make_stem(Params())
        self.assertSolid(s)
        self.assertBox(s, (-35, -35, 28), (35, 35, 228))
        self.assertInside(s, [(34.4, 0, 100)])
        self.assertEmpty(s, [(0, 0, 100), (33, 0, 100)])

    def test_plate(self):
        pl = parts.make_plate(Params())
        self.assertSolid(pl)
        self.assertBox(pl, (-68, -68, -2), (68, 68, 18.8))
        self.assertInside(pl, [(0, -50, 10), (64.5, 0, 2), (0, 0, -1)])
        self.assertEmpty(pl, [(0, 64.5, 2), (38.9, 38.9, -1.8)])


class BaseTests(PartCase):
    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.base = parts.make_base(Params())

    def test_solid_and_bbox(self):
        self.assertSolid(self.base)
        self.assertBox(self.base, (-68, -68, 0), (68, 68, 34))

    def test_empty_regions(self):
        self.assertEmpty(self.base, [
            (0, 0, 30), (29, 0, 30), (34.4, 0, 31), (0, -50, 33), (0, -50, 20),
            (0, 67, 5), (0, -67.5, 12), (20, -50, 28), (23.8, -50, 28), (0, -46, 33.5)])

    def test_solid_regions(self):
        self.assertInside(self.base, [
            (34.4, 0, 27), (32, 0, 30), (0, -67, 2), (0, -64, 12), (45, 25, 20),
            (0, -58.9, 28), (60, 0, 33), (67, 0, 15), (23.8, -44, 28), (0, -46, 32.0)])

    def test_puck_clips(self):
        # clips at 90, 210, 330 degrees; tip radius 29.8 between z 32.7 and 33.0
        for deg in (90, 210, 330):
            a = math.radians(deg)
            self.assertInside(self.base, [(30.1 * math.cos(a), 30.1 * math.sin(a), 32.9)])
            self.assertEmpty(self.base, [(30.1 * math.cos(a), 30.1 * math.sin(a), 32.5)])
        a = math.radians(30)
        self.assertEmpty(self.base, [(30.1 * math.cos(a), 30.1 * math.sin(a), 32.9)])

    def test_button_offset(self):
        b = parts.make_base(Params(button_offset_x=5, button_offset_y=2))
        self.assertEmpty(b, [(5, -48, 32)])
        self.assertInside(b, [(-3, -50, 32)])

    def test_rejects_oversize_switch(self):
        with self.assertRaises(ValueError) as cm:
            parts.make_base(Params(switch_l=50, switch_w=18, switch_t=14))
        self.assertIn("switch", str(cm.exception))


class CradleTests(PartCase):
    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.cradle = parts.make_cradle(Params())

    def test_solid_and_bbox(self):
        self.assertSolid(self.cradle)
        self.assertBox(self.cradle, (-60, -35, 222), (60, 35, 283), delta=0.1)

    def test_regions(self):
        self.assertInside(self.cradle, [(32.6, 0, 225), (0, 0, 270), (55, 0, 256), (0, 21.5, 281)])
        self.assertEmpty(self.cradle, [(0, 0, 225), (0, 0, 250), (0, 0, 280), (55, 0, 264)])

    def test_prints_without_supports(self):
        down = Vector((0, 0, -1))
        for n, vs in geo.faces(self.cradle):
            if n.z >= -0.01:
                continue
            zs = [v.z for v in vs]
            if max(zs) <= 222.01:          # bed contact
                continue
            if abs(max(zs) - 228) < 0.05 and abs(min(zs) - 228) < 0.05:  # 1.4 mm shoulder on the stem
                continue
            if all(math.hypot(v.x, v.y) < 0.3 for v in vs):   # 0.4 mm flat at the tip of the internal cone
                continue
            angle = math.degrees(n.angle(down))
            self.assertGreaterEqual(angle, 40, f"overhang face at z={min(zs):.1f}..{max(zs):.1f}")
