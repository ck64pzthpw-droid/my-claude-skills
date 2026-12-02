#!/usr/bin/env python3
# Video 1 v16 «120 días» (Polina 2026-12-02): Alena's lip-sync was regenerated — she now says «120 días», «cuatro meses»
# and «Escribe CASA en comentarios y te ayudamos a elegir tu casa del futuro» herself, so no audio splicing any more.
# Montage = the first version (v12, wr_video1v6): Alena on screen by her speech, the house card with «4 meses»,
# the white button over the seam (now «Escribe CASA»), then the sunset house slides over and the logo comes in.
# From the later versions: real interior photos of our house on «totalmente terminada / lista para entrar a vivir»,
# 120 días / 4 meses, lower watermark, no job title under her name.
#
# The engine (all scenes, labels, subtitles, sfx) still runs on the old source time s; the new video runs on T.
# T -> s is piecewise linear through the pauses of both recordings. The cuts of the new video are at the same T
# as before, so the panel edge (which hides them) and Alena's frames run on T directly.
# Usage: wr_video1v16.py preview OUT_PREFIX t1,t2,... (output time)  |  wr_video1v16.py full OUT.mp4
import os, sys, glob, subprocess, inspect, textwrap
from multiprocessing import Pool
import numpy as np
from PIL import Image
import wr_video1v6 as M
from wr_video1v6 import A, V, L
from wr15_luban import lerp, ease_io

HERE, FPS = V.HERE, V.FPS
TMP = V.TMP
SRC = HERE + "/alena_120dias_v16.mp4"                     # = project-files/ElevenLabs_video_veed-lipsync-2-0_2026-12-02T16_07_36.mp4
if not os.path.exists(SRC): SRC = "/mnt/project-files/ElevenLabs_video_veed-lipsync-2-0_2026-12-02T16_07_36.mp4"
A.SRC = SRC

# ---------------------------------------------------------------- time map: (old source s, new video T) at the pauses
ANCH = [(0, 0), (3.51, 3.50), (3.97, 3.93), (10.16, 9.98), (10.52, 10.38), (17.83, 17.57), (18.06, 17.72),
        (19.25, 18.94), (19.59, 19.27), (23.89, 23.60), (24.24, 23.92), (25.70, 25.62), (30.74, 30.49), (31.09, 30.85),
        (34.60, 34.25), (34.92, 34.56), (37.13, 36.73), (37.44, 36.93), (39.83, 39.35), (40.09, 39.52),
        (41.42, 40.83), (41.78, 41.20), (45.32, 44.59), (45.56, 44.88), (49.41, 49.21), (70, 69.8)]
_S = np.array([a for a, _ in ANCH]); _T = np.array([b for _, b in ANCH])
def T2s(T): return float(np.interp(T, _T, _S))
def s2T(s): return float(np.interp(s, _S, _T))

# ---------------------------------------------------------------- text: 120 días, cuatro meses, Escribe CASA
V.LT_TAG = "WHITEROOM GROUP"                              # no job title under her name (Polina, v13.1)
def _shade(im):                                           # soft shade bottom-left so "4 meses" reads (v13.1)
    a = np.asarray(im.convert("RGB")).astype(np.float32); h, w = a.shape[:2]
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    k = np.clip((y - 0.45) / 0.55, 0, 1) ** 1.3 * (1 - 0.45 * x) * 0.62
    return Image.fromarray((a * (1 - k[..., None])).astype(np.uint8))
V.HOUSE = _shade(V.HOUSE)
V.DAYS = 120
M.MONTHS = "4"
WB = [("Escribe", 2.05), ("CASA", 2.75), ("en", 3.10), ("comentarios", 3.30), ("y", 4.33), ("te", 4.45), ("ayudamos", 4.60),
      ("a", 5.12), ("elegir", 5.20), ("tu", 5.72), ("casa", 5.95), ("del", 6.42), ("futuro", 6.62)]   # ElevenLabs phrase offsets
_k = (49.21 - 44.88) / (6.92 - 2.05)                      # the lip-sync plays it a little faster
WL = []
for w, t in A.WL:
    if w == "Escríbenos": break
    WL.append(("120", t) if w == "90" else ("cuatro", 44.39) if w == "tres" else (w, t))
WL += [(w, round(T2s(44.88 + (x - 2.05) * _k), 2)) for w, x in WB]
A.WL[:] = WL
A.CH_TXT[:] = [c.replace("=90 días,", "=120 días,").replace("=tres meses?", "=cuatro meses?") for c in A.CH_TXT]
A.CH_TXT[-2:] = ["Escribe / =CASA / en comentarios", "y te ayudamos / =a elegir", "tu casa / =del futuro"]
L.CHUNKS = V.build_chunks(); M._centre_lines()

