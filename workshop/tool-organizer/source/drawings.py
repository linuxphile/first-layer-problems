"""Write CADCraft scripts for every sheet and export DXF and PDF with cadcraft-cli.

Usage: python3 drawings.py [OUT_DIR]   (default: drawings/)
"""
import os
import shutil
import subprocess
import sys

from organizer import drawings
from organizer.params import Params

CLI = shutil.which("cadcraft-cli") or os.path.expanduser("~/.local/bin/cadcraft-cli")


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    p = Params()
    p.validate()
    for name, lines in drawings.sheets(p).items():
        scr = os.path.join(out_dir, f"{name}.scr")
        with open(scr, "w") as fh:
            fh.write("\n".join(lines) + "\n")
        cmd = [CLI, "run", "--metric", "--script-file", scr,
               "--save", os.path.join(out_dir, f"{name}.dxf"),
               "--export", os.path.join(out_dir, f"{name}.pdf")]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or "Unknown command" in r.stdout:
            sys.exit(f"{name}: cadcraft-cli failed\n{r.stdout}\n{r.stderr}")
        print(f"wrote {name}.scr, .dxf, .pdf")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "drawings")
