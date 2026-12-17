import unittest
from dataclasses import replace

import bmesh
from mathutils import Matrix

from organizer import assembly, geo, loads
from organizer.params import Params
from tests.helpers import MeshAssertions, report

P = Params()
W = P.module_w


def open_box():
    ob = geo.box(0, 10, 0, 10, 0, 10)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[next(iter(bm.faces))], context="FACES_ONLY")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


class TestAssembly(MeshAssertions, unittest.TestCase):
    """Two-module assembly with one charger plate, built once."""

    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.n = 2
        cls.objs = assembly.assemble(P, modules=cls.n, chargers=1)
        cls.problems = assembly.check(P, cls.objs)
        cls.wall = geo.box(-50, cls.n * W + 50, -10, 0, -300, 300)

    def test_keys(self):
        expected = {"hanger_0", "hanger_1", "shelf_0", "shelf_1", "side_neg_x", "side_pos_x", "charger_0",
                    "tool_0", "tool_1", "tool_2", "tool_3", "rod_0", "rod_1", "rod_2"}
        self.assertEqual(set(self.objs), expected)

    def test_check_clean(self):
        self.assertEqual(self.problems, [])

    def test_placement(self):
        for i in range(self.n):
            lo, hi = report(self.objs[f"hanger_{i}"])["bbox"]
            self.assertAlmostEqual(lo.x, i * W, delta=1e-3)
            self.assertAlmostEqual(hi.x, (i + 1) * W + P.key_cone_h, delta=1e-3)
            self.assertAlmostEqual(lo.z, 0, delta=1e-3)
            lo, hi = report(self.objs[f"shelf_{i}"])["bbox"]
            self.assertAlmostEqual(lo.x, i * W, delta=1e-3)
            self.assertAlmostEqual(lo.z, P.hanger_h, delta=1e-3)
            self.assertAlmostEqual(hi.z, P.unit_h, delta=1e-3)
        lo, hi = report(self.objs["side_neg_x"])["bbox"]
        self.assertAlmostEqual(lo.x, -P.side_t, delta=1e-3)
        self.assertAlmostEqual(hi.x, 0, delta=1e-3)
        lo, hi = report(self.objs["side_pos_x"])["bbox"]
        self.assertAlmostEqual(lo.x, self.n * W, delta=1e-3)
        self.assertAlmostEqual(hi.x, self.n * W + P.side_t, delta=1e-3)

    def test_charger_on_right_panel_outer_face(self):
        lo, hi = report(self.objs["charger_0"])["bbox"]
        self.assertAlmostEqual(lo.x, self.n * W + P.side_t, delta=1e-3)
        self.assertAlmostEqual((lo.y + hi.y) / 2, P.charger_center[0], delta=1e-3)
        self.assertAlmostEqual((lo.z + hi.z) / 2, P.charger_center[1], delta=1e-3)
        for y, z in P.side_insert_pts:  # boss foot on the panel boss
            self.assertInside(self.objs["charger_0"], (self.n * W + P.side_t + 0.3, y + 5, z))
            self.assertInside(self.objs["side_pos_x"], (self.n * W + P.side_t - 0.3, y + 5, z))

    def test_tool_bears_on_each_strip(self):
        bearing = (P.tool_body_w - P.slot_w) / 2
        self.assertGreaterEqual(bearing, 10)
        for j in range(self.n * P.bays_per_module):
            tool, module = self.objs[f"tool_{j}"], self.objs[f"hanger_{j // P.bays_per_module}"]
            cx = (j + 0.5) * P.bay_pitch
            for side in (-1, 1):
                edge = cx + side * P.slot_w / 2
                x = edge + side * 9.9  # just under 10 mm out from the slot edge, over the strip
                self.assertInside(tool, (x, 150, P.floor_t + 0.3))
                self.assertInside(module, (x, 150, P.floor_t - 0.3))
                self.assertInside(tool, (edge - side * 0.5, 150, P.floor_t + 0.3))  # the body spans the slot
                self.assertOutside(module, (edge - side * 0.5, 150, P.floor_t - 0.3))  # slot is open there

    def test_tool_clearances(self):
        rods = [self.objs[f"rod_{k}"] for k in range(len(P.installed_rods))]
        n_tools = self.n * P.bays_per_module
        for j in range(n_tools):
            tool = self.objs[f"tool_{j}"]
            others = [self.objs[f"hanger_{j // P.bays_per_module}"], self.wall] + rods
            if j + 1 < n_tools:
                others.append(self.objs[f"tool_{j + 1}"])
            for other in others:
                self.assertLess(geo.interference(tool, other), 1.0, f"tool_{j} vs {other.name}")

    def test_rods_pass_through(self):
        x0 = -P.side_t - P.rod_dummy_overhang
        x1 = self.n * W + P.side_t + P.rod_dummy_overhang
        parts = [self.objs[k] for k in self.objs if k.split("_")[0] in ("hanger", "shelf", "side")]
        for k, (y, z) in enumerate(P.installed_rods):
            rod = self.objs[f"rod_{k}"]
            lo, hi = report(rod)["bbox"]
            self.assertAlmostEqual((lo.y + hi.y) / 2, y, delta=1e-3)
            self.assertAlmostEqual((lo.z + hi.z) / 2, z, delta=1e-3)
            self.assertAlmostEqual(lo.x, x0, delta=1e-3)
            self.assertAlmostEqual(hi.x, x1, delta=1e-3)
            self.assertAlmostEqual(hi.y - lo.y, P.rod_dummy_d, delta=1e-3)
            for part in parts:
                self.assertLess(geo.interference(rod, part), 1.0, f"{rod.name} vs {part.name}")
        # every rod hole, installed or not, runs through every module end wall and both panels
        for y in P.rod_ys:
            for z in (P.rod_z_hanger, P.rod_z_shelf):
                tier = "hanger" if z < P.hanger_h else "shelf"
                for i in range(self.n):
                    self.assertOutside(self.objs[f"{tier}_{i}"], (i * W + P.wall_t / 2, y, z))
                    self.assertOutside(self.objs[f"{tier}_{i}"], ((i + 1) * W - P.wall_t / 2, y, z))
                self.assertOutside(self.objs["side_neg_x"], (-P.side_plate_t / 2, y, z))
                self.assertOutside(self.objs["side_pos_x"], (self.n * W + P.side_plate_t / 2, y, z))

    def test_right_panel_sockets_take_module_cones(self):
        x = self.n * W
        side = self.objs["side_pos_x"]
        for y, z in P.key_cones:
            tier = "hanger" if z < P.hanger_h else "shelf"
            module = self.objs[f"{tier}_{self.n - 1}"]
            self.assertInside(module, (x + 1.0, y, z))  # cone
            self.assertOutside(side, (x + 1.0, y, z))  # socket
            self.assertInside(side, (x + P.side_socket_depth + 0.2, y, z))
            self.assertLess(geo.interference(side, module), 1.0)

    def test_open_mesh_reported(self):
        objs = dict(self.objs)
        objs["shelf_1"] = open_box()
        problems = assembly.check(P, objs)
        geo.delete(objs["shelf_1"])
        self.assertTrue(any("shelf_1" in s and "closed" in s for s in problems), problems)

    def test_two_shell_part_reported(self):
        part = geo.copy(self.objs["charger_0"])
        cube = geo.box(-100, -90, 0, 10, 0, 10)
        bm = bmesh.new()
        bm.from_mesh(part.data)
        bm.from_mesh(cube.data)
        bm.to_mesh(part.data)
        bm.free()
        geo.delete(cube)
        problems = assembly.part_problems(P, "charger_0", part, "charger")
        geo.delete(part)
        self.assertTrue(any(s.startswith("charger_0: not one closed solid") and "2 shells" in s for s in problems),
                        problems)

    def test_overhangs_within_rule(self):
        """Every downward-facing surface steeper than the limit is a small round hole or a short flat bridge."""
        expected = {
            "hanger_0": {("round hole", P.joint_d)},
            "shelf_0": {("round hole", P.joint_d)},
            "charger_0": {("bridge", P.tslot_channel_w), ("bridge", P.charger_cbore_d)},
            "side_pos_x": {("bridge", P.key_cone_d + 2 * P.fit_clearance - 2 * P.side_socket_depth)},
            "side_neg_x": {("bridge", P.key_cone_d + 2 * P.fit_clearance - 2 * P.side_socket_depth)},
        }
        for name, features in expected.items():
            regions = assembly.overhang_regions(P, self.objs[name], assembly.kind(name))
            got = {(r["feature"], round(r["size"], 1)) for r in regions}
            self.assertEqual(got, {(f, round(v, 1)) for f, v in features}, name)
            self.assertTrue(all(r["allowed"] for r in regions), name)

    def test_unsupported_ceiling_reported(self):
        # Shelf print orientation puts assembled +Y up. A 30 x 30 mm pocket open at y = 0 (the bed) has a flat
        # ceiling at y = 10 with nothing under it.
        part = geo.cut(geo.box(0, 40, 0, 20, 0, 40), geo.box(5, 35, -1, 10, 5, 35))
        problems = assembly.part_problems(P, "shelf_1", part, "shelf")
        geo.delete(part)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("shelf_1: unsupported overhang: flat ceiling spanning 30.0 mm"),
                        problems)

    def test_asymmetric_panel_reported(self):
        objs = dict(self.objs)
        objs["side_pos_x"] = geo.box(self.n * W, self.n * W + P.side_t, 0, P.depth - 10, 0, P.side_h)
        problems = assembly.check(P, objs)
        geo.delete(objs["side_pos_x"])
        self.assertTrue(any("side_pos_x" in s and "mirror" in s for s in problems), problems)

    def _check_with(self, replaced, p=P):
        """check() on the assembly with some objects replaced; the replacements are deleted afterwards."""
        objs = dict(self.objs)
        objs.update(replaced)
        try:
            return assembly.check(p, objs)
        finally:
            for ob in replaced.values():
                geo.delete(ob)

    def _moved(self, name, offset):
        return {name: geo.transform(geo.copy(self.objs[name]), Matrix.Translation(offset))}

    def test_module_shifted_up_reported(self):
        problems = self._check_with(self._moved("hanger_1", (0, 0, 2)))
        self.assertTrue(any(s.startswith("hanger_1 and shelf_1 overlap") for s in problems), problems)

    def test_module_shifted_sideways_reported(self):
        # 2 mm toward the front: hanger_0's key cones hit hanger_1's socket walls, and the back hanger rod
        # leaves the 0.53 mm radial clearance of hanger_1's teardrop holes.
        problems = self._check_with(self._moved("hanger_1", (0, 2, 0)))
        self.assertTrue(any(s.startswith("hanger_0 and hanger_1 overlap") for s in problems), problems)
        self.assertTrue(any(s.startswith("hanger_1 and rod_0 overlap") for s in problems), problems)

    def test_tall_tool_reported(self):
        p = replace(P, tool_body_h=90)
        problems = self._check_with(assembly.place_tools(p, self.n), p)
        self.assertIn("params: tool body is less than 3 mm below the hanger rod", problems)
        self.assertTrue(any(s.startswith("tool_0 and rod_0 overlap") for s in problems), problems)

    def test_narrow_tool_bearing_reported(self):
        p = replace(P, tool_body_w=55)  # (55 - 40) / 2 = 7.5 mm on each strip
        problems = self._check_with(assembly.place_tools(p, self.n), p)
        for j in range(self.n * P.bays_per_module):
            self.assertIn(f"tool_{j}: bears 7.5 mm on a floor strip, below 10 mm", problems)

    def test_tool_shifted_sideways_bearing_reported(self):
        problems = self._check_with(self._moved("tool_1", (5, 0, 0)))  # 17.5 mm on one strip, 7.5 on the other
        self.assertIn("tool_1: bears 7.5 mm on a floor strip, below 10 mm", problems)
        self.assertFalse(any(s.startswith("tool_0:") or s.startswith("tool_2:") for s in problems), problems)

    def test_tool_sunk_into_floor_reported(self):
        problems = self._check_with(self._moved("tool_2", (0, 0, -3)))
        self.assertTrue(any(s.startswith("hanger_1 and tool_2 overlap") for s in problems), problems)

    def test_part_inside_another_reported(self):
        block = geo.box(50, 60, 1, 4, 30, 40)  # wholly inside hanger_0's back wall: no surfaces cross
        problems = self._check_with({"block": block})
        self.assertTrue(any(s.startswith("hanger_0 and block overlap by 300.0") or
                            s.startswith("hanger_0 and block overlap by 299.") for s in problems), problems)

    def test_print_size_limit_reported(self):
        p = replace(P, max_xy=200)
        problems = assembly.check(p, self.objs)
        self.assertIn("hanger_0: print size 202.0 x 105.0 x 200.0 mm exceeds 200 x 200 x 250 mm", problems)

    def test_safety_factor_limits_reported(self):
        sf = loads.safety_factors(P)
        p = replace(P, yield_mpa=45 * 4.5 / sf["floor_strip"], interlayer_mpa=20 * 9.5 / sf["back_wall"])
        problems = assembly.check(p, self.objs)
        self.assertIn("safety factor floor_strip = 4.5, below 5", problems)
        self.assertIn("safety factor back_wall = 9.5, below 10", problems)


class TestAssemblyWidths(unittest.TestCase):
    def test_one_module_clean(self):
        geo.reset_scene()
        objs = assembly.assemble(P, modules=1, chargers=1)
        self.assertEqual(len([k for k in objs if k.startswith("tool_")]), 2)
        self.assertEqual(assembly.check(P, objs), [])

    def test_four_modules_two_chargers_clean(self):
        geo.reset_scene()
        objs = assembly.assemble(P, modules=4, chargers=2)
        self.assertEqual(len([k for k in objs if k.startswith("tool_")]), 8)
        lo, hi = report(objs["charger_1"])["bbox"]
        self.assertAlmostEqual(hi.x, -P.side_t, delta=1e-3)
        self.assertEqual(assembly.check(P, objs), [])


if __name__ == "__main__":
    unittest.main()
