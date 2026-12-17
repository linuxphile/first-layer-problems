import math
import unittest

import bmesh
from mathutils import Matrix

from organizer import geo
from organizer.params import Params
from organizer.parts import make_side
from tests.helpers import MeshAssertions, report

P = Params()
RODS = [(y, z) for z in (90, 220) for y in (20, 180)]
INSERTS = [(50, 75), (150, 75), (50, 175), (150, 175)]
RIB_X = 6.5  # mid-height of the ribs, above the plate
PLATE_X = 2.5


def mirror_about_y_mid(ob):
    """Copy of ob reflected about the plane Y = depth / 2, with face winding restored."""
    c = geo.transform(geo.copy(ob), Matrix.Translation((0, P.depth, 0)) @ Matrix.Scale(-1, 4, (0, 1, 0)))
    bm = bmesh.new()
    bm.from_mesh(c.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(c.data)
    bm.free()
    return c


def snapped(ob, q=1e-4):
    """Copy of ob with vertices rounded to a q mm grid. The exact boolean solver mishandles two meshes whose
    coincident surfaces differ by floating-point noise (about 1e-13 mm); snapping makes them bit-identical."""
    c = geo.copy(ob)
    for v in c.data.vertices:
        v.co = [round(x / q) * q for x in v.co]
    c.data.update()
    return c


class TestSide(MeshAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.s = make_side(P)

    def test_closed_solid(self):
        r = report(self.s)
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)

    def test_envelope(self):
        self.assertSize(self.s, (8, 200, 248))
        lo, _hi = report(self.s)["bbox"]
        self.assertAlmostEqual(lo[0], 0.0, delta=1e-4)
        self.assertAlmostEqual(lo[1], 0.0, delta=1e-4)
        self.assertAlmostEqual(lo[2], 0.0, delta=1e-4)

    def test_print_fits(self):
        pr = geo.to_print(self.s, "side")
        self.assertFits(pr, 250, 250, 250)
        self.assertSize(pr, (200, 248, 8))

    def test_print_inner_face_down(self):
        pr = geo.to_print(self.s, "side")
        # Plate (inner face) at the bed, ribs up: solid just above z = 0 in the plate, a rib at the top.
        self.assertInside(pr, (100, 124, 0.5))
        self.assertInside(pr, (1.5, 124, 7.5))  # perimeter rib at assembled y = 1.5, z = 124
        self.assertOutside(pr, (100, 124, 7.5))

    def test_plate_and_envelope_probes(self):
        for y, z in ((1, 1), (199, 247), (100, 100), (60, 200)):
            self.assertInside(self.s, (PLATE_X, y, z))
        self.assertOutside(self.s, (-0.5, 100, 100))
        self.assertOutside(self.s, (8.5, 1.5, 100))

    def test_rod_holes_through(self):
        for y, z in RODS:
            for x in (0.5, PLATE_X, 4.5, 7.5):
                self.assertOutside(self.s, (x, y, z))
            r = P.rod_d / 2
            self.assertOutside(self.s, (PLATE_X, y + r - 0.2, z))
            self.assertOutside(self.s, (PLATE_X, y, z + r - 0.2))
            self.assertOutside(self.s, (PLATE_X, y, z - r + 0.2))
            self.assertInside(self.s, (PLATE_X, y, z + r + 0.2))
            self.assertInside(self.s, (PLATE_X, y, z - r - 0.2))
            self.assertInside(self.s, (PLATE_X, y - r - 0.2, z))

    def test_joint_holes_through(self):
        r = P.joint_d / 2
        for y, z in P.panel_joint_holes:
            for x in (0.5, PLATE_X, 4.5):
                self.assertOutside(self.s, (x, y, z))
            self.assertOutside(self.s, (PLATE_X, y + r - 0.2, z))
            self.assertOutside(self.s, (PLATE_X, y, z - r + 0.2))
            self.assertInside(self.s, (PLATE_X, y + r + 0.2, z))
            self.assertInside(self.s, (PLATE_X, y, z + r + 0.2))

    def test_key_sockets_on_inner_face(self):
        # Flat-topped 45 degree socket: mouth radius r0 at the inner face, radius r0 - x at depth x, flat top
        # at side_socket_depth.
        depth = P.key_cone_h + P.side_socket_extra
        self.assertAlmostEqual(P.side_socket_depth, depth)
        r0 = P.key_cone_d / 2 + P.fit_clearance
        for y, z in P.key_cones:
            self.assertOutside(self.s, (0.3, y, z))
            self.assertOutside(self.s, (depth - 0.1, y, z))
            self.assertInside(self.s, (depth + 0.1, y, z))
            self.assertOutside(self.s, (0.1, y + r0 - 0.4, z))
            self.assertInside(self.s, (0.1, y + r0 + 0.3, z))
            self.assertOutside(self.s, (0.1, y, z - r0 + 0.4))
            self.assertInside(self.s, (0.1, y, z - r0 - 0.3))
            for x in (1.5, depth - 0.1):
                rx = r0 - x
                self.assertOutside(self.s, (x, y + rx - 0.3, z))
                self.assertInside(self.s, (x, y + rx + 0.3, z))
                self.assertOutside(self.s, (x, y, z - rx + 0.3))
                self.assertInside(self.s, (x, y, z - rx - 0.3))

    def test_insert_holes_blind_in_bosses(self):
        t, dep = P.side_t, P.side_insert_depth
        hr, br = P.side_insert_d / 2, P.side_boss_d / 2
        self.assertEqual(P.side_insert_pts, tuple(INSERTS))
        for y, z in INSERTS:
            for x in (t - 0.2, t - dep / 2, t - dep + 0.2):
                self.assertOutside(self.s, (x, y, z))
            self.assertInside(self.s, (t - dep - 0.2, y, z))  # blind: solid below the bottom
            self.assertInside(self.s, (0.5, y, z))
            # hole wall and boss wall in the rib zone above the plate
            self.assertOutside(self.s, (RIB_X, y + hr - 0.2, z))
            self.assertInside(self.s, (RIB_X, y + hr + 0.2, z))
            self.assertInside(self.s, (RIB_X, y, z + br - 0.2))
            self.assertOutside(self.s, (RIB_X, y, z + br + 0.3))
            self.assertOutside(self.s, (RIB_X, y - br - 0.3, z))
            self.assertInside(self.s, (t - 0.1, y + br - 0.3, z))

    def test_perimeter_ribs(self):
        w = P.side_rib_w
        self.assertInside(self.s, (RIB_X, w / 2, 100))
        self.assertOutside(self.s, (RIB_X, w + 0.5, 100))
        self.assertInside(self.s, (RIB_X, P.depth - w / 2, 100))
        self.assertOutside(self.s, (RIB_X, P.depth - w - 0.5, 100))
        self.assertInside(self.s, (RIB_X, 100, w / 2))
        self.assertOutside(self.s, (RIB_X, 100, w + 0.5))
        self.assertInside(self.s, (RIB_X, 100, P.side_h - w / 2))
        self.assertOutside(self.s, (RIB_X, 100, P.side_h - w - 0.5))
        # ribs reach the outer face
        self.assertInside(self.s, (P.side_t - 0.1, w / 2, 100))

    def test_cross_ribs(self):
        w = P.side_rib_w
        for z in P.side_rib_zs:
            self.assertInside(self.s, (RIB_X, 100, z))
            self.assertInside(self.s, (RIB_X, 100, z + w / 2 - 0.2))
            self.assertOutside(self.s, (RIB_X, 100, z + w / 2 + 0.3))
            self.assertOutside(self.s, (RIB_X, 100, z - w / 2 - 0.3))
        for y in P.side_rib_ys:
            self.assertInside(self.s, (RIB_X, y, 150))
            self.assertInside(self.s, (RIB_X, y - w / 2 + 0.2, 150))
            self.assertOutside(self.s, (RIB_X, y + w / 2 + 0.3, 150))
            self.assertOutside(self.s, (RIB_X, y - w / 2 - 0.3, 150))
        self.assertEqual(sorted(P.side_rib_ys), [P.depth - y for y in sorted(P.side_rib_ys, reverse=True)])

    def test_charger_square_rib_free(self):
        c = P.charger_size / 2
        cy, cz = P.charger_center
        for y in (cy - c + 1, cy, cy + c - 1):
            for z in (cz - c + 1, cz, cz + c - 1):
                near_boss = any(abs(y - by) < 8 and abs(z - bz) < 8 for by, bz in INSERTS)
                if not near_boss:
                    self.assertOutside(self.s, (RIB_X, y, z))
                    self.assertInside(self.s, (PLATE_X, y, z))

    def test_washer_zones_clear(self):
        r = P.side_washer_clear_r
        for y, z in RODS:
            # plate is solid and rib-free from the hole edge out to the clear radius
            self.assertInside(self.s, (PLATE_X, y + 6, z))
            self.assertOutside(self.s, (RIB_X, y + 6, z))
            self.assertOutside(self.s, (RIB_X, y, z + r - 0.3))
            self.assertOutside(self.s, (RIB_X, y, z - r + 0.3))
        # a rib crossing the first zone: the y = 34 rib is cut for |dz| < sqrt(r^2 - 14^2) and solid beyond
        y = P.side_rib_ys[0]
        dz = math.sqrt(r ** 2 - (y - 20) ** 2)
        self.assertOutside(self.s, (RIB_X, y, 90))
        self.assertOutside(self.s, (RIB_X, y, 90 + dz - 0.4))
        self.assertInside(self.s, (RIB_X, y, 90 + dz + 0.4))
        self.assertInside(self.s, (RIB_X, y, 90 - dz - 0.4))
        # perimeter rib at y = 0..3 is cut where the zone overlaps it and intact outside it
        self.assertOutside(self.s, (RIB_X, 2.6, 90))
        self.assertInside(self.s, (RIB_X, 1.2, 90))
        self.assertInside(self.s, (RIB_X, 1.2, 90 + 40))

    def test_mirror_about_y_mid(self):
        m = snapped(mirror_about_y_mid(self.s))
        v = report(self.s)["volume"]
        shared = geo.interference(snapped(self.s), m)
        self.assertAlmostEqual(shared, v, delta=0.005 * v)


if __name__ == "__main__":
    unittest.main()
