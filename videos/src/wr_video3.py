#!/usr/bin/env python3
# Video 3 «Lista de verdad»: Alena (lip-sync video3_src.mp4, 25 fps, 46.04 s) lists 5 things already done when the house
# arrives. Text transcribed from the audio (Whisper small, sherpa-onnx) 2026-11-28.
# Engine: wr_video5 / wr_video1v6 (style v2). Polina 2026-11-28: few layout moves (long full-screen covers, design centred),
# cover every jump cut (3.4 12.28 23.2 33.44 44.16) and the hand gestures right after each cut, drawn graphics in one style.
# Usage: wr_video3.py preview OUT_PREFIX t1,t2,...   |   wr_video3.py full OUT.mp4
import os, sys, math, glob, re, subprocess, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import wr_video5 as F                                   # logo v4, CTA bubble, music; everything below overrides it
import wr15_luban as L
import wr_alena90 as A
import wr_alena90s as V
import wr_video1v6 as M
import wr_style as S
import music
from wr_style import MF, text, put, pill, eyebrow, hair, INK, LINE
from wr15_luban import W, H, GOLD, SS, clamp, prog, ease_out, ease_io, lerp, with_alpha, ss_canvas, ss_done

HERE, TMP, FPS = V.HERE, V.TMP, 25
RV = HERE + "/refs/v3/"
CWD, CHD, X0, EY = V.CWD, V.CHD, V.X0, V.EY

A.SRC = HERE + "/video3_src.mp4"; A.FPS = FPS
V.VID_END = VID_END = 46.0; V.LOGO_T = LOGO_T = 46.35; V.TOTAL = TOTAL = 49.35
V.LT = (-10, -9); V.CTA_T = 99

# presenter framing per shot (she is full-length in the source: zoom 1.5 in the split, row ~70 px above her head)
A.SHOTS[:] = [(0.0, 1.5, 0.5, 317), (3.4, 1.7, 0.5, 490), (12.28, 1.5, 0.5, 322), (23.2, 1.5, 0.5, 347),
              (33.44, 1.5, 0.5, 287), (44.16, 1.5, 0.48, 287)]   # v3: her head ~170 px under the seam, room for subtitles
# 0 = Alena full screen, 1 = split, 2 = picture full screen. 8 moves in 46 s (Polina: not every second)
A.EDGE[:] = [(0.0, 0), (0.3, 0), (0.7, 1), (2.95, 1), (3.2, 2), (6.0, 2), (6.35, 0),    # cut 3.4 + walk-in
             (9.2, 0), (9.55, 2), (14.2, 2), (14.55, 1),                                 # «Uno» + cut 12.28 + gesture
             (22.6, 1), (22.9, 2), (34.55, 2), (34.9, 1),                                # cuts 23.2, 33.44 + hand gestures
             (41.6, 1), (41.9, 2), (99, 2)]                                              # cut 44.16 -> CTA -> logo

# ---------------------------------------------------------------- words (syllable-weighted inside each spoken segment)
SEG = [(0.00, 6.20, "Una casa cápsula modular de White Room Group llega a tu terreno lista para vivir desde el primer día."),
       (6.51, 9.30, "Y cuando decimos lista, es lista de verdad."),
       (9.69, 10.05, "Uno."), (10.36, 14.24, "Cocina y baño ya montados, ni un solo día de obra dentro."),
       (14.59, 15.12, "Dos."), (15.34, 19.06, "Agua, saneamiento y electricidad ya instalados por dentro."),
       (19.39, 19.84, "Tres."), (20.08, 22.37, "Casa inteligente y clima incluidos,"),
       (22.55, 23.55, "fresca en verano,"), (23.74, 24.76, "cálida en invierno."),
       (25.07, 25.51, "Cuatro."), (25.74, 28.02, "Doble aislamiento y vidrio LOW-E."),
       (28.26, 31.30, "La temperatura se mantiene y el ruido se queda fuera."),
       (31.62, 32.13, "Cinco."), (32.36, 37.68, "Por fuera, aluminio de grado aeronáutico, con un acabado que el sol y la lluvia no marcan."),
       (37.98, 41.87, "Y todo esto puede estar en tu terreno en tan solo cuatro meses."),
       (42.08, 45.84, "Escribe «CASA» en comentarios y te ayudamos a elegir la tuya.")]
WL = []
for a, b, s in SEG:
    ws = s.split(); wt = [F.syl(w) for w in ws]; tot = sum(wt); acc = 0
    for w, x in zip(ws, wt): WL.append((w, round(a + (b - a) * acc / tot, 2))); acc += x
