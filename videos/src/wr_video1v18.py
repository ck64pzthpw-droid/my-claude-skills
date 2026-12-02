#!/usr/bin/env python3
# Video 1 v18 (Polina 2026-12-02): the ORIGINAL lip-sync (alena_90dias.mp4) up to «…lista para entrar a vivir» (~31 s),
# then the regenerated one (alena_120dias_v16.mp4) from «Y olvídate también…» to the end (cuatro meses, Escribe CASA).
# «En solo noventa días» in the old part is replaced by the ElevenLabs «En solo ciento veinte días» (refs/v13, as in v13):
# it plays under the full-screen picture, the old frames there run a little slower. Alena is hidden from
# «Y olvídate también» to «Ni un céntimo más» (Polina: that part of the new recording looks bad), the splice is under it.
# Montage, photos and the v12 ending with the «Escribe CASA» button come from v16.
# Usage: wr_video1v18.py preview OUT_PREFIX t1,... | wr_video1v18.py full OUT.mp4
import os, sys, glob, subprocess, inspect, textwrap
from multiprocessing import Pool
import numpy as np
from PIL import Image
import wr_video1v16 as P
from wr_video1v16 import A, V, M, T2s, s2T

FPS, TMP = P.FPS, P.TMP
OLD, NEW = P.HERE + "/alena_90dias.mp4", P.SRC
N1 = P.HERE + "/refs/v13/vo_120_dias.mp3"; N1S = (0.04, 1.90)
P1 = (24.24, 25.76); L1 = N1S[1] - N1S[0]; D1 = L1 - (P1[1] - P1[0])   # 0.34
SPL_OLD, SPL_NEW = 30.92, 30.67                                         # pause after «vivir» / before «Y olvídate»
C2 = SPL_OLD + D1; D2 = C2 - SPL_NEW                                    # 31.26, 0.59

def src_of(C):
    """output time -> (recording, its time)"""
    if C < P1[0]: return 0, C
    if C < P1[0] + L1: return 0, P1[0] + (C - P1[0]) * (P1[1] - P1[0]) / L1
    if C < C2: return 0, C - D1
    return 1, C - D2
def C2s(C):
    r, t = src_of(C); return t if r == 0 else T2s(t)
def s2C(s):
    if s < P1[0]: return s
    if s < P1[1]: return P1[0] + (s - P1[0]) * L1 / (P1[1] - P1[0])
    if s < SPL_OLD: return s + D1
    return s2T(s) + D2

# panel edge on the output time; cuts: old 3.96 14.16 19.56 25.64(->25.95) | new 33.56(->34.15) 40.16(->40.75)
P.EDGE_T[:] = [(0, 0), (1.45, 0), (1.85, 1), (3.55, 1), (3.8, 2), (4.25, 2), (4.7, 0),
               (9.9, 0), (10.35, 1), (13.75, 1), (13.98, 2), (15.3, 2), (15.65, 1), (19.15, 1), (19.38, 2),
               (26.32, 2), (26.67, 1), (30.8, 1), (31.15, 2),                  # covered from «Y olvídate también»
               (40.85, 2), (41.27, 0), (42.11 + D2, 0), (42.49 + D2, 1), (48.13 + D2, 1), (48.53 + D2, 2), (99, 2)]

FR = TMP + "/a18_frames"
def extract():
    os.makedirs(FR, exist_ok=True)
    if not glob.glob(FR + "/*.jpg"):
        P.extract(); M.extract()
        src = [sorted(glob.glob(TMP + "/a90j_frames/*.jpg")), sorted(glob.glob(TMP + "/a16_frames/*.jpg"))]
        for k in range(int(70 * FPS)):
            r, t = src_of(k / FPS); i = min(int(round(t * FPS)), len(src[r]) - 1)
            os.symlink(src[r][i], f"{FR}/g_{k + 1:04d}.jpg")
    A.GIRL[:] = sorted(glob.glob(FR + "/*.jpg"))
def girl_frame(_t, split):
    C = P.CUR[0]; g = Image.open(A.GIRL[min(int(round(C * FPS)), len(A.GIRL) - 1)]).convert("RGBA")
    _, z, cx, y0 = A.shot(src_of(C)[1]); z = M.lerp(1.0, z, split)     # both recordings share the shot times
    if z > 1.001:
        W, H = M.W, M.H; cw, ch = W / z, H / z; x0 = A.clamp(cx * W - cw / 2, 0, W - cw); yy0 = A.clamp(y0 - y0 / z, 0, H - ch)
        g = g.resize((W, H), Image.LANCZOS, box=(x0, yy0, x0 + cw, yy0 + ch)); y0 = (y0 - yy0) * z
    return g, y0
A.girl_frame = girl_frame

VID_END_C = P.VID_END_T + D2; LOGO_T_C = P.LOGO_T_T + D2; TOTAL = round(LOGO_T_C + 2.7, 2)
for m in (A, V): m.VID_END, m.LOGO_T, m.TOTAL = C2s(VID_END_C), C2s(LOGO_T_C), C2s(TOTAL)

def frame_at(C):
    P.CUR[0] = C; return M.compose(C2s(C))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v18o/{i:04d}.jpg"; frame_at(i / FPS).save(p, quality=95, subsampling=0); return p
def make_sfx(path):
    src = textwrap.dedent(inspect.getsource(V.make_sfx)).replace("i = max(0, int(t * SR))", "i = max(0, int(s2C(t) * SR))")
    V.s2C = s2C; exec(src, V.__dict__); V.make_sfx(path)
def audio(out):
    sfx = TMP + "/v18_sfx.wav"; make_sfx(sfx); a, b = P1
    st = "aresample=44100,aformat=channel_layouts=stereo"
    fc = (f"[0:a]{st},asplit=2[o1][o2];[o1]atrim=0:{a},asetpts=N/SR/TB[s1];"
          f"[2:a]{st},atrim={N1S[0]}:{N1S[1]},asetpts=N/SR/TB,volume=-0.3dB,afade=t=in:d=0.02,afade=t=out:st={L1 - 0.03}:d=0.03[s2];"
          f"[o2]atrim={b}:{SPL_OLD},asetpts=N/SR/TB,afade=t=out:st={SPL_OLD - b - 0.03}:d=0.03[s3];"
          f"[1:a]{st},atrim={SPL_NEW},asetpts=N/SR/TB,afade=t=in:d=0.03[s4];"
          f"[s1][s2][s3][s4]concat=n=4:v=0:a=1,apad[v];[3:a]aresample=44100[s];"
          f"[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OLD, "-i", NEW, "-i", N1, "-i", sfx, "-filter_complex", fc,
                    "-map", "[a]", "-t", str(TOTAL), out], check=True)
def run(out):
    extract(); os.makedirs(TMP + "/v18o", exist_ok=True); wav = TMP + "/v18_audio.wav"; audio(wav); n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v18o/%04d.jpg", "-i", wav,
        "-map", "0:v", "-map", "1:a", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    elif sys.argv[1] == "audio": audio(sys.argv[2])
    else:
        extract()
        for tt in sys.argv[3].split(","): frame_at(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
