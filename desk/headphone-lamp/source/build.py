"""Build the headphone stand lamp: check every part, then export STL, .blend and preview images.

    /Applications/Blender.app/Contents/MacOS/Blender --background --python build.py [-- OUT_DIR]
"""
import math
import os
import subprocess
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from lamp import geo, parts  # noqa: E402
from lamp.params import Params  # noqa: E402

BAMBU_STUDIO = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PART_NAMES = ("base", "stem", "cradle", "bottom_plate")
PAIRS = (("stem", "base"), ("stem", "cradle"), ("bottom_plate", "base"), ("puck_dummy", "base"),
         ("puck_dummy", "stem"), ("switch_dummy", "base"), ("switch_dummy", "bottom_plate"),
         ("cradle", "base"), ("bottom_plate", "stem"))
COLORS = {"base": (0.10, 0.11, 0.13, 1), "bottom_plate": (0.30, 0.32, 0.36, 1), "cradle": (0.10, 0.11, 0.13, 1),
          "stem": (0.97, 0.95, 0.88, 1), "puck_dummy": (0.91, 0.64, 0.09, 1), "switch_dummy": (0.75, 0.22, 0.17, 1)}


def to_print_orientation(ob, name):
    """Copy of the part as it sits on the print bed: base inverted (deck down), all on z = 0."""
    c = geo.copy(ob)
    if name == "base":
        geo.transform(c, Matrix.Rotation(math.pi, 4, "X"))
    lo, _ = geo.mesh_report(c)["bbox"]
    geo.transform(c, Matrix.Translation((0, 0, -lo.z)))
    return c


def assemble_and_check(p: Params) -> dict:
    """Make every part and dummy, and measure them. Raises RuntimeError on any failed check."""
    objs = {
        "base": parts.make_base(p), "stem": parts.make_stem(p), "cradle": parts.make_cradle(p),
        "bottom_plate": parts.make_plate(p), "puck_dummy": parts.make_puck_dummy(p),
        "switch_dummy": parts.make_switch_dummy(p),
    }
    reports = {n: geo.mesh_report(o) for n, o in objs.items()}
    problems = []
    for n in PART_NAMES:
        r = reports[n]
        if not r["manifold"] or r["boundary_edges"] or r["volume"] <= 0:
            problems.append(f"{n}: mesh is not a closed solid "
                            f"(manifold={r['manifold']}, open edges={r['boundary_edges']}, volume={r['volume']:.0f})")
        flat = to_print_orientation(objs[n], n)
        lo, hi = geo.mesh_report(flat)["bbox"]
        geo._delete(flat)
        size = hi - lo
        r["print_size"] = tuple(size)
        if max(size.x, size.y) > p.max_xy or size.z > p.max_z:
            problems.append(f"{n}: {size.x:.0f} x {size.y:.0f} x {size.z:.0f} mm exceeds the build volume")
    interference = {}
    for a, b in PAIRS:
        both = geo.intersect(geo.copy(objs[a]), geo.copy(objs[b]))
        interference[f"{a}/{b}"] = geo.volume(both)
        geo._delete(both)
        if interference[f"{a}/{b}"] >= 1.0:
            problems.append(f"{a} and {b} overlap by {interference[f'{a}/{b}']:.1f} mm^3")
    if problems:
        raise RuntimeError("build checks failed:\n  " + "\n  ".join(problems))
    return {"objects": objs, "parts": reports, "interference": interference}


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
    cam.data.clip_end = 5000
    cam.data.lens = lens
    if ortho_scale:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho_scale
    bpy.context.scene.camera = cam
    return cam


def _render(path, visible):
    scene = bpy.context.scene
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in visible
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.show_cavity = True
        bpy.ops.render.render(write_still=True)
    except Exception as exc:  # no GPU context in this session
        print(f"workbench render unavailable ({exc}); using Cycles on CPU")
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 32
        bpy.ops.render.render(write_still=True)


def render_previews(objs, out_dir):
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1200
    world = scene.world or bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = False
    world.color = (0.92, 0.92, 0.92)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    for n, o in objs.items():
        o.data.materials.clear()
        o.data.materials.append(_material(n, COLORS[n]))

    cam = _camera((330, -560, 300), (0, 0, 135))
    _render(os.path.join(out_dir, "preview.png"), [objs[n] for n in PART_NAMES])
    bpy.data.objects.remove(cam)

    # Section: everything in front of the plane x = 0 removed, viewed square-on. Front of the stand is on the left.
    cut = []
    for n in ("base", "bottom_plate", "stem", "puck_dummy", "switch_dummy"):
        c = geo.difference(geo.copy(objs[n]), geo.box(0, 400, -400, 400, -50, 400))
        c.data.materials.append(_material(n, COLORS[n]))
        cut.append(c)
    cam = _camera((600, 0, 38), (0, 0, 38), ortho_scale=170)
    _render(os.path.join(out_dir, "preview_section.png"), cut)
    bpy.data.objects.remove(cam)
    bpy.data.objects.remove(sun)
    for c in cut:
        geo._delete(c)
    for o in scene.objects:
        o.hide_render = False


def build(p: Params, out_dir: str, render: bool = True) -> dict:
    geo.reset_scene()
    result = assemble_and_check(p)          # raises before anything is written
    os.makedirs(out_dir, exist_ok=True)
    objs = result["objects"]
    files = []
    for n in PART_NAMES:
        flat = to_print_orientation(objs[n], n)
        path = os.path.join(out_dir, f"{n}.stl")
        _export_stl(flat, path)
        geo._delete(flat)
        files.append(path)
    if render:
        render_previews(objs, out_dir)
        files += [os.path.join(out_dir, "preview.png"), os.path.join(out_dir, "preview_section.png")]
    blend = os.path.join(out_dir, "headphone_lamp.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, check_existing=False)
    files.append(blend)
    result["files"] = files
    return result


def export_3mf(out_dir: str):
    """Bundle the four STLs into one 3MF project with Bambu Studio's command line. Returns the path, or None."""
    if not os.path.exists(BAMBU_STUDIO):
        return None
    out_dir = os.path.abspath(out_dir)           # Bambu Studio fails on relative paths
    target = os.path.join(out_dir, "headphone_lamp.3mf")
    if os.path.exists(target):
        os.remove(target)
    cmd = [BAMBU_STUDIO, "--export-3mf", target] + [os.path.join(out_dir, f"{n}.stl") for n in PART_NAMES]
    try:
        subprocess.run(cmd, capture_output=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return target if os.path.exists(target) else None


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0] if argv else os.path.join(ROOT, "out")
    try:
        res = build(Params(), out_dir)
    except (RuntimeError, ValueError) as exc:
        print(f"BUILD FAILED: {exc}")
        sys.exit(1)
    print("\npart            print size (mm)        volume (cm^3)")
    for n in PART_NAMES:
        r = res["parts"][n]
        sx, sy, sz = r["print_size"]
        print(f"{n:<15} {sx:6.1f} x {sy:6.1f} x {sz:6.1f}   {r['volume'] / 1000:8.1f}")
    print("\noverlap between parts and hardware (mm^3, must be under 1):")
    for k, v in res["interference"].items():
        print(f"  {k:<28} {v:.3f}")
    three_mf = export_3mf(out_dir)
    if three_mf:
        res["files"].append(three_mf)
    else:
        print("\n3MF not written: Bambu Studio was not found or its export failed. Import the STLs by hand.")
    print("\nwrote:")
    for f in res["files"]:
        print(f"  {f}")


if __name__ == "__main__":
    main()
