import math
import unittest

import bmesh
from mathutils import Matrix

from organizer import geo
from tests.helpers import MeshAssertions, report


class TestGeo(MeshAssertions, unittest.TestCase):
    def setUp(self):
        geo.reset_scene()

    def test_box_volume_and_manifold(self):
        r = report(geo.box(0, 10, 0, 20, 0, 30))
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)
        self.assertAlmostEqual(r["volume"], 6000, delta=1e-3)

    def test_cut_through_hole(self):
        hole = geo.prism(geo.circle_points(8, 0, 0), -1, 11)
        r = report(geo.cut(geo.box(-10, 10, -10, 10, 0, 10), hole))
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)
        expected = 4000 - math.pi * 4 ** 2 * 10
        self.assertAlmostEqual(r["volume"], expected, delta=0.01 * expected)

    def test_interference(self):
        a = geo.box(0, 20, 0, 20, 0, 20)
        b = geo.box(10, 30, 10, 30, 10, 30)
        self.assertAlmostEqual(geo.interference(a, b), 1000, delta=10)
        self.assertAlmostEqual(report(a)["volume"], 8000, delta=1e-3)

    def test_interference_disjoint(self):
        self.assertEqual(geo.interference(geo.box(0, 1, 0, 1, 0, 1), geo.box(5, 6, 0, 1, 0, 1)), 0.0)

    def test_interference_touching_faces(self):
        a = geo.box(0, 10, 0, 10, 0, 10)
        # A face in contact with float noise from a full turn about Z: contact is not interference.
        b = geo.transform(geo.box(10, 20, 2, 8, 2, 8), Matrix.Rotation(2 * math.pi, 4, "Z"))
        self.assertEqual(geo.interference(a, b), 0.0)
        self.assertEqual(geo.interference(b, a), 0.0)
        c = geo.box(9.5, 20, 2, 8, 2, 8)
        self.assertAlmostEqual(geo.interference(a, c), 18, delta=0.1)

    def test_teardrop_apex_plus_y(self):
        t = geo.teardrop_x(8.4, 0, 10, 20, 90)
        r = report(t)
        self.assertTrue(r["manifold"])
        lo, hi = r["bbox"]
        self.assertGreater(hi[1] - 20, 20 - lo[1])
        self.assertAlmostEqual(hi[1] - 20, 4.2 * math.sqrt(2), delta=1e-3)
        self.assertAlmostEqual(hi[0] - lo[0], 10, delta=1e-3)

    def test_check_solid_rejects_open_mesh(self):
        ob = geo.box(0, 1, 0, 1, 0, 1)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[next(iter(bm.faces))], context="FACES_ONLY")
        bm.to_mesh(ob.data)
        bm.free()
        with self.assertRaises(RuntimeError):
            geo.check_solid(ob, "open box")

    def test_shell_count(self):
        self.assertEqual(report(geo.box(0, 1, 0, 1, 0, 1))["shells"], 1)

    def test_check_solid_rejects_floating_shell(self):
        part = geo.box(0, 10, 0, 10, 0, 10)
        cube = geo.box(20, 21, 0, 1, 0, 1)
        bm = bmesh.new()
        bm.from_mesh(part.data)
        bm.from_mesh(cube.data)
        bm.to_mesh(part.data)
        bm.free()
        self.assertEqual(report(part)["shells"], 2)
        with self.assertRaisesRegex(RuntimeError, "2 shells"):
            geo.check_solid(part, "part plus cube")

    def test_union_overlapping(self):
        r = report(geo.union(geo.box(0, 10, 0, 10, 0, 10), geo.box(5, 15, 0, 10, 0, 10)))
        self.assertTrue(r["manifold"])
        self.assertAlmostEqual(r["volume"], 1500, delta=1e-2)

    def test_to_print_hanger_orientation(self):
        ob = geo.to_print(geo.box(0, 200, 0, 150, 0, 105), "hanger")
        self.assertSize(ob, (200, 105, 150))
        self.assertAlmostEqual(report(ob)["bbox"][0][2], 0.0, delta=1e-4)


if __name__ == "__main__":
    unittest.main()
