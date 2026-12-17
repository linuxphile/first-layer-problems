import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

from organizer import drawings
from organizer.params import Params

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ["front_elevation", "side_section", "hanger_2bay", "shelf_2bay", "side_panel", "charger_plate"]
PT = r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)"


def points(lines, cmd):
    """All (x, y) points on lines that start with the command word."""
    out = []
    for ln in lines:
        if ln.split(" ", 1)[0] == cmd:
            out += [(float(a), float(b)) for a, b in re.findall(PT, ln)]
    return out


def dims(lines):
    """(|dx|, |dy|) of every dimlinear."""
    out = []
    for ln in lines:
        if ln.startswith("dimlinear "):
            m = re.findall(PT, ln)
            (x0, y0), (x1, y1) = [(float(a), float(b)) for a, b in m[:2]]
            out.append((abs(x1 - x0), abs(y1 - y0)))
    return out


def circles(lines):
    out = []
    for ln in lines:
        m = re.match(rf"circle {PT} d (\S+)$", ln)
        if m:
            out.append((float(m[1]), float(m[2]), float(m[3])))
    return out


class TestDrawings(unittest.TestCase):
    def setUp(self):
        self.p = Params()
        self.s = drawings.sheets(self.p)

    def test_all_sheets_present_and_nonempty(self):
        self.assertEqual(sorted(self.s), sorted(NAMES))
        for n in NAMES:
            self.assertGreater(len(self.s[n]), 10, n)
            self.assertTrue(any("units: mm" in ln and ln.startswith("text ") and n in ln for ln in self.s[n]), n)

    def test_front_elevation(self):
        p, ln = self.p, self.s["front_elevation"]
        rects = [r for r in ln if r.startswith("rectang ")]
        w = p.module_w * 2 + 2 * p.side_t
        self.assertEqual(w, 416)
        # side panels at both ends and a hanger and a shelf rectangle per module
        self.assertIn(f"rectang 0,0 {p.side_t},{p.side_h}", rects)
        self.assertIn(f"rectang {w - p.side_t},0 {w},{p.side_h}", rects)
        for i in range(2):
            x0 = p.side_t + i * p.module_w
            self.assertIn(f"rectang {x0},0 {x0 + p.module_w},{p.hanger_h}", rects)
            self.assertIn(f"rectang {x0},{p.hanger_h} {x0 + p.module_w},{p.unit_h}", rects)
        self.assertIn((416, 0), dims(ln))

    def test_hanger_2bay(self):
        p, ln = self.p, self.s["hanger_2bay"]
        xs = {x for x, _ in points(ln, "line")}
        for x in (30, 70, 130, 170):
            self.assertIn(x, xs)
        d = dims(ln)
        self.assertIn((p.slot_w, 0), d)
        self.assertIn((p.bay_pitch, 0), d)
        self.assertIn((0, p.hanger_h), d)
        self.assertIn((0, p.floor_t), d)

    def test_slot_w_changes_coordinates(self):
        ln = drawings.sheets(replace(self.p, slot_w=44))["hanger_2bay"]
        xs = {x for x, _ in points(ln, "line")}
        for x in (28, 72, 128, 172):
            self.assertIn(x, xs)
        self.assertNotIn(30, xs)

    def test_side_panel_rods(self):
        p, ln = self.p, self.s["side_panel"]
        rods = {(y, z) for y, z, d in circles(ln) if d == p.rod_d}
        self.assertEqual(rods, {(y, z) for y in p.rod_ys for z in (p.rod_z_hanger, p.rod_z_shelf)})
        d = dims(ln)
        self.assertIn((p.depth, 0), d)
        self.assertIn((0, p.side_h), d)

    def test_charger_and_shelf_features(self):
        p = self.p
        ch = self.s["charger_plate"]
        self.assertIn((p.charger_pattern, 0), dims(ch))
        self.assertIn((0, p.tslot_pitch), dims(ch))
        sh = self.s["shelf_2bay"]
        self.assertIn((p.wall_slot_pitch, 0), dims(sh))
        self.assertIn((0, p.shelf_h), dims(sh))

    def test_side_section_tool_matches_assembly_layout(self):
        p, ln = self.p, self.s["side_section"]
        rects = [r for r in ln if r.startswith("rectang ")]
        for part, (y0, y1, z0, z1) in p.tool_yz.items():
            self.assertIn(f"rectang {drawings.pt(y0, z0)} {drawings.pt(y1, z1)}", rects, part)
        self.assertEqual(p.tool_yz["battery"][2:], (-180, -120))

    def test_labels_follow_params(self):
        p = replace(self.p, key_cone_d=12, joint_d=6, rod_d=9.5)
        sh = drawings.sheets(p)
        for name in ("hanger_2bay", "shelf_2bay"):
            text = " ".join(ln for ln in sh[name] if ln.startswith("text "))
            self.assertIn("key cones d12", text, name)
            self.assertIn("joint holes d6", text, name)
            self.assertIn("rod holes d9.5", text, name)
            self.assertNotIn("d10", text, name)
            self.assertNotIn("M5", text, name)

    def test_side_panel_insert_positions_dimensioned(self):
        p, d = self.p, dims(self.s["side_panel"])
        y0, z0 = p.side_insert_pts[0]
        self.assertIn((y0, 0), d)
        self.assertIn((0, z0), d)

    def test_charger_pattern_dimension_clear_of_notes(self):
        p, ln = self.p, self.s["charger_plate"]
        cy, cz = p.charger_center
        z1 = cz + p.charger_size / 2
        dim_y = [float(re.findall(PT, d)[2][1]) for d in ln if d.startswith("dimlinear ")
                 and abs(abs(float(re.findall(PT, d)[1][0]) - float(re.findall(PT, d)[0][0])) - p.charger_pattern) < 1e-9
                 and float(re.findall(PT, d)[2][1]) > z1]
        self.assertEqual(len(dim_y), 1)
        notes = [float(m[2]) for t in ln if t.startswith("text ") for m in [re.match(rf"text {PT}", t)]]
        above = [y for y in notes if y > dim_y[0]]
        # dimension text is 2.5 x dimscale 1.5 = 3.75 high, set just above the line
        self.assertGreaterEqual(min(above) - dim_y[0], 8, (dim_y, sorted(notes)))

    def test_front_elevation_states_handedness(self):
        self.assertTrue(any("+X = viewer's left" in t for t in self.s["front_elevation"] if t.startswith("text ")))

    @unittest.skipUnless(shutil.which("cadcraft-cli") or os.path.exists(os.path.expanduser("~/.local/bin/cadcraft-cli")),
                         "cadcraft-cli not installed")
    def test_runner_end_to_end(self):
        with tempfile.TemporaryDirectory() as out:
            r = subprocess.run([sys.executable, os.path.join(ROOT, "drawings.py"), out],
                               capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(r.returncode, 0, r.stderr)
            cli = shutil.which("cadcraft-cli") or os.path.expanduser("~/.local/bin/cadcraft-cli")
            for n in NAMES:
                for ext in ("scr", "dxf", "pdf"):
                    self.assertTrue(os.path.getsize(os.path.join(out, f"{n}.{ext}")) > 0, f"{n}.{ext}")
                info = subprocess.run([cli, "info", os.path.join(out, f"{n}.dxf")], capture_output=True, text=True)
                self.assertGreater(eval_count(info.stdout), 0, n)


def eval_count(text):
    import json
    return json.loads(text)["entityCount"]


if __name__ == "__main__":
    unittest.main()
