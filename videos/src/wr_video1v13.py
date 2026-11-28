#!/usr/bin/env python3
# Video 1 v13 (Polina 2026-11-28): the offer changed from 90 days / 3 months to 120 days / 4 months.
# The lip-sync video is NOT regenerated: two new ElevenLabs phrases replace the old ones in the voice track,
#   «En solo ciento veinte días,»      source 24.24-25.76 (already under a full-screen picture)
#   «¿Te imaginas tener tu propia casa en tan solo cuatro meses?»   source 41.78-45.32 (now under a full-screen picture)
# The output timeline is stretched over those two spans (the picture just runs a little slower there); everything
# else is v12 untouched. On screen: counter 90 -> 120 días, "3 meses" -> "4 meses", subtitles 120 / cuatro.
# Usage: wr_video1v13.py preview OUT_PREFIX t1,t2,... (output time)  |  wr_video1v13.py full OUT.mp4
import os, sys, glob, subprocess
from multiprocessing import Pool
import wr15_luban as L
import wr_alena90 as A
import wr_alena90s as V
import wr_video1v6 as M
from wr15_luban import lerp

HERE, TMP, FPS = V.HERE, V.TMP, V.FPS
NEW1 = HERE + "/refs/v13/vo_120_dias.mp3"; N1 = (0.04, 1.90)        # «En solo ciento veinte días,»
NEW2 = HERE + "/refs/v13/vo_cuatro_meses.mp3"; N2 = (0.05, 3.96)     # «¿Te imaginas … cuatro meses?»
P1 = (24.24, 25.76); P2 = (41.78, 45.32)                              # replaced spans in the source
L1, L2 = N1[1] - N1[0], N2[1] - N2[0]
D1, D2 = L1 - (P1[1] - P1[0]), L2 - (P2[1] - P2[0])
TOTAL_OUT = V.TOTAL + D1 + D2

def src_t(T):
    """output time -> source (engine) time"""
    if T < P1[0]: return T
    if T < P1[0] + L1: return P1[0] + (T - P1[0]) * (P1[1] - P1[0]) / L1
    T -= D1
    if T < P2[0]: return T
    if T < P2[0] + L2: return P2[0] + (T - P2[0]) * (P2[1] - P2[0]) / L2
    return T - D2

# ---------------------------------------------------------------- on screen
V.LT_TAG = "WHITEROOM GROUP"                          # v13.1: no job title under Alena's name (Polina)
import numpy as np
from PIL import Image
def _shade(im):                                       # v13.1: soft dark gradient at the bottom-left so "4 meses" reads
    a = np.asarray(im.convert("RGB")).astype(np.float32); h, w = a.shape[:2]
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    k = np.clip((y - 0.45) / 0.55, 0, 1) ** 1.3 * (1 - 0.45 * x) * 0.62
    return Image.fromarray((a * (1 - k[..., None])).astype(np.uint8))
V.HOUSE = _shade(V.HOUSE)
V.DAYS = 120
M.MONTHS = "4"
A.WL[:] = [("120", t) if w == "90" else ("cuatro", t) if w == "tres" else (w, t) for w, t in A.WL]
A.CH_TXT[:] = [c.replace("=90 días,", "=120 días,").replace("=tres meses?", "=cuatro meses?") for c in A.CH_TXT]
L.CHUNKS = V.build_chunks(); M._centre_lines()
# the question «¿Te imaginas … cuatro meses?» now plays over the full-screen house picture (her lips don't match)
A.EDGE[:] = [e for e in A.EDGE if not (40.9 < e[0] < 48.45)]
# v13.2 (Polina): no 1-second flash of Alena on «Ni un céntimo más» — the picture stays full screen from 33.38 to 45.35
A.EDGE[:] = [e for e in A.EDGE if e not in ((40.45, 2), (40.9, 0))]
i = A.EDGE.index((33.38, 2)) + 1
A.EDGE[i:i] = [(45.35, 2), (45.7, 1)]
_sc3m = M.sc_3m
def sc_3m_early(t):                                   # the house card now comes in with the cover (41.6), not at 42.85
    return _sc3m(42.85 + (t - 41.75) * (44.45 - 42.85) / (44.67 - 41.75) if t < 44.67 else t - 0.22)   # "4 meses" lands on «cuatro meses»
V.SCENES[:] = [(a, b, sc_3m_early if f is M.sc_3m else f) for a, b, f in V.SCENES]
# v13.2: the contract stays on screen through «Ni un céntimo más!», the house comes right after it
V.SCENES[:] = [(a, 41.75 if b == 41.0 else b, f) if a < 41.0 else (41.75 if a == 41.0 else a, b, f) for a, b, f in V.SCENES]
M.SUB_COVER[:] = [(0, 1330), (37.0, 1330), (37.4, 1480), (99, 1480)]

# ---------------------------------------------------------------- voice + sfx track rebuilt on the output timeline
def audio(out):
    sfx = TMP + "/v13_sfx_src.wav"; V.make_sfx(sfx)
    a, b = P1; c, d = P2
    fc = (f"[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=3[o1][o2][o3];"
          f"[o1]atrim=0:{a},asetpts=N/SR/TB[s1];[o2]atrim={b}:{c},asetpts=N/SR/TB[s3];[o3]atrim={d},asetpts=N/SR/TB[s5];"
          f"[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim={N1[0]}:{N1[1]},asetpts=N/SR/TB,volume=-0.3dB,afade=t=in:d=0.02,afade=t=out:st={L1 - 0.03}:d=0.03[s2];"
          f"[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim={N2[0]}:{N2[1]},asetpts=N/SR/TB,volume=-1.5dB,afade=t=in:d=0.02,afade=t=out:st={L2 - 0.03}:d=0.03[s4];"
          f"[s1][s2][s3][s4][s5]concat=n=5:v=0:a=1,apad[v];"
          f"[3:a]aresample=44100,asplit=3[f1][f2][f3];"                          # sfx: silence inserted after each span
          f"[f1]atrim=0:{b},asetpts=N/SR/TB,apad=pad_dur={D1}[g1];[f2]atrim={b}:{d},asetpts=N/SR/TB,apad=pad_dur={D2}[g2];"
          f"[f3]atrim={d},asetpts=N/SR/TB[g3];[g1][g2][g3]concat=n=3:v=0:a=1[s];"
          f"[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.SRC, "-i", NEW1, "-i", NEW2, "-i", sfx, "-filter_complex", fc,
                    "-map", "[a]", "-t", str(TOTAL_OUT), out], check=True)

def _frame(i):
    if not A.GIRL: M.extract()
    p = f"{TMP}/v13o/{i:04d}.jpg"; M.compose(src_t(i / FPS)).save(p, quality=95, subsampling=0); return p
def run(out):
    M.extract(); os.makedirs(TMP + "/v13o", exist_ok=True); wav = TMP + "/v13_audio.wav"; audio(wav)
    n = int(round(TOTAL_OUT * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v13o/%04d.jpg", "-i", wav,
        "-map", "0:v", "-map", "1:a", "-t", str(TOTAL_OUT), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    else:
        M.extract()
        for tt in sys.argv[3].split(","): M.compose(src_t(float(tt))).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