A.WL[:] = WL
A.CH_TXT[:] = ["Una casa cápsula / =modular", "de White Room Group / llega a / =tu terreno", "lista para vivir / =desde el primer día.",
    "Y cuando decimos / =lista,", "es lista / =de verdad.", "=Uno.", "Cocina y baño / =ya montados,", "ni un solo día / =de obra dentro.",
    "=Dos.", "Agua, saneamiento / =y electricidad", "ya instalados / =por dentro.", "=Tres.", "Casa inteligente / =y clima incluidos,",
    "fresca / =en verano,", "cálida / =en invierno.", "=Cuatro.", "Doble aislamiento / =y vidrio LOW-E.", "La temperatura / =se mantiene",
    "y el ruido / =se queda fuera.", "=Cinco.", "Por fuera, / =aluminio", "de grado / =aeronáutico,", "con un acabado / que el sol / =y la lluvia",
    "=no marcan.", "Y todo esto / puede estar / =en tu terreno", "en tan solo / =cuatro meses.",
    "Escribe / =«CASA»", "en comentarios / y te ayudamos", "a elegir / =la tuya."]
assert sum(len(c.replace("/", " ").replace("=", " ").split()) for c in A.CH_TXT) == len(WL)
# v3 (Polina 2026-11-29): subtitles never over her face and not in Instagram's bottom zone -> on the seam, above her head
V.SUB_CY = L.SUB_CY = 1045
def _g(a):
    g = np.zeros((H, W, 4), np.uint8); g[..., :3] = INK; g[..., 3] = (np.repeat(np.clip(a, 0, 0.8)[:, None], W, 1) * 255).astype(np.uint8)
    return Image.fromarray(g, "RGBA")
_y = np.arange(H, dtype=np.float32)
GRAD0 = _g(np.clip((300 - _y) / 300, 0, 1) * 0.35 + np.clip((_y - 1300) / 620, 0, 1) ** 1.2 * 0.45)
BAND = _g(np.where(_y < 1110, 0.62, 0.62 * np.clip(1 - (_y - 1110) / 110, 0, 1) ** 1.5) * (_y >= 940))   # split only
_compose = M.compose
def compose(t):                                          # the band under the seam exists only while the screen is split
    k = clamp(M.screen_edge(t) / V.PANEL_H) if M.screen_edge(t) <= V.PANEL_H else clamp(1 - (M.screen_edge(t) - V.PANEL_H) / 200)
    g = GRAD0.copy(); g.alpha_composite(with_alpha(BAND, k)); V.GRAD = g
    return _compose(t)
M.compose = compose
L.CHUNKS = V.build_chunks(); L.CHUNKS[-1].end = VID_END
M._centre_lines()
M.SUB_COVER[:] = [(0, 1330), (99, 1330)]

def T(word, after=0.0):                                  # time of a spoken word (first match at/after `after`)
    for w, t in WL:
        if t >= after and w.lower().strip(".,«»").startswith(word.lower()): return t
    raise KeyError(word)

# ---------------------------------------------------------------- photos (placeholders until Polina sends her visuals)
def card(name, w=CWD, h=CHD, cx=0.5, cy=0.5): return L.cover(RV + name, w * 2, h * 2, cx, cy)
HOUSE = card("casa13-olivos.png", cx=0.5, cy=0.55)
HW, HH = 440, CHD
KITCHEN = card("k70-kitchen.jpg", HW, HH, 0.5, 0.55)
BATH = card("s70-bath.jpg", HW, HH, 0.45, 0.5)
FACADE = card("s70-white.jpg", cx=0.5, cy=0.4)                # the dated corner is cropped away by the zoom below
_e = Image.open(RV + "casa13-olivos.png").convert("RGB")
END_BIG = _e.resize((round(_e.width * H / _e.height), H), Image.LANCZOS)
def end_photo(t):
    x = lerp(END_BIG.width - W, (END_BIG.width - W) * 0.35, ease_io(prog(t, 45.3, 4.0)))
    return END_BIG.crop((int(x), 0, int(x) + W, H)).convert("RGBA")
M.end_photo = end_photo

def cardk(img, z=1.0, cx=0.5, cy=0.5): return V.card_img(img, z, cx, cy)

