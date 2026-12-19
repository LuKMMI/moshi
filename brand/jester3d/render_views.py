"""Final renders of the v3 Jester (Cycles CPU) from the saved scene.

    blender -b brand/jester3d/jester3d.blend -P brand/jester3d/render_views.py -- [view,view,...] [samples]

Writes brand/jester3d/renders/v3/jester3d_<view>.png (views: front, three_quarter, profile, face, full, hero_916).
This Blender build has no OpenImageDenoise, so the residual grain of the dark metal is removed afterwards with
OpenCV non-local means (system python3 with opencv-python-headless).
"""
import subprocess
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VIEWS = ARGS[0].split(",") if ARGS else ["front", "three_quarter", "profile", "face", "full", "hero_916"]
SAMPLES = int(ARGS[1]) if len(ARGS) > 1 else 512
DENOISE = ("import cv2,sys; p=sys.argv[1]; im=cv2.imread(p); "
           "cv2.imwrite(p, cv2.fastNlMeansDenoisingColored(im, None, 3, 3, 7, 21))")

out = HERE / "renders" / "v3"
out.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.cycles.samples, sc.cycles.adaptive_threshold = SAMPLES, 0.008
for name in VIEWS:
    cam = bpy.data.objects["CAM-" + name]
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = cam["res"]
    sc.render.resolution_percentage = 100
    sc.render.filepath = str(out / f"jester3d_{name}.png")
    bpy.ops.render.render(write_still=True)
    subprocess.run(["python3", "-c", DENOISE, sc.render.filepath], check=True)
