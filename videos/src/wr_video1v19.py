#!/usr/bin/env python3
# Video 1 v19 (Polina 2026-12-02 evening): Polina glued the right lip-sync herself (project-files/last.mp4):
# the original recording, «En solo 120 días», «cuatro meses», «Escribe CASA…», and «Ni un céntimo más» is gone.
# last.mp4 is 25 fps stretched to 30 (every 6th frame doubled) -> decimated back to 25 fps into alena_120dias_v19.mp4.
# Montage = v16 (v12 layout and ending with the «Escribe CASA» button, house, logo; real interior photos).
# Engine time s (old source) <- output time T: same as the original up to «pagas», then the tail of the v16 recording.
# Usage: wr_video1v19.py preview OUT_PREFIX t1,... | wr_video1v19.py full OUT.mp4
import os, sys, glob, subprocess, inspect, textwrap
from multiprocessing import Pool
import numpy as np
import wr_video1v16 as P
from wr_video1v16 import A, V, M, L, T2s, s2T

FPS, TMP = P.FPS, P.TMP
SRC = P.HERE + "/alena_120dias_v19.mp4"      # ffmpeg -i last.mp4 -vf "decimate=cycle=6,setpts=N/25/TB" -r 25

# ---------------------------------------------------------------- time map
ANCH = [(0, 0), (23.95, 23.95), (24.20, 24.09), (25.70, 25.73), (25.77, 25.88), (27.69, 27.72), (27.88, 27.92),
        (30.74, 30.76), (31.09, 31.12), (34.60, 34.62), (34.92, 34.95), (37.13, 37.13), (37.44, 37.48),
        (39.83, 39.85), (40.09, 40.05)]
_S = np.array([a for a, _ in ANCH]); _T = np.array([b for _, b in ANCH])
TJ = 40.05; DT = 41.20 - 40.13                # from «Te imaginas» on: the v16 recording, 1.07 s earlier
SJ0, SJ1 = 40.09, T2s(TJ + DT)               # engine skips «Ni un céntimo más!» (40.09 -> ~41.7)
def C2s(T): return float(np.interp(T, _T, _S)) if T < TJ else T2s(T + DT)
def s2C(s):
    if s <= SJ0: return float(np.interp(s, _S, _T))
    if s < SJ1: return TJ
    return s2T(s) - DT

# v19.1 (Polina): subtitles a little lower in the split (were close to her face), gold labels a little lower (away from the logo)
V.SUB_CY = L.SUB_CY = V.SUB_CY + 60
_eb = V.eyebrow
V.eyebrow = lambda fr, s_, x, y, k, center=False: _eb(fr, s_, x, y + 18 if abs(y - V.EY) < 1 and s_ != "Contrato" else y, k, center)

# ---------------------------------------------------------------- words: no «Ni un céntimo más!»
i = [w for w, _ in A.WL].index("Ni")
del A.WL[i:i + 4]
A.CH_TXT.remove("Ni un céntimo / =más!")
L.CHUNKS = V.build_chunks(); M._centre_lines()
# the contract stays on the panel until it has slid away (the engine jumps over 40.09-41.7 under the cover)
V.SCENES[:] = [(a_, 42.1, f) if f.__name__ == "sc_contract" else (42.1, b_, f) if f.__name__ == "sc_3m" else (a_, b_, f)
               for a_, b_, f in V.SCENES]

# ---------------------------------------------------------------- cuts of last.mp4: 3.96 14.16 19.56 (24.04 glue) 25.8 33.6 40.0
A.SHOTS[:] = [(0.0, 1.0, 0.5, 300), (3.96, 1.0, 0.5, 210), (14.16, 1.0, 0.5, 165), (19.56, 1.0, 0.5, 240),
              (25.8, 1.0, 0.5, 300), (33.6, 1.45, 0.5, 450), (40.0, 1.0, 0.5, 300)]
P.EDGE_T[:] = [(0, 0), (1.45, 0), (1.85, 1), (3.55, 1), (3.8, 2), (4.25, 2), (4.7, 0),
               (9.9, 0), (10.35, 1), (13.75, 1), (13.98, 2), (15.3, 2), (15.65, 1), (19.15, 1), (19.38, 2),
               (26.1, 2), (26.45, 1), (33.18, 1), (33.41, 2),
               (40.1, 2), (40.5, 0),                                     # Alena full screen on «Te imaginas…»
               (41.04, 0), (41.42, 1), (47.06, 1), (47.46, 2), (99, 2)]  # house card + button, then the sunset house

VID_END_C = P.VID_END_T - DT; LOGO_T_C = P.LOGO_T_T - DT; TOTAL = round(LOGO_T_C + 2.7, 2)
for m in (A, V): m.VID_END, m.LOGO_T, m.TOTAL = C2s(VID_END_C), C2s(LOGO_T_C), C2s(TOTAL)

FR = TMP + "/a19_frames"
def extract():
    os.makedirs(FR, exist_ok=True)
    if not glob.glob(FR + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", f"fps={FPS},scale={M.W}:{M.H}:flags=lanczos", "-q:v", "2", FR + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(FR + "/*.jpg"))
def frame_at(T):
    P.CUR[0] = T; return M.compose(C2s(T))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v19o/{i:04d}.jpg"; frame_at(i / FPS).save(p, quality=95, subsampling=0); return p
def make_sfx(path):
    src = textwrap.dedent(inspect.getsource(V.make_sfx)).replace("i = max(0, int(t * SR))", "i = max(0, int(s2C(t) * SR))")
    V.s2C = s2C; exec(src, V.__dict__); V.make_sfx(path)
def run(out):
    extract(); os.makedirs(TMP + "/v19o", exist_ok=True); sfx = TMP + "/v19_sfx.wav"; make_sfx(sfx); n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v19o/%04d.jpg", "-i", SRC, "-i", sfx,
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
