#!/usr/bin/env python3
# Video 2 «domótica» v6 (Polina 2026-11-28): general fixes from Video 1 v13 + houses from our presentation.
#  - lower third: "Alena" + "WHITEROOM GROUP" only (no job title); logo v4 (white, no background)
#  - "casas amplias de 100 e incluso 200 m²": the line-art volume is replaced by our real models from
#    «All product presa»: a long capsule -> the big single-storey house -> the two-storey house (placeholders, Polina
#    will generate more). The m² counter stays.
# Needs TMP_DIR/recf frames of Polina's screen recording (see promo-videos memory) and video2_src.mp4 (= lipsinc2.mp4).
# Usage: wr_video2v6.py preview OUT_PREFIX t1,t2,...   |   wr_video2v6.py full OUT.mp4
import sys, io
import cairosvg
from PIL import Image
import wr15_luban as L
import wr_alena90s as V
import wr_style as S
import wr_video2 as Q
from wr_style import MF, text, put, eyebrow
from wr15_luban import W, H, GOLD, clamp, prog, ease_out, ease_io, lerp, with_alpha

HERE = V.HERE; X0, EY = V.X0, V.EY
V.LT_TAG = "WHITEROOM GROUP"
def _logo(w):
    png = cairosvg.svg2png(url=HERE + "/refs/wr_logo_v4.svg", output_width=w * 2)
    im = Image.open(io.BytesIO(png)).convert("RGBA"); m = im.width // 60
    pad = Image.new("RGBA", (im.width + 2 * m, im.height + 2 * m), (0, 0, 0, 0)); pad.alpha_composite(im, (m, m))
    return pad.resize((w, round(pad.height * w / pad.width)), Image.LANCZOS)
V.WM = with_alpha(_logo(280), 0.92); V.WM_POS = ((W - V.WM.width) // 2, 84)
V.END_LOGO = _logo(600)

CW_, CH_ = 820, 500
RP = HERE + "/refs/v2v6/"
CAPS = L.cover(RP + "capsula-larga-olivos.png", CW_ * 2, CH_ * 2, 0.5, 0.55)
BIG = L.cover(RP + "casa-grande-olivos.png", CW_ * 2, CH_ * 2, 0.5, 0.5)
TWO = L.cover(RP + "dos-plantas-olivos.png", CW_ * 2, CH_ * 2, 0.5, 0.45)
def ci(img, z): return L.zoom(img, z).resize((CW_, CH_), Image.LANCZOS).convert("RGBA")

def sc_size(t):                                       # 7.7 - 13.8 "construimos casas amplias de 100 e incluso 200 m²"
    fr = V.GROUND.copy(); dy_ = Q.DY(t); eyebrow(fr, "Casas amplias", X0, EY + dy_ * 0.5, prog(t, 7.8, 0.45))
    k1 = ease_io(prog(t, 10.2, 0.8)); k2 = ease_io(prog(t, 11.4, 0.9))
    m2 = int(round(lerp(0, 100, k1) + 100 * k2))
    ny = EY + 34 + dy_ * 0.5
    if k1 > 0:                                        # big thin number on the alignment line
        n = text(str(m2), MF(200, 130), GOLD + (255,), -3); u = text("m²", MF(300, 44), (255, 255, 255, 255))
        put(fr, n, X0 - 6, ny, ease_out(k1)); put(fr, u, X0 + text("200", MF(200, 130), GOLD, -3).width + 6, ny + n.height - u.height - 26, ease_out(k1))
    c = L.wipe(ci(CAPS, 1.03 + 0.04 * prog(t, 7.9, 2.2)), ci(BIG, 1.02 + 0.04 * prog(t, 9.6, 2.0)), ease_io(prog(t, 9.6, 0.6)) * (CW_ + 80), 80, line=t < 10.25)
    kt = ease_io(prog(t, 11.45, 0.6))
    if kt > 0: c = L.wipe(c, ci(TWO, 1.02 + 0.05 * prog(t, 11.45, 2.3)), kt * (CW_ + 80), 80, line=kt < 1)
    cy = ny + 175 + CH_ / 2 if k1 > 0 else EY + 62 + CH_ / 2 + dy_ * 0.5
    cy = lerp(EY + 62 + CH_ / 2 + dy_ * 0.5, ny + 175 + CH_ / 2, k1)
    ka = ease_out(prog(t, 7.9, 0.5))
    if ka > 0: S.frame_card(fr, c, W / 2, cy + (1 - ka) * 24, CW_, CH_, ka)
    return fr

# v6 (Polina): Alena moved up and down too often. Fewer, longer moves: split from 0.65 s (lower third over the split),
# neighbouring cuts share one full-screen picture (30.73 alone; 41.30 + 43.97 together)
import wr_alena90 as A
A.EDGE[:] = [(0.0, 0), (0.25, 0), (0.65, 1), (7.7, 1), (8.15, 2), (9.95, 2), (10.4, 1), (15.1, 1), (15.48, 2), (25.2, 2), (25.6, 1),
             (30.2, 1), (30.5, 2), (33.0, 2), (33.35, 1), (40.95, 1), (41.2, 2), (44.3, 2), (44.65, 1), (52.3, 1), (52.65, 2), (99, 2)]
# full screen: the whole design slides to the centre of the frame (instead of each scene moving itself)
import numpy as np
Q.DY = lambda t: 0.0
_panel = V.panel; COVER_DY = 300
_FADE = np.clip(np.arange(H, dtype=np.float32) / 90, 0, 1)
def panel(t):
    pf = _panel(t); e = A.edge(t); e = e * V.PANEL_H / A.PANEL_H if e <= A.PANEL_H else lerp(V.PANEL_H, H, (e - A.PANEL_H) / (H - A.PANEL_H))
    dy = int(round(COVER_DY * clamp((e - V.PANEL_H) / (H - V.PANEL_H))))
    if dy <= 0 or t >= 47.5: return pf
    sh = pf.crop((0, 0, W, H - dy)); sh.putalpha(Image.fromarray((_FADE[:H - dy, None].repeat(W, 1) * 255).astype(np.uint8)))
    out = V.GROUND.copy().convert("RGBA"); out.alpha_composite(sh, (0, dy)); return out
V.panel = panel
V.SCENES[:] = [(a, b, sc_size if f is Q.sc_size else f) for a, b, f in V.SCENES]

if __name__ == "__main__":
    if sys.argv[1] == "full": Q.run(sys.argv[2])
    else:
        Q.extract()
        for tt in sys.argv[3].split(","): V.compose(float(tt)).convert("RGB").save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
