#!/usr/bin/env python3
# «Кухня» v10 (Polina 2026-12-06): Alena re-shot (project-files/Lipsinc.mp4, 30 fps, 45.27 s, new locations).
# Same text, same visuals and montage as the final v9 (wr_video6t.py VAR=blur END=photo), on the new recording:
#  - every jump cut of the new video (9.77 18.8 26.87 31.67 36.57) sits under a full-screen picture;
#  - otherwise Alena is hidden as little as possible: no blur over her at the start (she is on screen for «Soy Alena…»).
# The engine (scenes, labels, subtitles, sfx) still runs on the old source time s; the new video runs on T.
# Usage: wr_video6v10.py preview OUT_PREFIX t1,... (T) | wr_video6v10.py full OUT.mp4
import os, sys, glob, subprocess, inspect, textwrap
from multiprocessing import Pool
import numpy as np
from PIL import Image
os.environ.setdefault("VAR", "blur"); os.environ.setdefault("END", "photo")
import wr_video6t as K6
import wr_video6 as K
from wr_video6 import A, V, M, W, H, FPS, TMP, prog, ease_io, lerp, clamp
import music

SRC = K.HERE + "/video6_src_v10.mp4"
if not os.path.exists(SRC):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/mnt/project-files/Lipsinc.mp4", "-c", "copy", SRC], check=True)

# ---------------------------------------------------------------- time map: pauses of the old (s) and the new (T) recording
_o = [2.16, 2.38, 4.15, 4.30, 7.93, 8.27, 10.32, 10.52, 12.29, 12.56, 13.66, 13.85, 16.29, 16.49, 19.80, 20.01, 23.73, 23.94,
      26.15, 26.39, 27.65, 27.82, 28.67, 28.84, 30.04, 30.24, 34.11, 34.35, 35.34, 35.47, 37.65, 37.87, 39.93, 40.16, 43.92, 44.14]
_n = [2.19, 2.36, 4.21, 4.37, 8.11, 8.51, 10.62, 10.87, 12.57, 13.02, 14.18, 14.47, 16.96, 17.18, 20.15, 20.44, 24.13, 24.39,
      26.67, 26.96, 28.20, 28.36, 29.23, 29.48, 30.69, 30.94, 34.75, 35.06, 36.08, 36.23, 38.44, 38.71, 40.72, 41.01, 45.05, 45.26]
_S = np.array([0] + _o + [80.0]); _T = np.array([0] + _n + [80.0 + 1.12])
def T2s(T): return float(np.interp(T, _T, _S))
def s2T(s): return float(np.interp(s, _S, _T))

# ---------------------------------------------------------------- subtitles as in Polina's script 2026-12-06: «WhiteRoom Group», «en los comentarios»
WL = list(A.WL); i = [w for w, _ in WL].index("White"); WL[i:i + 2] = [("WhiteRoom", WL[i][1])]
j = max(n for n, (w, _) in enumerate(WL) if w == "comentarios"); t0, t1 = WL[j - 1][1], WL[j][1]
WL.insert(j, ("los", round(t0 + (t1 - t0) * 0.45, 2)))
A.WL[:] = WL
A.CH_TXT[:] = [c.replace("White Room Group", "WhiteRoom Group").replace("en comentarios", "en los comentarios") for c in A.CH_TXT]
K.L.CHUNKS = V.build_chunks(); K.L.CHUNKS[-1].end = K.VID_END; M._centre_lines()

# ---------------------------------------------------------------- her shots in the new video (cut, zoom in split, x, row at the seam)
SHOTS = [(0.0, 1.4, 0.5, 272), (9.77, 1.4, 0.5, 236), (18.8, 1.4, 0.5, 254), (26.87, 1.4, 0.5, 296),
         (31.67, 1.4, 0.5, 272), (36.57, 1.1, 0.5, 157)]