# ---------------------------------------------------------------- drawn elements (gold line art, one style)
def layer(): return ss_canvas(W, H)
def done(fr, lay, a=1.0): fr.alpha_composite(with_alpha(ss_done(lay, W, H), a) if a < 1 else ss_done(lay, W, H))
def path_k(pts, k):
    """the first k (0..1) of a polyline, by length"""
    if k >= 1: return pts
    ls = [math.dist(p, q) for p, q in zip(pts, pts[1:])]; L_ = sum(ls) * max(0, k); out = [pts[0]]
    for (p, q), l in zip(zip(pts, pts[1:]), ls):
        if L_ >= l: out.append(q); L_ -= l
        else: out.append((lerp(p[0], q[0], L_ / l), lerp(p[1], q[1], L_ / l))); break
    return out
def arrow_head(d, p, q, col, a, sz=16, w=2.4):
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    for s_ in (-1, 1):
        hair(d, [q, (q[0] - sz * math.cos(ang + s_ * 0.5), q[1] - sz * math.sin(ang + s_ * 0.5))], col, a, w)
def badge(fr, cx, cy, k, sz=64):
    if k > 0: b = L.check_badge(sz, k); fr.alpha_composite(b, (int(cx - sz / 2), int(cy - sz / 2)))

def icon(d, kind, cx, cy, r, a=1.0, col=GOLD):
    """small line icons: drop, pipe, bolt, sun, snow, house"""
    s = r / 30
    if kind == "drop":
        pts = [(cx + 18 * s * math.sin(u) * (1 - math.cos(u)) / 1.2, cy + 8 * s - 22 * s * math.cos(u)) for u in np.linspace(0, 2 * math.pi, 40)]
        hair(d, pts, col, a, 2.4)
    elif kind == "pipe":
        hair(d, [(cx - 20 * s, cy - 6 * s), (cx + 6 * s, cy - 6 * s), (cx + 6 * s, cy + 18 * s)], col, a, 2.4)
        hair(d, [(cx - 20 * s, cy + 6 * s), (cx - 6 * s, cy + 6 * s), (cx - 6 * s, cy + 18 * s)], col, a, 2.4)
        hair(d, [(cx - 20 * s, cy - 10 * s), (cx - 20 * s, cy + 10 * s)], col, a, 2.4)
    elif kind == "bolt":
        hair(d, [(cx + 6 * s, cy - 22 * s), (cx - 10 * s, cy + 2 * s), (cx + 4 * s, cy + 2 * s), (cx - 6 * s, cy + 22 * s)], col, a, 2.6)
    elif kind == "sun":
        hair(d, [(cx + 10 * s * math.cos(u), cy + 10 * s * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 30)], col, a, 2.4)
        for i in range(8):
            u = i * math.pi / 4; hair(d, [(cx + 16 * s * math.cos(u), cy + 16 * s * math.sin(u)), (cx + 24 * s * math.cos(u), cy + 24 * s * math.sin(u))], col, a, 2.4)
    elif kind == "snow":
        for i in range(3):
            u = i * math.pi / 3 + math.pi / 2; dx, dy = 22 * s * math.cos(u), 22 * s * math.sin(u)
            hair(d, [(cx - dx, cy - dy), (cx + dx, cy + dy)], col, a, 2.4)
            for sg in (-1, 1):
                ex, ey = cx + sg * dx * 0.6, cy + sg * dy * 0.6
                for v in (-0.6, 0.6):
                    hair(d, [(ex, ey), (ex + sg * 7 * s * math.cos(u + v), ey + sg * 7 * s * math.sin(u + v))], col, a, 2.0)

# the checklist rail: five numbered dots under the design; a dot fills when its point is said
ITEMS_T = []                                             # filled after the timings are known
def rail(fr, t, y=918, a=1.0):
    if a <= 0: return
    lay, d = layer(); n = 5; gap = 92; x0 = W / 2 - gap * 2
    hair(d, [(x0, y), (x0 + gap * 4, y)], LINE, 0.16 * a, 1.2)
    cur = max([i for i, t0 in enumerate(ITEMS_T) if t >= t0] or [-1])
    kk = ease_io(prog(t, ITEMS_T[cur], 0.5)) if cur >= 0 else 0
    if cur > 0: hair(d, [(x0, y), (x0 + gap * (cur - 1 + kk), y)], GOLD, a, 2.2)
    for i in range(n):
        x = x0 + gap * i; r = 9
        on = i < cur or (i == cur)
        if on: d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=GOLD + (int(255 * a),))
        else: d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=INK + (255,), outline=LINE + (int(80 * a),), width=2 * SS)
        if i == cur:
            rr = r + 7 + 3 * math.sin(t * 5); d.ellipse([(x - rr) * SS, (y - rr) * SS, (x + rr) * SS, (y + rr) * SS], outline=GOLD + (int(150 * a),), width=2 * SS)
    done(fr, lay)

