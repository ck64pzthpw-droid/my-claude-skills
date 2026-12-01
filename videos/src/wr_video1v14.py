#!/usr/bin/env python3
# Video 1 v14 «120 días» (Polina 2026-12-01): the ending «Escríbenos por mensaje privado y descubre cómo hacerlo realidad»
# is replaced by Alena's ElevenLabs phrase «Escribe CASA en comentarios y te ayudamos a elegir tu casa del futuro»
# (refs/v2v7/alena-ending-v4.mp3, part B). Her face is not shown over the new words (lips don't match): the picture
# stays full screen, then the darkened sunset house with our logo. No button.
import os, sys, subprocess
from multiprocessing import Pool
import wr_video1v13 as P
from wr_video1v13 import A, V, M, L, TMP, FPS, src_t
from wr15_luban import lerp
from wr_style import prog, ease_io

END_MP3 = V.HERE + "/refs/v2v7/alena-ending-v4.mp3"; B_SEG = (1.95, 7.0)
S0 = 45.55                                                # source time where «Escríbenos…» used to start
OFF = S0 - B_SEG[0]
_wb = [("Escribe", 2.05), ("CASA", 2.75), ("en", 3.10), ("comentarios", 3.30), ("y", 4.33), ("te", 4.45), ("ayudamos", 4.60),
       ("a", 5.12), ("elegir", 5.20), ("tu", 5.72), ("casa", 5.95), ("del", 6.42), ("futuro", 6.62)]
i = [w for w, _ in A.WL].index("Escríbenos")
A.WL[i:] = [(w, round(x + OFF, 2)) for w, x in _wb]
A.CH_TXT[-2:] = ["Escribe / =CASA / en comentarios", "y te ayudamos / =a elegir", "tu casa / =del futuro"]
VID_END = round(OFF + 6.92 + 0.25, 2); LOGO_T = VID_END + 0.22; TOTAL = LOGO_T + 2.75
for m in (A, V): m.VID_END, m.LOGO_T, m.TOTAL = VID_END, LOGO_T, TOTAL
V.CTA_T = 1e6                                             # no button (Polina)
L.CHUNKS = V.build_chunks(); L.CHUNKS[-1].end = VID_END; M._centre_lines()
A.EDGE[:] = [e for e in A.EDGE if not (45.0 < e[0] < 60)]  # stays full screen from 33.38 to the end: no lip-sync over new words
V.SCENES[:] = [(a, S0 if f is P.sc_3m_early else b, f) if b > S0 and f is not M.sc_cta else ((S0 if f is M.sc_cta else a), b, f) for a, b, f in V.SCENES]
def end_photo(t):                                         # sunset house: slow pan from the rock to the house, from «Escribe CASA»
    x = lerp(340, 1520, ease_io(prog(t, S0, 5.6)))
    return M.END_BIG.crop((int(x), 0, int(x) + M.W, M.H)).convert("RGBA")
M.end_photo = end_photo
import inspect, textwrap                                  # the ending photo is full screen from S0 (was 48.4); subtitles keep the cover position
exec(textwrap.dedent(inspect.getsource(M.compose)).replace("t < 48.4: pf = centred", f"t < {S0}: pf = centred"), M.__dict__)
exec(textwrap.dedent(inspect.getsource(M.draw_subs)).replace("if t < 48.4 else 0", "if t < 1e9 else 0"), M.__dict__)
L.draw_subs = M.draw_subs
TOTAL_OUT = TOTAL + P.D1 + P.D2

def audio(out):
    sfx = TMP + "/v14_sfx_src.wav"; V.make_sfx(sfx)
    a, b = P.P1; c, d = P.P2; N1, N2, L1, L2 = P.N1, P.N2, P.L1, P.L2; LB = B_SEG[1] - B_SEG[0]
    fc = (f"[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=3[o1][o2][o3];"
          f"[o1]atrim=0:{a},asetpts=N/SR/TB[s1];[o2]atrim={b}:{c},asetpts=N/SR/TB[s3];[o3]atrim={d}:{S0},asetpts=N/SR/TB,afade=t=out:st={S0 - d - 0.03}:d=0.03[s5];"
          f"[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim={N1[0]}:{N1[1]},asetpts=N/SR/TB,volume=-0.3dB,afade=t=in:d=0.02,afade=t=out:st={L1 - 0.03}:d=0.03[s2];"
          f"[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim={N2[0]}:{N2[1]},asetpts=N/SR/TB,volume=-1.5dB,afade=t=in:d=0.02,afade=t=out:st={L2 - 0.03}:d=0.03[s4];"
          f"[4:a]aresample=44100,aformat=channel_layouts=stereo,atrim={B_SEG[0]}:{B_SEG[1]},asetpts=N/SR/TB,volume=-1.5dB,afade=t=in:d=0.02,afade=t=out:st={LB - 0.04}:d=0.04[s6];"
          f"[s1][s2][s3][s4][s5][s6]concat=n=6:v=0:a=1,apad[v];"
          f"[3:a]aresample=44100,asplit=3[f1][f2][f3];"
          f"[f1]atrim=0:{b},asetpts=N/SR/TB,apad=pad_dur={P.D1}[g1];[f2]atrim={b}:{d},asetpts=N/SR/TB,apad=pad_dur={P.D2}[g2];"
          f"[f3]atrim={d},asetpts=N/SR/TB[g3];[g1][g2][g3]concat=n=3:v=0:a=1[s];"
          f"[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.SRC, "-i", P.NEW1, "-i", P.NEW2, "-i", sfx, "-i", END_MP3, "-filter_complex", fc,
                    "-map", "[a]", "-t", str(TOTAL_OUT), out], check=True)

def _frame(i):
    if not A.GIRL: M.extract()
    p = f"{TMP}/v14o/{i:04d}.jpg"; M.compose(src_t(i / FPS)).save(p, quality=95, subsampling=0); return p
def run(out):
    import shutil; shutil.rmtree(TMP + "/v14o", ignore_errors=True)
    M.extract(); os.makedirs(TMP + "/v14o", exist_ok=True); wav = TMP + "/v14_audio.wav"; audio(wav)
    n = int(round(TOTAL_OUT * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v14o/%04d.jpg", "-i", wav,
        "-map", "0:v", "-map", "1:a", "-t", str(TOTAL_OUT), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    else:
        M.extract()
        for tt in sys.argv[3].split(","): M.compose(src_t(float(tt))).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