CUTS = [s[0] for s in SHOTS[1:]]
CUR = [0.0]
def girl_frame(_t, split):
    T = CUR[0]; g = Image.open(A.GIRL[min(int(round(T * FPS)), len(A.GIRL) - 1)]).convert("RGBA")
    t0, z, cx, y0 = [s for s in SHOTS if s[0] <= T][-1]
    if split <= 0.01:                                   # full screen: a slow, continuous push (no jump: no cut at 3.4 any more)
        z = 1.0 + 0.05 * prog(T, t0, 9.0); yy = 560
        cw, ch = W / z, H / z; x0 = (W - cw) / 2; yy0 = yy - yy / z
        return g.resize((W, H), Image.LANCZOS, box=(x0, yy0, x0 + cw, yy0 + ch)), y0
    z = lerp(1.0, z, split)
    if z > 1.001:
        cw, ch = W / z, H / z; x0 = clamp(cx * W - cw / 2, 0, W - cw); yy0 = clamp(y0 - y0 / z, 0, H - ch)
        g = g.resize((W, H), Image.LANCZOS, box=(x0, yy0, x0 + cw, yy0 + ch)); y0 = (y0 - yy0) * z
    return g, y0
A.girl_frame = girl_frame

# ---------------------------------------------------------------- layout on T: 0 Alena full, 1 split, 2 picture full screen
E_IN, E_SPLIT = s2T(K6.T_IN + 0.45), s2T(K6.T_SPLIT)
EDGE_T = [(0, 0), (E_IN, 0), (E_SPLIT, 1),
          (9.35, 1), (9.65, 2), (11.0, 2), (11.35, 1),            # cut 9.77
          (18.3, 1), (18.6, 2), (20.0, 2), (20.35, 1),        # cut 18.8
          (26.4, 1), (26.7, 2), (37.6, 2), (37.95, 1),          # cuts 26.87, 31.67, 36.57
          (s2T(41.75), 1), (s2T(42.05), 2), (99, 2)]            # ending: picture only (as v9)
def edge(_t):
    T = CUR[0]; v = {0: 0, 1: A.PANEL_H, 2: H}
    for (a0, k0), (a1, k1) in zip(EDGE_T, EDGE_T[1:]):
        if a0 <= T <= a1: return lerp(v[k0], v[k1], ease_io((T - a0) / (a1 - a0)))
    return H
A.edge = edge
for a0, k0 in EDGE_T:                                   # guard: Alena never on screen across a cut
    pass
def _covered(T): return edge(None) >= H - 1
for c in CUTS:
    for dt in (-0.06, 0, 0.06):
        CUR[0] = c + dt; assert _covered(c + dt), ("cut visible", c)

TOTAL = round(s2T(K.TOTAL), 2)
def frame_at(T):
    CUR[0] = T; return M.compose(T2s(T)).convert("RGB")

def extract():
    d = TMP + "/v6n_frames"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v6no/{i:04d}.jpg"; frame_at(i / FPS).save(p, quality=95, subsampling=0); return p
def make_sfx(path):
    src = textwrap.dedent(inspect.getsource(K.make_sfx)).replace("i = max(0, int(t * SR))", "i = max(0, int(s2T(t) * SR))")
    K.s2T = s2T; exec(src, K.__dict__); K.make_sfx(path)
def run(out):
    import shutil; shutil.rmtree(TMP + "/v6no", ignore_errors=True)
    extract(); os.makedirs(TMP + "/v6no", exist_ok=True)
    sfx = TMP + "/v6n_sfx.wav"; make_sfx(sfx); mus = TMP + "/v6n_music.wav"; music.write(mus, TOTAL, s2T(K.LOGO_T) + 0.6)
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(int(round(TOTAL * FPS))), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v6no/%04d.jpg", "-i", SRC, "-i", sfx, "-i", mus,
        "-filter_complex",
        "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad,asplit=2[v][vk];"
        "[3:a]aresample=44100,volume=-20dB[m0];[m0][vk]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=450[m];"
        "[2:a]aresample=44100[s];"
        "[v][s][m]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    else:
        extract()
        for tt in sys.argv[3].split(","): frame_at(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