def big_num(fr, n, t0, t1, t):                          # the spoken number "Uno/Dos/..." as a huge gold numeral
    k = ease_out(prog(t, t0 - 0.1, 0.35)) * (1 - ease_io(prog(t, t1, 0.3)))
    if k <= 0: return
    im = text(str(n), MF(300, 420), GOLD + (255,), -6)
    sc = 0.9 + 0.1 * k; im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    put(fr, im, W / 2, 600 - im.height / 2 + (1 - k) * 30, k, "mt")

def heading(fr, n, title, t0, t, t1=1e9):
    k = prog(t, t0, 0.45) * (1 - ease_io(prog(t, t1, 0.3)))
    if k > 0: eyebrow(fr, f"0{n}  ·  {title}", W / 2, EY + 10, k, center=True)

# ---------------------------------------------------------------- scenes
def sc_arrive(t):                                        # 0 - 6.35 the house arrives on your plot, ready to live in
    fr = V.GROUND.copy()
    V.label_swap(fr, [(0.5, "Casa cápsula modular"), (T("llega") - 0.1, "Llega a tu terreno"), (T("lista") - 0.1, "Lista para vivir")], t)
    z = 1.04 + 0.07 * prog(t, 0.6, 5.8)
    r = V.show_card(fr, cardk(HOUSE, z, 0.5, 0.55), V.CARD_CY, ease_out(prog(t, 0.6, 0.45)))
    if not r: return fr
    x0, y0 = r[0], r[1]
    # dashed plot outline drawn around the house on «tu terreno»
    kp = ease_io(prog(t, T("terreno") - 0.2, 0.9))
    if kp > 0:
        lay, d = layer(); m = 26
        box = [(x0 + m, y0 + CHD * 0.52), (x0 + CWD - m, y0 + CHD * 0.52), (x0 + CWD - m, y0 + CHD - m), (x0 + m, y0 + CHD - m), (x0 + m, y0 + CHD * 0.52)]
        hair(d, path_k(box, kp), GOLD, 0.95, 2.4, dash=12); done(fr, lay)
    # «desde el primer día»: check + pill
    kb = prog(t, T("lista") + 0.1, 0.6); badge(fr, x0 + CWD - 60, y0 + 60, kb, 72)
    kd = ease_out(prog(t, T("desde"), 0.45))
    if kd > 0: put(fr, pill("Desde el primer día", MF(600, 30), (20, 20, 22, 255), GOLD + (255,), (26, 12)), W / 2, y0 + CHD + 34 + (1 - kd) * 12, kd, "mm")
    return fr

