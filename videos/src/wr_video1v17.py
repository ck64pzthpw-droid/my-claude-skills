#!/usr/bin/env python3
# Video 1 v17 (Polina 2026-12-02): the beginning is the ORIGINAL lip-sync (alena_90dias.mp4, it came out better),
# then — from the pause before «En solo 120 días» — the regenerated one (alena_120dias_v16.mp4), so the video still
# says 120 días / cuatro meses / Escribe CASA. The splice sits in the pause of both recordings and under the
# full-screen picture (19.38-26.2 s), so it is never seen. Everything else is v16 (v12 montage and ending).
# Usage: wr_video1v17.py preview OUT_PREFIX t1,... | wr_video1v17.py full OUT.mp4
import os, sys, glob, subprocess, inspect, textwrap, shutil
from multiprocessing import Pool
import wr_video1v16 as P
from wr_video1v16 import A, V, M, L, T2s, s2T

FPS, TMP = P.FPS, P.TMP
OLD = P.HERE + "/alena_90dias.mp4"
SPL_F_OLD, SPL_F_NEW = 601, 594            # frames: old 0..600 (to 24.04 s), then new from 23.76 s
C0 = SPL_F_OLD / FPS; D = (SPL_F_OLD - SPL_F_NEW) / FPS   # 24.04, 0.28

def C2s(C): return C if C < C0 else T2s(C - D)            # output time -> engine time
def s2C(s): return s if s < C0 else s2T(s) + D

# panel edge on the output time: v12 up to the splice, v16 (shifted by D) after; cuts 3.96 14.16 19.56 | 25.92 33.84 40.44
P.EDGE_T[:] = [(0, 0), (1.45, 0), (1.85, 1), (3.55, 1), (3.8, 2), (4.25, 2), (4.7, 0),
               (9.9, 0), (10.35, 1), (13.75, 1), (13.98, 2), (15.3, 2), (15.65, 1), (19.15, 1), (19.38, 2),
               (26.19, 2), (26.53, 1), (30.75, 1), (31.1, 2), (40.52, 2), (40.96, 0),   # v17.1: covered from «Y olvídate también» (Polina)
               (42.11 + D, 0), (42.49 + D, 1), (48.13 + D, 1), (48.53 + D, 2), (99, 2)]

FR = TMP + "/a17_frames"
def extract():
    os.makedirs(FR, exist_ok=True)
    if not glob.glob(FR + "/*.jpg"):
        P.extract(); M.extract()                          # TMP/a16_frames (new) and TMP/a90j_frames (old)
        old = sorted(glob.glob(TMP + "/a90j_frames/*.jpg")); new = sorted(glob.glob(TMP + "/a16_frames/*.jpg"))
        for i, f in enumerate(old[:SPL_F_OLD] + new[SPL_F_NEW:]): os.symlink(f, f"{FR}/g_{i + 1:04d}.jpg")
    A.GIRL[:] = sorted(glob.glob(FR + "/*.jpg"))
_gf = P._gf
def girl_frame(_t, split):
    C = P.CUR[0]; i = min(int(round(C * FPS)), len(A.GIRL) - 1)
    from PIL import Image
    g = Image.open(A.GIRL[i]).convert("RGBA")
    _, z, cx, y0 = A.shot(C if C < C0 else C - D)        # framing per shot of whichever recording is playing
    z = M.lerp(1.0, z, split)
    if z > 1.001:
        W, H = M.W, M.H; cw, ch = W / z, H / z; x0 = A.clamp(cx * W - cw / 2, 0, W - cw); yy0 = A.clamp(y0 - y0 / z, 0, H - ch)
        g = g.resize((W, H), Image.LANCZOS, box=(x0, yy0, x0 + cw, yy0 + ch)); y0 = (y0 - yy0) * z
    return g, y0
A.girl_frame = girl_frame

VID_END_C = P.VID_END_T + D; LOGO_T_C = P.LOGO_T_T + D; TOTAL = round(LOGO_T_C + 2.7, 2)
for m in (A, V): m.VID_END, m.LOGO_T, m.TOTAL = C2s(VID_END_C), C2s(LOGO_T_C), C2s(TOTAL)

def frame_at(C):
    P.CUR[0] = C; return M.compose(C2s(C))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v17o/{i:04d}.jpg"; frame_at(i / FPS).save(p, quality=95, subsampling=0); return p
def make_sfx(path):
    src = textwrap.dedent(inspect.getsource(V.make_sfx)).replace("i = max(0, int(t * SR))", "i = max(0, int(s2C(t) * SR))")
    V.s2C = s2C; exec(src, V.__dict__); V.make_sfx(path)
def run(out):
    extract(); os.makedirs(TMP + "/v17o", exist_ok=True); sfx = TMP + "/v17_sfx.wav"; make_sfx(sfx); n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    fc = (f"[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{C0},asetpts=N/SR/TB,afade=t=out:st={C0 - 0.03}:d=0.03[a1];"
          f"[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim={SPL_F_NEW / FPS},asetpts=N/SR/TB,afade=t=in:d=0.03[a2];"
          f"[a1][a2]concat=n=2:v=0:a=1,apad[v];[3:a]aresample=44100[s];"
          f"[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v17o/%04d.jpg", "-i", OLD, "-i", P.SRC, "-i", sfx,
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    else:
        extract()
        for tt in sys.argv[3].split(","): frame_at(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
