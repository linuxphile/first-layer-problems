import json
import os
import shutil
import struct
import subprocess
import tempfile
import unittest

import bpy

from organizer import geo
from tests.helpers import MeshAssertions, report

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STLS = ("hanger_2bay", "shelf_2bay", "side_panel", "charger_plate", "fit_test_slice")
OUTPUTS = [f"{n}.stl" for n in STLS] + ["tool_organizer.blend", "preview.png", "preview_section.png", "result.json"]


def read_stl(path):
    """Mesh object from a binary STL, vertices welded on identical coordinates. (Blender's importer prints a
    timer line to stdout.)"""
    with open(path, "rb") as f:
        data = f.read()
    (count,) = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + 50 * count, "not a binary STL"
    index, verts, faces = {}, [], []
    for t in range(count):
        vals = struct.unpack_from("<12f", data, 84 + 50 * t)
        face = []
        for k in range(3):
            co = vals[3 + 3 * k: 6 + 3 * k]
            if co not in index:
                index[co] = len(verts)
                verts.append(co)
            face.append(index[co])
        faces.append(face)
    me = bpy.data.meshes.new(os.path.basename(path))
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def run_build(out_dir, *args, env=None):
    cmd = [bpy.app.binary_path, "--background", "--factory-startup", "--python", os.path.join(ROOT, "build.py"),
           "--", out_dir, *args]
    return subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=900)


class TestBuild(MeshAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="organizer_build_")
        cls.proc = run_build(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def test_exit_zero(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])

    def test_outputs_written(self):
        for f in OUTPUTS:
            path = os.path.join(self.out, f)
            self.assertTrue(os.path.isfile(path), f"missing {f}")
            self.assertGreater(os.path.getsize(path), 0, f"empty {f}")

    def test_stls_closed_on_bed_and_fit(self):
        geo.reset_scene()
        for n in STLS:
            ob = read_stl(os.path.join(self.out, f"{n}.stl"))
            r = report(ob)
            self.assertTrue(r["manifold"], n)
            self.assertEqual(r["boundary_edges"], 0, n)
            self.assertGreater(r["volume"], 0, n)
            self.assertFits(ob, 250, 250, 250)
            geo.delete(ob)

    def test_result_json(self):
        with open(os.path.join(self.out, "result.json")) as f:
            res = json.load(f)
        self.assertEqual(set(res["safety_factors"]), {"floor_strip", "top_shelf", "back_wall"})
        for n in STLS:
            part = res["parts"][n]
            self.assertEqual(len(part["print_size"]), 3)
            self.assertTrue(all(0 < s <= 250 for s in part["print_size"]), part)
            self.assertGreater(part["volume_cm3"], 0)


class TestBuildFailure(unittest.TestCase):
    def assert_fails_clean(self, hook):
        out = tempfile.mkdtemp(prefix="organizer_fail_")
        try:
            stale = OUTPUTS + ["old_part.stl", "tool_organizer.3mf"]
            for name in stale + ["notes.txt"]:
                with open(os.path.join(out, name), "w") as f:
                    f.write("stale")
            proc = run_build(out, "--modules", "1", env=dict(os.environ, ORGANIZER_FORCE_FAIL=hook))
            self.assertNotEqual(proc.returncode, 0)
            left = os.listdir(out)
            self.assertFalse([f for f in left if f in stale or f.endswith((".stl", ".3mf"))], left)
            self.assertNotIn("result.json", left)
            self.assertNotIn("preview.png", left)
            self.assertIn("notes.txt", left)  # files that are not build outputs stay
            return proc
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def test_failed_check_writes_no_stl(self):
        proc = self.assert_fails_clean("1")
        self.assertIn("forced failure", proc.stdout)

    def test_unexpected_exception_writes_no_stl(self):
        proc = self.assert_fails_clean("keyerror")
        self.assertIn("KeyError", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