def sc_kitchen(t):                                       # 9.2 - 14.55 «Uno»: kitchen and bathroom already fitted
    fr = V.GROUND.copy(); t1 = T("Uno")
    big_num(fr, 1, t1, T("Cocina") - 0.05, t)
    heading(fr, 1, "Cocina y baño", T("Cocina") - 0.1, t)
    cy = V.CARD_CY; gap = 20
    for i, (img, name, tk) in enumerate(((KITCHEN, "Cocina", T("Cocina")), (BATH, "Baño", T("baño")))):
        k = ease_out(prog(t, tk - 0.05, 0.45))
        if k <= 0: continue
        cx = W / 2 + (i - 0.5) * (HW + gap)
        S.frame_card(fr, L.zoom(img, 1.03 + 0.05 * prog(t, tk, 4)).resize((HW, HH), Image.LANCZOS), cx, cy + (1 - k) * 24, HW, HH, k)
        put(fr, pill(name, MF(600, 28), (20, 20, 22, 255), (255, 255, 255, 240), (22, 10)), cx - HW / 2 + 26, cy - HH / 2 + 26, k)
        badge(fr, cx + HW / 2 - 50, cy - HH / 2 + 50, prog(t, T("montados") + 0.15 * i, 0.6), 60)
    # «ni un solo día de obra dentro»: 0 días de obra
    k0 = ease_out(prog(t, T("ni"), 0.45))           # a dark pill across the bottom of both photos
    if k0 > 0:
        n0 = text("0", MF(600, 46), GOLD + (255,)); tx = text("días de obra dentro", MF(500, 30), (255, 255, 255, 240))
        pw, ph = n0.width + 16 + tx.width + 60, 76; pl, d = ss_canvas(pw, ph)
        d.rounded_rectangle([0, 0, pw * SS - 1, ph * SS - 1], ph / 2 * SS, fill=(20, 20, 22, 235), outline=GOLD + (200,), width=2 * SS)
        pl = ss_done(pl, pw, ph); pl.alpha_composite(n0, (30, (ph - n0.height) // 2 - 4)); pl.alpha_composite(tx, (30 + n0.width + 16, (ph - tx.height) // 2))
        put(fr, pl, W / 2, cy + HH / 2 - 30 + (1 - k0) * 12, k0, "mm")
    return fr

UTIL = [("Agua", "drop", "Agua"), ("Saneamiento", "pipe", "saneamiento"), ("Electricidad", "bolt", "electricidad")]
def sc_utils(t):                                         # 14.2 - 22.75 «Dos»: water, drainage, electricity inside
    fr = V.GROUND.copy()
    big_num(fr, 2, T("Dos"), T("Agua") - 0.1, t)
    heading(fr, 2, "Instalaciones", T("Agua") - 0.1, t)
    if t < T("Agua") - 0.2: return fr
    o = (600, 470); s = 40
    S.iso_box(fr, o, s, (11.4, 3.4, 3.3), k_draw=ease_out(prog(t, T("Agua") - 0.2, 0.9)), k_gold=ease_io(prog(t, T("instalados"), 0.6)))
    P = lambda x, y, z: S.iso(x, y, z, o, s)
    lay, d = layer(); fx = 110
    for i, (name, ic, word) in enumerate(UTIL):
        tw0 = T(word); k = ease_out(prog(t, tw0 - 0.1, 0.4))
        if k <= 0: continue
        ry = 470 + i * 140; cx = fx + 40
        d.ellipse([(cx - 38) * SS, (ry - 38) * SS, (cx + 38) * SS, (ry + 38) * SS], outline=GOLD + (int(255 * k),), width=2 * SS)
        icon(d, ic, cx, ry, 26, k)
        tgt = P(1.6 + i * 2.6, 3.4, 0.5 + i * 0.6)
        pts = [(cx + 40, ry), (tgt[0] - 40, ry), tgt]
        kl = ease_io(prog(t, tw0 + 0.1, 0.7)); pp = path_k(pts, kl)
        hair(d, pp, GOLD, 0.95, 2.2, dash=None)
        if kl >= 1:
            d.ellipse([(tgt[0] - 7) * SS, (tgt[1] - 7) * SS, (tgt[0] + 7) * SS, (tgt[1] + 7) * SS], fill=GOLD + (255,))
    done(fr, lay)
    for i, (name, ic, word) in enumerate(UTIL):
        k = ease_out(prog(t, T(word), 0.4))
        if k > 0: put(fr, text(name, MF(500, 28), (255, 255, 255, 235)), fx, 470 + i * 140 + 46 + (1 - k) * 8, k)
        badge(fr, fx + 100, 470 + i * 140 - 30, prog(t, T("instalados") + 0.15 * i, 0.55), 40)
    return fr

TOG = [("Luz", "inteligente"), ("Clima", "clima"), ("Cortinas", "incluidos")]
def sc_smart(t):                                         # 19.2 - 25.0 «Tres»: smart home + climate, summer / winter
    fr = V.GROUND.copy()
    big_num(fr, 3, T("Tres"), T("Casa", 19.5) - 0.1, t)
    heading(fr, 3, "Casa inteligente y clima", T("Casa", 19.5) - 0.1, t)
    tv = T("fresca")
    ka = (1 - ease_io(prog(t, tv - 0.35, 0.3)))
    f = MF(500, 34); rw, rh, gap = 760, 116, 26; y = 330
    for i, (name, word) in enumerate(TOG):              # three switches turn on one after another
        kin = ease_out(prog(t, T("Casa", 19.5) + i * 0.12, 0.45)) * ka
        if kin <= 0: continue
        yy = y + i * (rh + gap) + (1 - kin) * 18; row, d = ss_canvas(rw, rh); s = SS
        d.rounded_rectangle([0, 0, rw * s - 1, rh * s - 1], 22 * s, fill=(255, 255, 255, 10), outline=(255, 255, 255, 46), width=s)
        on = ease_io(prog(t, T(word, 19.5), 0.35)); tw_, th_ = 104, 56; tx = rw - 48 - tw_; ty = (rh - th_) / 2
        col = tuple(int(lerp(a, b, on)) for a, b in zip((70, 70, 76), GOLD))
        d.rounded_rectangle([tx * s, ty * s, (tx + tw_) * s, (ty + th_) * s], th_ / 2 * s, fill=col + (255,))
        kx = tx + 6 + (tw_ - th_) * on; d.ellipse([kx * s, (ty + 6) * s, (kx + th_ - 12) * s, (ty + th_ - 6) * s], fill=(255, 255, 255, 255))
        row = ss_done(row, rw, rh); row.alpha_composite(text(name, f), (44, (rh - 44) // 2))
        put(fr, row, (W - rw) / 2, yy, kin)
    # outside -> inside temperature, summer then winter
    kb = ease_out(prog(t, tv - 0.2, 0.45))
    if kb <= 0: return fr
    win = ease_io(prog(t, T("cálida"), 0.5))
    tout = lerp(38, 4, win); tin = lerp(23, 22, win)
    cy = 600; lx, rx = W / 2 - 230, W / 2 + 230
    lay, d = layer()
    for x in (lx, rx):
        d.ellipse([(x - 150) * SS, (cy - 150) * SS, (x + 150) * SS, (cy + 150) * SS], outline=LINE + (int(60 * kb),), width=2 * SS)
    kr = ease_io(prog(t, tv, 0.5))
    d.arc([(rx - 150) * SS, (cy - 150) * SS, (rx + 150) * SS, (cy + 150) * SS], -90, -90 + 360 * kr, fill=GOLD + (int(255 * kb),), width=4 * SS)
    ka_ = ease_io(prog(t, tv + 0.2, 0.5)); p0, p1 = (lx + 170, cy), (lx + 170 + (rx - lx - 340) * ka_, cy)
    hair(d, [p0, p1], GOLD, kb, 2.6)
    if ka_ > 0.9: arrow_head(d, p0, p1, GOLD, kb, 18, 2.6)
    icon(d, "sun", lx, cy - 92, 26, kb * (1 - win)); icon(d, "snow", lx, cy - 92, 26, kb * win, LINE)
    done(fr, lay)
    put(fr, text(f"{round(tout)}°", MF(300, 110), (255, 255, 255, 235)), lx, cy - 40, kb, "mt")
    put(fr, text(f"{round(tin)}°", MF(500, 110), GOLD + (255,)), rx, cy - 40, kb, "mt")
    put(fr, text("FUERA", MF(600, 22), (255, 255, 255, 160), 4), lx, cy + 88, kb, "mt")
    put(fr, text("DENTRO", MF(600, 22), GOLD + (220,), 4), rx, cy - 104, kb, "mt")
    lab = "Fresca en verano" if win < 0.5 else "Cálida en invierno"; kl = kb * abs(2 * win - 1) if 0 < win < 1 else kb
    put(fr, text(lab, MF(500, 36), (255, 255, 255, 240)), W / 2, cy + 190, kl, "mt")
    return fr

LAYERS = [("Aluminio", (196, 200, 208), 26), ("Aislamiento", GOLD, 104), ("Acero", (92, 94, 102), 34),
          ("Aislamiento", GOLD, 104), ("Panel interior", (236, 232, 224), 22)]
def sc_wall(t):                                          # 24.9 - 31.5 «Cuatro»: double insulation, LOW-E, temperature, silence
    fr = V.GROUND.copy()
    big_num(fr, 4, T("Cuatro"), T("Doble") - 0.1, t)
    heading(fr, 4, "Aislamiento", T("Doble") - 0.1, t)
    t0 = T("Doble") - 0.1
    if t < t0: return fr
    wt = sum(w for _, _, w in LAYERS); x = 330; top, bot = 330, 800
    lay, d = layer(); labels = []
    for i, (name, col, wd) in enumerate(LAYERS):
        k = ease_out(prog(t, t0 + i * 0.16, 0.35))
        if k > 0:
            dy = (1 - k) * 60; a = int(255 * k)
            d.rectangle([x * SS, (top - dy) * SS, (x + wd) * SS, (bot - dy) * SS], fill=col + (a,))
            if col == GOLD:
                for j in range(16):
                    yy = top - dy + 12 + j * (bot - top - 24) / 15
                    d.line([((x + 8) * SS, yy * SS), ((x + wd - 8) * SS, (yy + 14) * SS)], fill=(255, 255, 255, int(100 * k)), width=2 * SS)
            labels.append((name, x + wd / 2, i, k))
        x += wd
    xr = x
    # leader lines to the labels on the right
    for name, cx, i, k in labels:
        ry = top + 40 + i * 98; kk = ease_io(prog(t, t0 + i * 0.16 + 0.2, 0.4))
        hair(d, path_k([(cx, ry), (xr + 60, ry), (xr + 90, ry)], kk), LINE, 0.55, 1.4)
        if kk >= 1: d.ellipse([(cx - 5) * SS, (ry - 5) * SS, (cx + 5) * SS, (ry + 5) * SS], fill=LINE + (220,))
    # heat (temperature line) and noise waves from outside stop at the wall
    for i in range(7):
        for kind, ts in (("heat", T("temperatura")), ("noise", T("ruido"))):
            u = (t - ts - i * 0.22) / 0.7
            if not 0 < u < 1: continue
            a_ = math.sin(math.pi * u)
            if kind == "heat":
                yy = top + 70 + (i % 3) * 120; xs = lerp(90, 300, ease_out(u))
                pts = [(xs - 120 + j * 10, yy + math.sin(j * 0.9 + t * 9) * 9) for j in range(13)]
                hair(d, pts, (255, 128, 70), a_, 3)
            else:
                cy_ = top + 140 + (i % 3) * 130; rr = lerp(20, 230, ease_out(u))
                d.arc([(330 - rr - 220) * SS, (cy_ - rr) * SS, (330 + rr - 220) * SS, (cy_ + rr) * SS], -35, 35, fill=LINE + (int(200 * a_),), width=3 * SS)
    done(fr, lay)
    for name, cx, i, k in labels:
        ry = top + 40 + i * 98; kk = prog(t, t0 + i * 0.16 + 0.5, 0.3)
        if kk > 0: put(fr, text(name, MF(500, 30), (255, 255, 255, 235)), xr + 100, ry - 20, kk)
    # one pill under the section that changes with the words
    for s_, a0, a1 in (("Doble vidrio LOW-E", T("vidrio"), T("temperatura")), ("Temperatura estable", T("temperatura"), T("ruido")),
                       ("El ruido se queda fuera", T("ruido"), 99)):
        k = prog(t, a0, 0.4) * (1 - prog(t, a1 - 0.25, 0.25))
        if k > 0: put(fr, pill(s_, MF(600, 30), (20, 20, 22, 255), GOLD + (255,), (26, 12)), W / 2, bot + 62 + (1 - k) * 10, ease_out(k), "mm")
    return fr

def _rain_sun(c, t):                                     # sun rays and rain drawn over the facade; both bounce off
    w, h = c.size; lay, d = ss_canvas(w, h); c = c.copy()
    ks = ease_out(prog(t, T("sol"), 0.5)); kr = ease_out(prog(t, T("lluvia"), 0.5))
    if ks > 0:
        cx, cy = w - 110, 100
        hair(d, [(cx + 34 * math.cos(u), cy + 34 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 40)], GOLD, ks, 3)
        for i in range(10):
            u = i * math.pi / 5 + t * 0.4; hair(d, [(cx + 48 * math.cos(u), cy + 48 * math.sin(u)), (cx + 66 * math.cos(u), cy + 66 * math.sin(u))], GOLD, ks, 3)
    if kr > 0:
        rng = np.random.default_rng(3)
        for i in range(34):
            x = rng.uniform(20, w - 20); sp = rng.uniform(0.6, 1.0); y = ((t * 900 * sp + rng.uniform(0, h)) % (h + 80)) - 40
            hair(d, [(x, y), (x - 9, y + 30)], LINE, 0.6 * kr, 2)
    c.alpha_composite(ss_done(lay, w, h)); return c
def sc_facade(t):                                        # 31.4 - 37.9 «Cinco»: aeronautic-grade aluminium, sun and rain leave no mark
    fr = V.GROUND.copy()
    big_num(fr, 5, T("Cinco"), T("Por") - 0.1, t)
    heading(fr, 5, "Fachada", T("Por") - 0.1, t)
    tp = T("Por") - 0.1
    if t < tp: return fr
    c = _rain_sun(cardk(FACADE, 1.35 + 0.08 * prog(t, tp, 6), 0.42, 0.38), t)
    r = V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, tp, 0.45)))
    if not r: return fr
    ka = ease_out(prog(t, T("aluminio"), 0.45))
    if ka > 0: put(fr, pill("Aluminio de grado aeronáutico", MF(600, 30), (20, 20, 22, 255), GOLD + (255,), (26, 12)), r[0] + 30, r[1] + CHD - 80 + (1 - ka) * 10, ka)
    km = ease_out(prog(t, T("no", 36), 0.45))
    if km > 0: put(fr, pill("Sin marcas", MF(600, 30), (20, 20, 22, 255), (255, 255, 255, 245), (26, 12)), W / 2, r[1] + CHD + 40 + (1 - km) * 10, km, "mm")
    badge(fr, r[0] + CWD - 60, r[1] + CHD - 60, prog(t, T("no", 36) + 0.1, 0.6), 66)
    return fr

SUM = ["Cocina y baño montados", "Agua, saneamiento y luz", "Casa inteligente y clima", "Doble aislamiento LOW-E", "Fachada de aluminio"]
def sc_sum(t):                                           # 37.8 - 41.9 all five ticked -> 4 months
    fr = V.GROUND.copy()
    eyebrow(fr, "Lista de verdad", X0, EY, prog(t, 37.8, 0.45))
    f = MF(500, 34); y0 = EY + 80; rh = 104
    kshift = ease_io(prog(t, T("cuatro", 40) - 0.35, 0.5))
    lay, d = layer()
    for i in range(len(SUM) + 1):
        k = ease_out(prog(t, 37.85 + i * 0.08, 0.5))
        hair(d, [(X0, y0 + i * rh), (X0 + (W - 2 * X0) * k * (1 - 0.0 * kshift), y0 + i * rh)], LINE, 0.14 * (1 - 0.5 * kshift), 1)
    done(fr, lay)
    for i, s_ in enumerate(SUM):
        k = ease_out(prog(t, 37.95 + i * 0.22, 0.4)) * (1 - 0.9 * kshift)
        if k <= 0: continue
        cy = y0 + i * rh + rh / 2
        badge(fr, X0 + 28, cy, prog(t, 38.05 + i * 0.22, 0.5), 46)
        put(fr, text(s_, f, (255, 255, 255, 235)), X0 + 80, cy - 24 + (1 - k) * 10, k)
    # «en tan solo cuatro meses»: big 4 meses over the list
    k4 = ease_out(prog(t, T("cuatro", 40) - 0.05, 0.45))
    if k4 > 0:
        n = text("4", MF(300, 300), GOLD + (255,), -4); u = text("meses", MF(500, 72), (255, 255, 255, 255), 1)
        wtot = n.width + 24 + u.width; x = W / 2 - wtot / 2; y = 380
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(shade).rounded_rectangle([X0 - 20, y0 - 10, W - X0 + 20, y0 + 5 * rh + 10], 30, fill=INK + (int(210 * k4),))
        fr.alpha_composite(shade.filter(ImageFilter.GaussianBlur(20)))
        put(fr, n, x, y + (1 - k4) * 20, k4); put(fr, u, x + n.width + 24, y + n.height - u.height - 40 + (1 - k4) * 20, k4)
    return fr

def sc_cta(t): return F.sc_cta(t - (T("Escribe") - 37.85 + 0.05))
ITEMS_T[:] = [T("Uno"), T("Dos"), T("Tres"), T("Cuatro"), T("Cinco")]

def with_rail(fn, a0, a1):
    def f(t):
        fr = fn(t); rail(fr, t, a=prog(t, a0, 0.4) * (1 - prog(t, a1, 0.3))); return fr
    return f
V.SCENES[:] = [(0.0, 6.35, sc_arrive), (9.2, 14.55, with_rail(sc_kitchen, 9.6, 99)), (14.55, 19.3, with_rail(sc_utils, 0, 99)),
               (19.3, 25.0, with_rail(sc_smart, 0, 99)), (25.0, 31.5, with_rail(sc_wall, 0, 99)),
               (31.5, 37.85, with_rail(sc_facade, 0, 37.5)), (37.85, 41.9, sc_sum), (41.9, 99, sc_cta)]

# ---------------------------------------------------------------- sound: VO + soft music bed + ticks on the checks + logo
def make_sfx(path):
    SR = L.SR; total = np.zeros((int(TOTAL * SR) + SR * 2, 2))
    def add(t, snd, g):
        i = max(0, int(t * SR)); seg = snd * L.db(g); total[i:i + len(seg)] += seg[:len(total) - i]
    for t0 in ITEMS_T: add(t0, L.sfx_pop(1100, 650, 0.12), -20)
    for i in range(5): add(38.05 + i * 0.22, L.sfx_tick(), -21)
    add(T("cuatro", 40), L.sfx_pop(1200, 700, 0.12), -18)
    add(T("Escribe") + 0.45, L.sfx_tick(), -15)
    add(LOGO_T, L.sfx_boom(), -12); add(LOGO_T + 0.05, L.sfx_shimmer(), -24)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(total, -1, 1) * 32767).astype("<i2").tobytes())

def extract():
    d = TMP + "/v3_frames"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v3o/{i:04d}.jpg"; M.compose(i / FPS).save(p, quality=95, subsampling=0); return p
def run(out):
    extract(); os.makedirs(TMP + "/v3o", exist_ok=True)
    sfx = TMP + "/v3_sfx.wav"; make_sfx(sfx); mus = TMP + "/v3_music.wav"; music.write(mus, TOTAL, LOGO_T + 0.6)
    n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v3o/%04d.jpg", "-i", A.SRC, "-i", sfx, "-i", mus,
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
        for tt in sys.argv[3].split(","): M.compose(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
