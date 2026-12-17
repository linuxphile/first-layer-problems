import glob
import os
import tempfile
import unittest
from unittest import mock

import bmesh
import bpy

import build as build_mod
from lamp import geo, parts
from lamp.params import Params

PAIRS = ("stem/base", "stem/cradle", "bottom_plate/base", "puck_dummy/base", "puck_dummy/stem",
         "switch_dummy/base", "switch_dummy/bottom_plate")


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        geo.reset_scene()

    def test_no_interference(self):
        inter = build_mod.assemble_and_check(Params())["interference"]
        for pair in PAIRS:
            self.assertLess(inter[pair], 1.0, pair)

    def test_fit_gaps(self):
        p = Params()
        sw_lo, _ = geo.mesh_report(parts.make_switch_dummy(p))["bbox"]
        self.assertAlmostEqual(sw_lo.z - p.pad_top, 0.3, delta=0.01)
        _, puck_hi = geo.mesh_report(parts.make_puck_dummy(p))["bbox"]
        self.assertLessEqual(puck_hi.z, p.deck_top)

    def test_param_variants(self):
        for d in (59.0, 62.0):
            geo.reset_scene()
            res = build_mod.assemble_and_check(Params(puck_d=d))
            for name in ("base", "stem", "cradle", "bottom_plate"):
                self.assertTrue(res["parts"][name]["manifold"], f"{name} puck_d={d}")
            self.assertLess(res["interference"]["puck_dummy/base"], 1.0)


class ExportTests(unittest.TestCase):
    def setUp(self):
        geo.reset_scene()

    def test_export_roundtrip(self):
        want = {"base": (136, 136, 34), "stem": (70, 70, 200), "cradle": (120, 70, 61),
                "bottom_plate": (136, 136, 20.8)}
        with tempfile.TemporaryDirectory() as tmp:
            build_mod.build(Params(), tmp, render=False)
            self.assertTrue(os.path.exists(os.path.join(tmp, "headphone_lamp.blend")))
            for name, dims in want.items():
                path = os.path.join(tmp, f"{name}.stl")
                self.assertTrue(os.path.exists(path), path)
                geo.reset_scene()
                bpy.ops.wm.stl_import(filepath=path)
                ob = bpy.context.scene.objects[0]
                bm = bmesh.new()
                bm.from_mesh(ob.data)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
                bm.to_mesh(ob.data)
                bm.free()
                r = geo.mesh_report(ob)
                self.assertTrue(r["manifold"], name)
                lo, hi = r["bbox"]
                self.assertAlmostEqual(lo.z, 0, delta=0.01)
                for got, w in zip(hi - lo, dims):
                    self.assertAlmostEqual(got, w, delta=0.05, msg=name)
                self.assertLessEqual(max(hi.x - lo.x, hi.y - lo.y), 256)
                self.assertLessEqual(hi.z - lo.z, 236)

    def test_nonmanifold_aborts(self):
        def open_stem(p):
            ob = geo.cyl(p.stem_od, p.stem_z0, p.stem_z1)
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[max(bm.faces, key=lambda f: f.calc_area())], context="FACES")
            bm.to_mesh(ob.data)
            bm.free()
            ob.name = "stem"
            return ob

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(parts, "make_stem", open_stem):
            with self.assertRaises(RuntimeError):
                build_mod.build(Params(), tmp, render=False)
            self.assertEqual(glob.glob(os.path.join(tmp, "*.stl")), [])