exec(textwrap.dedent(inspect.getsource(V.cta_button)).replace('text("Escríbenos"', 'text("Escribe CASA"'), V.__dict__)
exec(textwrap.dedent(inspect.getsource(M.sc_3m)).replace('"Mensaje privado"', '"En comentarios"'), M.__dict__)

# ---------------------------------------------------------------- real photos of our house on «totalmente terminada / lista para vivir»
_ph = lambda f, cy: L.cover(HERE + "/refs/v16/" + f, V.CWD * 2, V.CHD * 2, 0.5, cy)
V.INTERIORS[:] = [_ph("kitchen_sign.jpg", 0.5), _ph("living_table.jpg", 0.6), _ph("living_table.jpg", 0.6)]
V.FACTS[:] = ["Llave en mano"]
src90 = textwrap.dedent(inspect.getsource(V.sc_90))
a = src90.index("        c = wipe_seq("); b = src90.index("        r = show_card(")
src90 = src90[:a] + ("        c = wipe_seq(card_img(INTERIORS[0], 1.02 + 0.05 * prog(t, 27.7, 3.2)),\n"
                     "                     [(29.15, card_img(INTERIORS[1], 1.02 + 0.04 * prog(t, 29.15, 1.9)))], t)\n") + src90[b:]
exec(src90, V.__dict__)
V.SCENES[:] = [(a_, b_, {"sc_90": V.sc_90, "sc_3m": M.sc_3m}.get(f.__name__, f)) for a_, b_, f in V.SCENES]

# the contract stays on the panel while it slides away (Alena now comes back at 40.22-40.66 = s 40.8-41.24)
V.SCENES[:] = [(a_, 41.35 if b_ == 41.0 else b_, f) if a_ < 41.0 else (41.35 if a_ == 41.0 else a_, b_, f) for a_, b_, f in V.SCENES]
V.WM_POS = (V.WM_POS[0], 150)                             # watermark lower (Instagram covers the very top)

# ---------------------------------------------------------------- panel edge on the new video's time (cuts at 3.96 14.16 19.56 25.64 33.56 40.16)
EDGE_T = [(0, 0), (1.45, 0), (1.85, 1), (3.54, 1), (3.79, 2), (4.21, 2), (4.65, 0),
          (9.72, 0), (10.21, 1), (13.59, 1), (13.78, 2), (15.08, 2), (15.43, 1), (18.84, 1), (19.07, 2), (25.89, 2), (26.23, 1),
          (32.79, 1), (33.01, 2), (40.22, 2), (40.66, 0),                       # Alena back on «más!», after the cut at 40.16
          (42.11, 0), (42.49, 1), (48.13, 1), (48.53, 2), (99, 2)]
CUR = [0.0]
def _edge(_t):
    T = CUR[0]; v = {0: 0, 1: A.PANEL_H, 2: M.H}
    for (a0, k0), (a1, k1) in zip(EDGE_T, EDGE_T[1:]):
        if a0 <= T <= a1: return lerp(v[k0], v[k1], ease_io((T - a0) / (a1 - a0)))
    return v[EDGE_T[-1][1]]
A.edge = _edge
_gf = A.girl_frame
A.girl_frame = lambda t, split: _gf(CUR[0], split)

# ---------------------------------------------------------------- ending times (engine time s)
VID_END_T = 49.36; LOGO_T_T = 49.62; TOTAL = round(LOGO_T_T + 2.7, 2)
for m in (A, V): m.VID_END, m.LOGO_T, m.TOTAL = T2s(VID_END_T), T2s(LOGO_T_T), T2s(TOTAL)

def frame_at(T):
    CUR[0] = T; return M.compose(T2s(T))

# ---------------------------------------------------------------- render
FR = TMP + "/a16_frames"
def extract():
    os.makedirs(FR, exist_ok=True)
    if not glob.glob(FR + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", f"fps={FPS},scale={M.W}:{M.H}:flags=lanczos", "-q:v", "2", FR + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(FR + "/*.jpg"))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v16o/{i:04d}.jpg"; frame_at(i / FPS).save(p, quality=95, subsampling=0); return p
def make_sfx(path):                                       # the v12 sounds, placed on the new time line
    src = textwrap.dedent(inspect.getsource(V.make_sfx)).replace("i = max(0, int(t * SR))", "i = max(0, int(s2T(t) * SR))")
    V.s2T = s2T; exec(src, V.__dict__); V.make_sfx(path)
def run(out):
    extract(); os.makedirs(TMP + "/v16o", exist_ok=True); sfx = TMP + "/v16_sfx.wav"; make_sfx(sfx); n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v16o/%04d.jpg", "-i", SRC, "-i", sfx,
        "-filter_complex", "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad[v];[2:a]aresample=44100[s];"
        "[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    else:
        extract()
        for tt in sys.argv[3].split(","): frame_at(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
