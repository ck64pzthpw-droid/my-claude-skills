#!/usr/bin/env python3
# Video 2 «domótica» v7 (Polina 2026-11-29): her new pictures and screen recording, ground in our tone #1C1A17.
#  - opening: new screen recording (Google results for modular houses, 2026-11-29), frames in TMP_DIR/recf2:
#      ffmpeg -ss 3.0 -i "Запись экрана 2026-11-29 в 16.43.04.mov" -vf "crop=2952:1436:0:0,setpts=PTS/1.3,fps=30,scale=1200:-2" -t 5.8 recf2/r_%04d.jpg
#  - 100 -> 200 m²: long capsule -> big single-storey -> two-storey (refs/v2v7, Polina's generations)
#  - interior, sci-fi control and the final "casa de tus sueños": her interiors / house
# Usage: wr_video2v7.py preview OUT_PREFIX t1,t2,...   |   wr_video2v7.py full OUT.mp4
import sys, glob
import numpy as np
from PIL import Image
from wr15_luban import W, H
import wr_style as S
import wr_alena90s as V
import wr_alena90 as A
import wr15_luban as L
import wr_video2v6 as P6
import wr_video2 as Q

INK = (29, 27, 26)   # = #1C1A17 after the H.264 conversion (encoder shifts it ~2 levels warmer); was (0x1C, 0x1A, 0x17)                                 # Polina: the dark tone used everywhere (site, buttons)
S.INK = V.INK = INK
# v7.1 (Polina): almost black, no warm cast -> flat #1C1A17, no soft light spot (it added +9 and turned brownish), faint grid only
from PIL import ImageDraw
def _flat():
    im = Image.new("RGBA", (W, H), INK + (255,)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for x in range(0, W + 1, 90): d.line([(x, 0), (x, H)], fill=(255, 255, 255, 6), width=1)
    for y in range(V.CYP % 90, H, 90): d.line([(0, y), (W, y)], fill=(255, 255, 255, 6), width=1)
    im.alpha_composite(g); return im
V.GROUND = S.GROUND = _flat()
Q.INK = INK

RP = V.HERE + "/refs/v2v7/"
Q.REC[:] = sorted(glob.glob(V.TMP + "/recf2/r_*.jpg"))
P6.CAPS = L.cover(RP + "p18-larga-bosque.png", P6.CW_ * 2, P6.CH_ * 2, 0.6, 0.6)   # v7.2: long house in a Spanish pine forest (Polina)
P6.BIG = L.cover(RP + "p14.png", P6.CW_ * 2, P6.CH_ * 2, 0.5, 0.55)       # big single-storey
P6.TWO = L.cover(RP + "p16-dos-plantas-jardin.png", P6.CW_ * 2, P6.CH_ * 2, 0.5, 0.55)   # v7.2: new two-storey
def big(name): return L.cover(RP + name, V.CWD * 2, V.CHD * 2, 0.5, 0.5)
A.INTERIORS[0] = big("p06.png")                          # "lo que te va a sorprender"
A.INTERIORS[2] = big("p08.png")                          # "está en el interior" + sci-fi control (lit wall rings)
A.HOUSE = L.cover(RP + "p09.png", V.CWD * 2, V.CHD * 2, 0.62, 0.5)   # v7.1: the whole two-storey house (Polina)
_cta = Q.sc_cta
def sc_cta(t):                                           # no push-in, so the house is never cut
    fr = V.GROUND.copy()
    V.label_swap(fr, [(47.6, "Mensaje privado"), (50.2, "La casa de tus sueños")], t)
    V.show_card(fr, V.card_img(A.HOUSE, 1.0 + 0.02 * Q.prog(t, 47.5, 5.0)), V.CARD_CY, Q.ease_out(Q.prog(t, 47.55, 0.5)))
    return fr
V.SCENES[:] = [(a, b, sc_cta if f is _cta else f) for a, b, f in V.SCENES]

# subtitles never over Alena's face and out of Instagram's bottom zone (Polina 2026-11-29, same as Video 3 v3):
# on the seam above her head in the split (she is framed ~170 px lower), under the centred design on full-screen covers
from PIL import Image
from wr15_luban import W, H, clamp, with_alpha
A.SHOTS[:] = [(s0, z, cx, y0 - round(115 / z)) for s0, z, cx, y0 in A.SHOTS]
V.SUB_CY = L.SUB_CY = 1045; SUB_COVER = 1330
L.CHUNKS = V.build_chunks(); L.CHUNKS[-1].end = Q.VID_END
def _cover_k(t):
    e = A.edge(t); e = e * V.PANEL_H / A.PANEL_H if e <= A.PANEL_H else V.PANEL_H + (H - V.PANEL_H) * (e - A.PANEL_H) / (H - A.PANEL_H)
    return clamp((e - V.PANEL_H) / (H - V.PANEL_H)), clamp(e / V.PANEL_H)
def draw_subs(layer, t):
    kc, _ = _cover_k(t); sh = int(round((SUB_COVER - V.SUB_CY) * kc)) if t < 47.5 else 0
    if sh <= 0: return Q._draw_subs(layer, t)
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); Q._draw_subs(tmp, t); layer.alpha_composite(tmp.crop((0, 0, W, H - sh)), (0, sh))
L.draw_subs = draw_subs
_y = np.arange(H, dtype=np.float32)
def _g(a):
    g = np.zeros((H, W, 4), np.uint8); g[..., :3] = INK; g[..., 3] = (np.repeat(np.clip(a, 0, 0.8)[:, None], W, 1) * 255).astype(np.uint8)
    return Image.fromarray(g, "RGBA")
GRAD0 = V.GRAD
BAND = _g(np.where(_y < 1110, 0.62, 0.62 * np.clip(1 - (_y - 1110) / 110, 0, 1) ** 1.5) * (_y >= 940))
_compose = V.compose
def compose(t):                                          # dark band under the seam only while the screen is split
    kc, ks = _cover_k(t); k = ks * (1 - clamp(kc * 5))
    g = GRAD0.copy(); g.alpha_composite(with_alpha(BAND, k)); V.GRAD = g
    return _compose(t)
V.compose = compose

if __name__ == "__main__":
    if sys.argv[1] == "full": Q.run(sys.argv[2])
    else:
        Q.extract()
        for tt in sys.argv[3].split(","): V.compose(float(tt)).convert("RGB").save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
