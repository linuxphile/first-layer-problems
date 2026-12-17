"""Build the tool organizer: assemble and check every part, then export STL, .blend, 3MF and preview images.

    /Applications/Blender.app/Contents/MacOS/Blender --background --python build.py -- [OUT_DIR] [--modules N]

Every earlier build output in OUT_DIR (STL, 3MF, result.json, previews, .blend) is removed first, before anything
can fail. Nothing is written to OUT_DIR unless every check passes: outputs go to a temporary directory and are
moved into place at the end, so any failure leaves OUT_DIR without build outputs. Any failure exits with status 1. Test hooks: ORGANIZER_FORCE_FAIL=1 adds a failing check; ORGANIZER_FORCE_FAIL=keyerror
raises a KeyError after assembly.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from organizer import assembly, geo, loads, parts  # noqa: E402
from organizer.params import Params  # noqa: E402

BAMBU_STUDIO = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
COLORS = {"hanger": (0.16, 0.17, 0.19, 1), "shelf": (0.30, 0.32, 0.36, 1), "side": (0.78, 0.79, 0.80, 1),
          "charger": (0.20, 0.45, 0.70, 1), "tool": (0.93, 0.75, 0.10, 1), "rod": (0.70, 0.70, 0.72, 1)}
PREVIEW_TOOLS = (0, 2)  # bays shown loaded in preview.png
SECTION_X = 50  # section plane through the first bay
SECTION_SLICE = 10  # thickness of the slice behind the section plane shown in preview_section.png
OUTPUT_FILES = ("result.json", "preview.png", "preview_section.png", "tool_organizer.blend", "tool_organizer.blend1")


def stl_parts(p: Params):
    """Output name -> (assembly key, print kind) for each printed part."""
    bays = p.bays_per_module
    return {f"hanger_{bays}bay": ("hanger_0", "hanger"), f"shelf_{bays}bay": ("shelf_0", "shelf"),
            "side_panel": ("side_pos_x", "side"), "charger_plate": ("charger_0", "charger"),
            "fit_test_slice": ("fit_test_slice", "hanger")}


def _remove_outputs(out_dir):
    """Remove every file a build writes from out_dir: STL and 3MF files, OUTPUT_FILES. Other files stay."""
    paths = glob.glob(os.path.join(out_dir, "*.stl")) + glob.glob(os.path.join(out_dir, "*.3mf"))
    for path in paths + [os.path.join(out_dir, n) for n in OUTPUT_FILES]:
        if os.path.isfile(path):
            os.remove(path)


def _export_stl(ob, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0)


def _material(name, rgba):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba
    return m


def _camera(location, target, ortho_scale=None, lens=50):
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 10000
    cam.data.lens = lens
    if ortho_scale:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho_scale
    bpy.context.scene.camera = cam
    return cam


def _render(path, visible, resolution):
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = resolution
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in visible
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    bpy.ops.render.render(write_still=True)


def render_previews(p: Params, objs, modules, out_dir):
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = False
    world.color = (0.92, 0.92, 0.92)
    for name, ob in objs.items():
        ob.data.materials.clear()
        ob.data.materials.append(_material(name.split("_")[0], COLORS[name.split("_")[0]]))

    # Three-quarter view from the front right, above the top shelf.
    width = modules * p.module_w
    low = -p.tool_batt_drop - p.tool_batt_h
    centre = Vector((width / 2, p.depth / 2, (low + p.side_h) / 2))
    cam = _camera(centre + Vector((0.55, 1.0, 0.45)).normalized() * 2.9 * (width + 2 * p.side_t), centre)
    shown = [o for n, o in objs.items() if not n.startswith("tool_")]
    shown += [objs[f"tool_{j}"] for j in PREVIEW_TOOLS if f"tool_{j}" in objs]
    _render(os.path.join(out_dir, "preview.png"), shown, (1600, 1200))
    bpy.data.objects.remove(cam)

    # Section at x = SECTION_X through the first bay, viewed from +x: a SECTION_SLICE slice just below the
    # plane, so only the cut profiles show. The wall is on the left, the front on the right.
    keep = geo.box(SECTION_X - SECTION_SLICE, SECTION_X, -1, p.depth + 1, low - 1, p.side_h + 1)
    cut = []
    for name in ["hanger_0", "shelf_0", "tool_0"] + [n for n in objs if n.startswith("rod_")]:
        c = geo._boolean(geo.copy(objs[name]), geo.copy(keep), "INTERSECT")
        c.data.materials.clear()
        c.data.materials.append(_material(name.split("_")[0], COLORS[name.split("_")[0]]))
        cut.append(c)
    geo.delete(keep)
    zc = (low + p.side_h) / 2
    cam = _camera((SECTION_X + 1000, p.depth / 2, zc), (0, p.depth / 2, zc),
                  ortho_scale=1.1 * (p.side_h - low))
    _render(os.path.join(out_dir, "preview_section.png"), cut, (1200, 1600))
    bpy.data.objects.remove(cam)
    for c in cut:
        geo.delete(c)
    for o in scene.objects:
        o.hide_render = False


def export_3mf(stl_paths, target):
    """Bundle STLs into one 3MF project with Bambu Studio's command line. Returns the path, or None."""
    if not os.path.exists(BAMBU_STUDIO):
        return None
    cmd = [BAMBU_STUDIO, "--export-3mf", target] + stl_paths
    try:
        subprocess.run(cmd, capture_output=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return target if os.path.exists(target) else None


def build(p: Params, out_dir: str, modules: int = 2) -> dict:
    """Assemble, check and export. Removes every earlier build output from out_dir first, so a failure at any later
    point leaves none. Raises RuntimeError when a check fails."""
    out_dir = os.path.abspath(out_dir)  # Bambu Studio fails on relative paths
    _remove_outputs(out_dir)
    geo.reset_scene()
    try:
        objs = assembly.assemble(p, modules=modules, chargers=1)
        if os.environ.get("ORGANIZER_FORCE_FAIL") == "keyerror":
            raise KeyError("forced KeyError (ORGANIZER_FORCE_FAIL=keyerror)")
        problems = assembly.check(p, objs)
        fit_slice = parts.make_fit_test_slice(p)
        fit_slice.name = "fit_test_slice"
        problems += assembly.part_problems(p, "fit_test_slice", fit_slice, "hanger")
    except (RuntimeError, ValueError) as exc:
        problems = [f"geometry: {exc}"]
    if os.environ.get("ORGANIZER_FORCE_FAIL") == "1":
        problems.append("forced failure (ORGANIZER_FORCE_FAIL=1)")
    if problems:
        raise RuntimeError("build checks failed:\n  " + "\n  ".join(problems))

    tmp = tempfile.mkdtemp(prefix="tool_organizer_")
    try:
        result = {"modules": modules, "safety_factors": loads.safety_factors(p),
                  "rod_tension_n": loads.rod_tension(p, modules), "parts": {}}
        stl_paths = []
        for out_name, (key, k) in stl_parts(p).items():
            flat = geo.to_print(fit_slice if key == "fit_test_slice" else objs[key], k)
            r = geo.mesh_report(flat)
            lo, hi = r["bbox"]
            result["parts"][out_name] = {"print_size": [round(hi[i] - lo[i], 3) for i in range(3)],
                                         "volume_cm3": round(r["volume"] / 1000, 2)}
            path = os.path.join(tmp, f"{out_name}.stl")
            _export_stl(flat, path)
            geo.delete(flat)
            stl_paths.append(path)
        geo.delete(fit_slice)

        render_previews(p, objs, modules, tmp)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(tmp, "tool_organizer.blend"), check_existing=False,
                                    copy=True)
        assembly_parts = [s for s in stl_paths if not s.endswith("fit_test_slice.stl")]
        three_mf = export_3mf(assembly_parts, os.path.join(tmp, "tool_organizer.3mf"))
        result["three_mf"] = bool(three_mf)
        with open(os.path.join(tmp, "result.json"), "w") as f:
            json.dump(result, f, indent=2)

        os.makedirs(out_dir, exist_ok=True)
        files = []
        try:
            for name in sorted(os.listdir(tmp)):
                target = os.path.join(out_dir, name)
                shutil.move(os.path.join(tmp, name), target)
                files.append(target)
        except BaseException:
            for target in files:  # a move that fails part way leaves no partial set
                os.remove(target)
            raise
        result["files"] = files
        return result
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="build.py")
    ap.add_argument("out_dir", nargs="?", default=os.path.join(ROOT, "out"))
    ap.add_argument("--modules", type=int, default=2)
    args = ap.parse_args(argv)
    p = Params()
    try:
        res = build(p, args.out_dir, modules=args.modules)
    except RuntimeError as exc:
        print(f"BUILD FAILED: {exc}")
        sys.exit(1)
    print("\npart              print size (mm)         volume (cm^3)")
    for n, r in res["parts"].items():
        sx, sy, sz = r["print_size"]
        print(f"{n:<17} {sx:6.1f} x {sy:6.1f} x {sz:6.1f}   {r['volume_cm3']:8.1f}")
    print("\nsafety factors:")
    for k, v in res["safety_factors"].items():
        print(f"  {k:<12} {v:7.1f}")
    if not res["three_mf"]:
        print("\n3MF not written: Bambu Studio was not found or its export failed. Import the STLs by hand.")
    print("\nwrote:")
    for f in res["files"]:
        print(f"  {f}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:  # Blender exits 0 after an uncaught script error; make any error fail the build
        traceback.print_exc()
        sys.exit(1)
