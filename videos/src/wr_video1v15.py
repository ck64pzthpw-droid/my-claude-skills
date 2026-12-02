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

# v15.1 (Polina): real footage starts earlier and runs longer, one picture per phrase, no generated factory photos after the first
def sc_real(t):                                           # 9.7 - 19.3 «se fabrican en fábrica … y llegan a tu parcela completamente terminadas…»
    fr = V.GROUND.copy()
    V.label_swap(fr, [(10.0, "Fabricadas en fábrica"), (14.83, "Llega a tu parcela"), (16.3, "Completamente terminada")], t)
    c = V.wipe_seq(V.card_img(M.FACTORY_HALL, 1.03 + 0.05 * prog(t, 9.9, 2.0)),
                   [(11.75, V.card_img(clip("walk", max(0, t - 11.75) * 0.8)))], t)   # v15.2: no wrapping clip, the walk-through straight away
    V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 9.9, 0.5)))
    return fr
# v15.3 (Polina): up to «totalmente terminada» the visuals stay as in v14 (factory photos, plot drawing, «sin obras»…)
# V.SCENES[:] = [(a, b, sc_real) if f in (M.sc_factory, M.sc_plot) else (a, b, f) for a, b, f in V.SCENES]
V.WM_POS = (V.WM_POS[0], 150)                             # v15.1: watermark lower (Instagram covers the very top), clear of her head

_ph = lambda f, cy: L.cover(V.HERE + "/refs/v15/" + f, V.CWD * 2, V.CHD * 2, 0.5, cy)
V.INTERIORS[:] = [_ph("interior_kitchen_sign.jpg", 0.45), _ph("interior_sofa_kitchen.jpg", 0.5), _ph("interior_sofa_kitchen.jpg", 0.5)]   # v15.2: Polina's photos
V.FACTS[:] = ["Llave en mano"]                            # the real house: no model / m² claims under it
src90 = textwrap.dedent(inspect.getsource(V.sc_90))
a = src90.index("        c = wipe_seq("); b = src90.index("        r = show_card(")
src90 = src90[:a] + ("        c = wipe_seq(card_img(INTERIORS[0], 1.02 + 0.05 * prog(t, 27.7, 3.2)),\n"
                     "                     [(29.1, card_img(INTERIORS[1], 1.02 + 0.04 * prog(t, 29.1, 1.9)))], t)\n") + src90[b:]
V.CURT = lambda ts: clip("curt", ts)
exec(src90, V.__dict__)
V.SCENES[:] = [(a_, b_, V.sc_90 if f.__name__ == "sc_90" else f) for a_, b_, f in V.SCENES]

_cmp = M.compose                                          # v15.1: the house card dissolves into the full-screen sunset (was a jump at 45-46 s)
def compose(t):
    S0 = Q.S0
    if S0 - 0.45 <= t < S0 + 0.5:                         # v15.4 (Polina): no double exposure — the card fades to our ground, then the house fades in
        g = V.GROUND.copy().convert("RGBA"); g.alpha_composite(V.WM, (V.WM_POS[0], int(V.WM_POS[1]))); g = g.convert("RGB")
        if t < S0 - 0.05: return Image.blend(_cmp(t).convert("RGB"), g, ease_io(prog(t, S0 - 0.45, 0.4)))
        return Image.blend(g, _cmp(max(t, S0)).convert("RGB"), ease_io(prog(t, S0 - 0.05, 0.55)))
    return _cmp(t)
M.compose = compose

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
