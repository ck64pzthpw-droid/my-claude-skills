#!/usr/bin/env python3
# Video 1 v15 «120 días» (Polina 2026-12-02): real footage of our first house instead of generated pictures.
#   «y llegan a tu parcela»                  -> the finished house being wrapped for transport
#   «completamente terminadas, listas…»      -> walk-through: WhiteRoom sign -> kitchen with island
#   «totalmente terminada»                   -> real living room with the skylight (photo)
#   «y lista para entrar a vivir»            -> curtains opening onto the window
# Frames of Polina's clips are cut to the card band and upscaled into TMP/rc/{wrap,walk,curt} (see extract_real()).
import os, sys, glob, subprocess, inspect, textwrap
from PIL import Image
import wr_video1v14 as Q
from wr_video1v14 import A, V, M, L, TMP, FPS, src_t
from wr_style import prog, ease_out, ease_io

UP = os.environ.get("RC_UPLOADS", "/root/.claude/uploads/adf35f65-765d-51d1-a166-8dce6c2c2d61")
RC = TMP + "/rc"
CLIPS = {"wrap": ("797f6186", 0, 13, 430), "walk": ("cec758d9", 0, 6, 230), "curt": ("2bbd1a99", 6, 20, 250)}
def extract_real():
    for k, (u, a, b, y) in CLIPS.items():
        d = f"{RC}/{k}"
        if glob.glob(d + "/f_*.jpg"): continue
        os.makedirs(d, exist_ok=True); src = glob.glob(f"{UP}/{u}-*.mp4")[0]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", src, "-vf",
                        f"fps=25,crop=464:294:0:{y},scale=1800:-2:flags=lanczos,unsharp=5:5:0.6", "-q:v", "2", d + "/f_%04d.jpg"], check=True)
_fc = {}
def clip(k, ts):
    fs = sorted(glob.glob(f"{RC}/{k}/f_*.jpg")); i = int(max(0, min(len(fs) - 1, ts * 25)))
    if (k, i) not in _fc: _fc.clear() if len(_fc) > 40 else None; _fc[(k, i)] = Image.open(fs[i]).convert("RGB")
    return _fc[(k, i)]

def sc_plot(t):                                           # 15.6 - 19.3 «y llegan a tu parcela completamente terminadas, listas para instalar»
    fr = V.GROUND.copy()
    V.label_swap(fr, [(15.65, "Llega a tu parcela"), (17.0, "Completamente terminada")], t)
    c = V.wipe_seq(V.card_img(clip("wrap", 6.0 + (t - 15.6))), [(17.0, V.card_img(clip("walk", max(0, t - 16.9))))], t)
    V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 15.45, 0.4)))
    return fr
V.SCENES[:] = [(a, b, sc_plot if f is M.sc_plot else f) for a, b, f in V.SCENES]

LIVING = L.cover(V.HERE + "/refs/v15/interior_living.jpg", V.CWD * 2, V.CHD * 2, 0.5, 0.55)
V.INTERIORS[:] = [LIVING, LIVING, LIVING]
V.FACTS[:] = ["Llave en mano"]                            # the real house: no model / m² claims under it
src90 = textwrap.dedent(inspect.getsource(V.sc_90))
a = src90.index("        c = wipe_seq("); b = src90.index("        r = show_card(")
src90 = src90[:a] + ("        c = wipe_seq(card_img(INTERIORS[0], 1.02 + 0.05 * prog(t, 27.7, 3.2)),\n"
                     "                     [(29.05, card_img(CURT(13.5 + (t - 29.05) * 1.5)))], t)\n") + src90[b:]
V.CURT = lambda ts: clip("curt", ts)
exec(src90, V.__dict__)
V.SCENES[:] = [(a_, b_, V.sc_90 if f.__name__ == "sc_90" else f) for a_, b_, f in V.SCENES]

def _frame(i):
    if not A.GIRL: M.extract()
    p = f"{TMP}/v14o/{i:04d}.jpg"; M.compose(src_t(i / FPS)).save(p, quality=95, subsampling=0); return p
Q._frame = _frame

if __name__ == "__main__":
    extract_real()
    if sys.argv[1] == "full": Q.run(sys.argv[2])
    else:
        M.extract()
        for tt in sys.argv[3].split(","): M.compose(src_t(float(tt))).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
