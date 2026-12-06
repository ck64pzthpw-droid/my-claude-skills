#!/usr/bin/env python3
# Rebuilds the temporary assets wr_video6.py reads from TMP (they are not in git):
#   TMP/opencut/o_*.png : Polina's opening-kitchen video (video6_open.mp4), cut out of its white background
#   TMP/clipB_*.jpg     : the factory-hall clip with a row of lit kitchens (upload VIDEO-2026-11-18-08-43-18.mp4)
import os, sys, glob, subprocess
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
import wr15_luban as L
T = L.TMP
CLIPB = os.environ.get("CLIPB", "/root/.claude/uploads/adf35f65-765d-51d1-a166-8dce6c2c2d61/4da03e4f-VIDEO-2026-11-18-08-43-18.mp4")
os.makedirs(T + "/openraw", exist_ok=True); os.makedirs(T + "/opencut", exist_ok=True)
if not glob.glob(T + "/opencut/o_*.png"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", HERE + "/video6_open.mp4", T + "/openraw/o_%03d.png"], check=True)
    for f in sorted(glob.glob(T + "/openraw/o_*.png")):
        im = Image.open(f).convert("RGB"); a = np.asarray(im).astype(np.float32); d = 255 - a.min(2); h = a.shape[0]
        sat = a.max(2) - a.min(2); al = np.clip((d - 3) / 14, 0, 1)
        rows = np.arange(h)[:, None] >= h * 0.86                      # floor shadow under the kitchen
        al = np.where(rows & (sat < 20) & (a.min(2) > 120), al * np.clip((175 - a.min(2)) / 55, 0, 1), al)
        m = Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
        o = im.convert("RGBA"); o.putalpha(m); o.save(T + "/opencut/" + os.path.basename(f))
if not glob.glob(T + "/clipB_*.jpg"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CLIPB, "-vf", "fps=25,scale=1080:1920:flags=lanczos,unsharp=5:5:0.6",
                    "-q:v", "3", T + "/clipB_%04d.jpg"], check=True)
print(len(glob.glob(T + "/opencut/o_*.png")), len(glob.glob(T + "/clipB_*.jpg")))
