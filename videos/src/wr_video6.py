#!/usr/bin/env python3
# Video «Cocina» (Polina 2026-11-30): Alena (lip-sync video6_src.mp4, 25 fps, 44.16 s) presents the outdoor kitchen.
# Same shots / jump cuts as «5 pasos» (3.4 12.28 23.2 33.44 44.16) -> built on wr_video3 (helpers, subtitle band, rail-free).
# Rules: subtitles never on her face / never in Instagram's bottom zone; flat #1C1A17 ground; warm palette (no blue, no grey);
# no Luban logo; few layout moves; no CTA button at the end (only picture + subtitles).
# Usage: wr_video6.py preview OUT_PREFIX t1,t2,...   |   wr_video6.py full OUT.mp4
import os, sys, math, glob, subprocess, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import wr_video3 as P3
import wr_video5 as F
import wr15_luban as L
import wr_alena90 as A
import wr_alena90s as V
import wr_video1v6 as M
import wr_style as S
import music
from wr_style import MF, text, put, pill, eyebrow, hair
from wr15_luban import W, H, GOLD, SS, clamp, prog, ease_out, ease_io, lerp, with_alpha, ss_canvas, ss_done

HERE, TMP, FPS = V.HERE, V.TMP, 25
RK = HERE + "/refs/v6/"
CWD, CHD, X0, EY = V.CWD, V.CHD, V.X0, V.EY

# ---------------------------------------------------------------- palette: flat #1C1A17, warm only
INK = (29, 27, 26)                                       # = #1C1A17 after H.264
CARD = (38, 35, 31); MUTE = (122, 113, 102); CREAM = (240, 230, 214)
LINE = MUTE
for m in (S, V, M, P3, F, A, L):
    if hasattr(m, "INK"): m.INK = INK
for m in (S, P3, F):
    if hasattr(m, "LINE"): m.LINE = LINE
def _flat():
    im = Image.new("RGBA", (W, H), INK + (255,)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for x in range(0, W + 1, 90): d.line([(x, 0), (x, H)], fill=(255, 238, 215, 6), width=1)
    for y in range(V.CYP % 90, H, 90): d.line([(0, y), (W, y)], fill=(255, 238, 215, 6), width=1)
    im.alpha_composite(g); return im
V.GROUND = S.GROUND = _flat()
_y = np.arange(H, dtype=np.float32)
P3.GRAD0 = P3._g(np.clip((300 - _y) / 300, 0, 1) * 0.35 + np.clip((_y - 1300) / 620, 0, 1) ** 1.2 * 0.45)
P3.BAND = P3._g(np.where(_y < 1110, 0.62, 0.62 * np.clip(1 - (_y - 1110) / 110, 0, 1) ** 1.5) * (_y >= 940))
M.GRAD_F = M._grad_f()

# ---------------------------------------------------------------- source, timing, layout
A.SRC = HERE + "/video6_src.mp4"; A.FPS = FPS
V.VID_END = VID_END = 44.1; V.LOGO_T = LOGO_T = 44.4; V.TOTAL = TOTAL = 47.4
V.LT = (-10, -9); V.CTA_T = 1e6
# same footage as «5 pasos»: keep its framing (head ~170 px under the seam)
A.SHOTS[:] = [(0.0, 1.5, 0.5, 317), (3.4, 1.7, 0.5, 490), (12.28, 1.2, 0.5, 300), (23.2, 1.5, 0.5, 347),
              (33.44, 1.5, 0.5, 287), (44.16, 1.5, 0.48, 287)]
# 0 = Alena full screen, 1 = split, 2 = picture full screen. 8 moves; every jump cut + the gesture after it is covered
A.EDGE[:] = [(0.0, 0), (0.3, 0), (0.7, 1), (2.95, 1), (3.2, 2), (7.95, 2), (8.3, 1),      # cut 3.4
             (11.85, 1), (12.15, 2), (14.0, 2), (14.35, 1),                                # cut 12.28
             (22.8, 1), (23.1, 2), (35.5, 2), (35.85, 1),                                  # cuts 23.2, 33.44
             (41.75, 1), (42.05, 2), (99, 2)]                                              # ending: picture only

SEG = [(0.05, 2.16, "Olvídate de la barbacoa de siempre."),
       (2.38, 7.93, "Soy Alena, de White Room Group, y hoy te enseño la cocina exterior más elegante que vas a ver."),
       (8.27, 10.32, "Por fuera, una escultura de acero."), (10.52, 12.29, "Nadie diría que es una cocina."),
       (12.56, 13.66, "Hasta que la abres:"), (13.85, 16.29, "la tapa se eleva y se convierte en techo,"),
       (16.49, 19.80, "se enciende la luz y aparece una cocina completa."),
       (20.01, 23.73, "Parrilla, inducción, fregadero, nevera y campana."),
       (23.94, 26.15, "Es como si tu jardín guardara un secreto."),
       (26.39, 30.04, "Cocinas al aire libre, con los tuyos, hasta que cae la noche."),
       (30.24, 34.11, "Y cuando terminas, la cierras y el secreto vuelve a esconderse."),
       (34.35, 37.65, "Cinco modelos, en gris claro, grafito o cobre."),
       (37.87, 39.93, "¿Te imaginas cocinando así en tu jardín?"),
       (40.16, 43.92, "Escribe «COCINA» en comentarios y te ayudamos a elegir la tuya.")]
WL = []
for a, b, s in SEG:
    ws = s.split(); wt = [F.syl(w) for w in ws]; tot = sum(wt); acc = 0
    for w, x in zip(ws, wt): WL.append((w, round(a + (b - a) * acc / tot, 2))); acc += x
A.WL[:] = WL
A.CH_TXT[:] = ["Olvídate / =de la barbacoa", "=de siempre.", "Soy Alena, / =de White Room Group,", "y hoy te enseño / =la cocina exterior",
    "más elegante / =que vas a ver.", "Por fuera, / =una escultura de acero.", "Nadie diría / =que es una cocina.", "Hasta que / =la abres:",
    "la tapa / =se eleva", "y se convierte / =en techo,", "se enciende / =la luz", "y aparece / =una cocina completa.",
    "=Parrilla, / =inducción,", "=fregadero, / =nevera / y campana.", "Es como si tu jardín / =guardara un secreto.",
    "Cocinas / =al aire libre,", "con los tuyos, / hasta que / =cae la noche.", "Y cuando terminas, / =la cierras",
    "y el secreto / =vuelve a esconderse.", "=Cinco modelos,", "en gris claro, / =grafito o cobre.",
    "¿Te imaginas / =cocinando así", "en tu jardín?", "Escribe / =«COCINA»", "en comentarios / y te ayudamos", "a elegir / =la tuya."]
assert sum(len(c.replace("/", " ").replace("=", " ").split()) for c in A.CH_TXT) == len(WL)
L.CHUNKS = V.build_chunks(); L.CHUNKS[-1].end = VID_END
M._centre_lines()
M.SUB_COVER[:] = [(0, 1330), (99, 1330)]
def T(word, after=0.0):
    for w, t in WL:
        if t >= after and w.lower().strip(".,«»¿?:").startswith(word.lower()): return t
    raise KeyError(word)

# ---------------------------------------------------------------- photos (catalogue renders; Polina sends her own)
PH = {k: Image.open(RK + f).convert("RGB") for k, f in
      dict(light="p_light.jpg", dark="p_dark.jpg", wide="p_wide.jpg", tv="p_tv.jpg", e="p_e.jpg",
           gris="gris.jpg", grafito="grafito.jpg", cobre="cobre.jpg").items()}       # Polina's renders 2026-11-30 + catalogue finishes
CU = {k: Image.open(RK + f"cu_{k}.png").convert("RGBA") for k in ("closed", "open", "open2")}   # copper kitchen, cut out
OBJ_H, OBJ_CY = 520, V.EY + 90 + 260
def big(k, cx=0.5, cy=0.5): return L.cover_img(PH[k], CWD * 2, CHD * 2, cx, cy) if hasattr(L, "cover_img") else _cover(PH[k], CWD * 2, CHD * 2, cx, cy)
def _cover(im, w, h, cx=0.5, cy=0.5):
    s = max(w / im.width, h / im.height); r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = int((r.width - w) * cx); y = int((r.height - h) * cy); return r.crop((x, y, x + w, y + h))
CARDS = {k: _cover(PH[k], CWD * 2, CHD * 2, 0.5, 0.55) for k in PH}
def cardk(k, z=1.0, cx=0.5, cy=0.5): return V.card_img(CARDS[k], z, cx, cy)
def night(im, k):                                        # dusk grade: darker, warmer, lights glow a bit more
    if k <= 0: return im
    a = np.asarray(im.convert("RGB"), np.float32) / 255; lum = a.mean(2, keepdims=True)
    dark = a * np.array([0.55, 0.45, 0.42]) * (0.35 + 0.65 * np.clip((lum - 0.6) / 0.4, 0, 1) ** 1.5 * 2.2)
    out = a * (1 - k) + np.clip(dark, 0, 1) * k
    return Image.fromarray((out * 255).astype(np.uint8)).convert("RGBA")

_e = PH["wide"]; END_BIG = _e.resize((round(_e.width * H / _e.height), H), Image.LANCZOS)
def end_photo(t):
    x = lerp((END_BIG.width - W) * 0.5, (END_BIG.width - W) * 0.42, ease_io(prog(t, 42.0, 5.0)))
    return END_BIG.crop((int(x), 0, int(x) + W, H)).convert("RGBA")
M.end_photo = end_photo

layer, done, path_k, badge = P3.layer, P3.done, P3.path_k, P3.badge
def gpill(s, k_, fr, x, y, anchor="mm", fg=None):
    if k_ > 0: put(fr, pill(s, MF(600, 30), INK + (255,), (fg or GOLD) + (255,), (26, 12)), x, y + (1 - k_) * 10, ease_out(k_), anchor)

# ---------------------------------------------------------------- drawn pieces
def bbq_icon(d, cx, cy, r, a):                            # classic kettle barbecue, gold line
    s = r / 100
    d.arc([(cx - 90 * s) * SS, (cy - 90 * s) * SS, (cx + 90 * s) * SS, (cy + 90 * s) * SS], 0, 180, fill=GOLD + (int(255 * a),), width=int(4 * SS))
    hair(d, [(cx - 100 * s, cy), (cx + 100 * s, cy)], GOLD, a, 4)
    d.arc([(cx - 86 * s) * SS, (cy - 70 * s) * SS, (cx + 86 * s) * SS, (cy + 40 * s) * SS], 180, 360, fill=GOLD + (int(255 * a),), width=int(4 * SS))
    hair(d, [(cx - 12 * s, cy - 82 * s), (cx + 12 * s, cy - 82 * s)], GOLD, a, 4)
    for sx, ex in ((-50, -80), (50, 80), (0, 0)):
        hair(d, [(cx + sx * s, cy + 80 * s), (cx + ex * s, cy + 170 * s)], GOLD, a, 4)
    for i in range(3):                                    # smoke
        x0 = cx - 30 * s + i * 30 * s
        hair(d, [(x0 + 8 * math.sin(j * 0.7 + i) * s, cy - 100 * s - j * 9 * s) for j in range(9)], MUTE, a * 0.8, 3)

def sc_hook(t):                                          # 0 - 3.2 «Olvídate de la barbacoa de siempre»
    fr = V.GROUND.copy(); eyebrow(fr, "Cocina exterior", X0, EY, prog(t, 0.3, 0.45))
    k = ease_out(prog(t, 0.35, 0.5)); lay, d = layer(); cx, cy = W / 2, V.CYP + 10
    bbq_icon(d, cx, cy - 40, 150, k)
    kx = ease_io(prog(t, T("barbacoa") + 0.1, 0.45))       # struck through on «barbacoa»
    if kx > 0:
        hair(d, path_k([(cx - 220, cy - 260), (cx + 220, cy + 220)], kx), (230, 120, 80), 1, 7)
    done(fr, lay)
    return fr

def sc_hero(t):                                          # 3.2 - 8.3 Alena of WhiteRoom shows «la cocina exterior más elegante»
    fr = V.GROUND.copy()
    V.label_swap(fr, [(3.25, "WhiteRoom Group"), (T("cocina") - 0.1, "Cocina exterior")], t)
    r = V.show_card(fr, cardk("light", 1.02 + 0.06 * prog(t, 3.2, 5.2)), V.CARD_CY, ease_out(prog(t, 3.25, 0.5)))
    if r: gpill("La más elegante", prog(t, T("elegante") - 0.05, 0.4), fr, W / 2, r[1] + CHD + 4)
    return fr

def place(fr, im, k, sc=1.0, cy=None, bright=1.0, dy=0.0):
    """a cut-out kitchen standing on the dark ground, warm glow under it"""
    if k <= 0: return None
    cy = OBJ_CY if cy is None else cy
    h = OBJ_H * sc; w = h * im.width / im.height
    if w > 880 * sc: w = 880 * sc; h = w * im.height / im.width
    o = im.resize((round(w), round(h)), Image.LANCZOS)
    if bright != 1.0:
        al = o.getchannel("A"); o = ImageEnhance.Brightness(o.convert("RGB")).enhance(bright).convert("RGBA"); o.putalpha(al)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(gl)
    by = cy + h / 2 + dy
    d.ellipse([W / 2 - w * 0.55, by - 26, W / 2 + w * 0.55, by + 30], fill=GOLD + (int(70 * k * min(1, bright)),))
    fr.alpha_composite(gl.filter(ImageFilter.GaussianBlur(26)))
    x0, y0 = W / 2 - w / 2, cy - h / 2 + dy + (1 - ease_out(k)) * 24
    put(fr, o, x0, y0, k)
    return (x0, y0, w, h)

def brackets(d, box, k, pad=28, ln=60):                   # gold viewfinder corners around the object
    x0, y0, w, h = box; x0 -= pad; y0 -= pad; x1 = x0 + w + 2 * pad; y1 = y0 + h + 2 * pad; L_ = ln * k
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        hair(d, [(cx + sx * L_, cy), (cx, cy), (cx, cy + sy * L_)], GOLD, k, 3)

def sc_sculpt(t):                                        # 8.3 - 12.5 closed: a steel sculpture. Nobody would say it is a kitchen
    fr = V.GROUND.copy()
    V.label_swap(fr, [(8.35, "Por fuera"), (T("Nadie") - 0.1, "¿Una cocina?")], t)
    box = place(fr, CU["closed"], prog(t, 8.35, 0.6), 0.92 + 0.05 * prog(t, 8.3, 4.5))
    if not box: return fr
    lay, d = layer(); brackets(d, box, ease_io(prog(t, T("escultura") - 0.1, 0.6))); done(fr, lay)
    yb = box[1] + box[3] + 52
    gpill("Escultura de acero", prog(t, T("escultura") - 0.05, 0.4) * (1 - prog(t, T("Nadie") - 0.2, 0.2)), fr, W / 2, yb)
    gpill("Nadie diría que es una cocina", prog(t, T("Nadie"), 0.4), fr, W / 2, yb, fg=CREAM)
    return fr

MARK = [("Parrilla", "Parrilla", (0.525, 0.56)), ("Inducción", "inducción", (0.80, 0.615)), ("Fregadero", "fregadero", (0.27, 0.585)),
        ("Nevera", "nevera", (0.80, 0.78)), ("Campana", "campana", (0.59, 0.37))]
def sc_open(t):                                          # 12.5 - 23.1 the lid rises into a roof, light on, a full kitchen appears
    fr = V.GROUND.copy(); tl, tc = T("tapa") - 0.1, T("enciende") - 0.1
    V.label_swap(fr, [(12.0, "¿Una cocina?"), (T("Hasta") - 0.1, "Hasta que la abres"), (T("techo") - 0.2, "La tapa se convierte en techo"),
                      (tc, "Se enciende la luz"), (T("aparece") - 0.1, "Cocina completa")], t)
    ko = ease_io(prog(t, tl + 0.2, 1.3)); kl = ease_io(prog(t, tc, 0.9))
    if ko < 1: place(fr, CU["closed"], 1 - ko, 0.97)
    box = None
    if ko > 0: box = place(fr, CU["open"], ko, 1.0 + 0.03 * prog(t, tl, 9), bright=lerp(0.5, 1.0, kl))
    lay, d = layer()
    ka = prog(t, tl, 1.6) * (1 - prog(t, tc, 0.4))      # the lid swinging up: two gold arcs from the hinges
    if ka > 0:
        a_ = math.sin(math.pi * min(1, ka * 1.3)) if ka < 0.77 else 1 - prog(t, tc, 0.4)
        for sx in (-1, 1):
            pv = (W / 2 + sx * 300, OBJ_CY - OBJ_H / 2 + 60); R = 160; sw = 90 * ease_io(prog(t, tl, 1.2))
            st, en = (180, 180 + sw) if sx < 0 else (360 - sw, 360)
            d.arc([(pv[0] - R) * SS, (pv[1] - R) * SS, (pv[0] + R) * SS, (pv[1] + R) * SS], st, en, fill=GOLD + (int(230 * a_),), width=3 * SS)
    if box:                                               # equipment: a gold dot + label on each item as it is said
        x0, y0, w, h = box
        for i, (name, word, (fx, fy)) in enumerate(MARK):
            k = ease_out(prog(t, T(word) - 0.05, 0.35)) * (1 - ease_io(prog(t, 22.75, 0.3)))
            if k <= 0: continue
            px, py = x0 + w * fx, y0 + h * fy
            r = 9 + 6 * (1 - k); d.ellipse([(px - r) * SS, (py - r) * SS, (px + r) * SS, (py + r) * SS], fill=GOLD + (int(255 * k),), outline=INK + (255,), width=2 * SS)
            rr = 18 + 4 * math.sin(t * 5 + i); d.ellipse([(px - rr) * SS, (py - rr) * SS, (px + rr) * SS, (py + rr) * SS], outline=GOLD + (int(150 * k),), width=2 * SS)
    done(fr, lay)
    if box:
        x0, y0, w, h = box
        for i, (name, word, (fx, fy)) in enumerate(MARK):
            k = ease_out(prog(t, T(word) - 0.05, 0.35)) * (1 - ease_io(prog(t, 22.75, 0.3)))
            if k <= 0: continue
            px, py = x0 + w * fx, y0 + h * fy
            pl = pill(name, MF(600, 24), INK + (255,), GOLD + (255,), (16, 8))
            left = fx < 0.35; put(fr, pl, px + (-26 - pl.width if left else 26), py - pl.height / 2 + (1 - k) * 6, k)
    return fr

def sc_secret(t):                                        # 23.1 - 26.4 «es como si tu jardín guardara un secreto»
    fr = V.GROUND.copy(); V.label_swap(fr, [(23.15, "Cocina completa"), (T("Es", 23.5) - 0.1, "Tu jardín guarda un secreto")], t)
    V.show_card(fr, cardk("e", 1.03 + 0.05 * prog(t, 23.1, 4)), V.CARD_CY, ease_out(prog(t, 23.15, 0.5)))
    return fr

def sc_night(t):                                         # 26.4 - 30.2 outdoors with your people until night falls
    fr = V.GROUND.copy(); V.label_swap(fr, [(26.4, "Al aire libre"), (T("noche") - 0.4, "Hasta que cae la noche")], t)
    c = cardk("dark", 1.03 + 0.06 * prog(t, 26.0, 4.5))
    c = Image.blend(cardk("e", 1.08), c, ease_io(prog(t, 26.2, 0.5)))
    c = night(c, 0.85 * ease_io(prog(t, T("noche") - 0.6, 1.4)))
    r = V.show_card(fr, c, V.CARD_CY, 1.0)
    if r: gpill("Con los tuyos", prog(t, T("tuyos") - 0.1, 0.4), fr, W / 2, r[1] + CHD + 4, fg=CREAM)
    return fr

def sc_close(t):                                         # 30.2 - 34.4 you close it and the secret hides again
    fr = V.GROUND.copy(); V.label_swap(fr, [(30.25, "Y cuando terminas"), (T("cierras") - 0.1, "La cierras"), (T("secreto", 31) - 0.1, "El secreto vuelve a esconderse")], t)
    kc = ease_io(prog(t, T("cierras"), 1.3)); kin = ease_out(prog(t, 30.25, 0.5))
    if kc < 1: place(fr, CU["open"], kin * (1 - kc), 0.97, bright=0.85)
    if kc > 0: place(fr, CU["closed"], kc, 0.92 + 0.04 * prog(t, T("cierras"), 4), bright=0.85)
    return fr

MODELS = ["light", "dark", "wide", "tv", "e"]
COLS = [("Gris claro", "gris", "gris"), ("Grafito", "grafito", "grafito"), ("Cobre", "cobre", "cobre")]
def sc_models(t):                                        # 34.4 - 37.9 five models, three finishes
    fr = V.GROUND.copy(); V.label_swap(fr, [(34.4, "Cinco modelos"), (T("gris") - 0.1, "Tres acabados")], t)
    tc = T("gris") - 0.15; kout = ease_io(prog(t, tc, 0.4))
    n = text("5", MF(300, 260), GOLD + (255,), -4); u = text("modelos", MF(500, 64), CREAM + (255,))
    kn = ease_out(prog(t, T("Cinco") - 0.05, 0.45)) * (1 - kout)
    if kn > 0:
        wt = n.width + 20 + u.width; x = W / 2 - wt / 2; y = EY + 50
        put(fr, n, x, y, kn); put(fr, u, x + n.width + 20, y + n.height - u.height - 34, kn)
    tw, th, gap = 186, 140, 12; xs = W / 2 - (5 * tw + 4 * gap) / 2
    for i, k_ in enumerate(MODELS):                       # five thumbnails
        ki = ease_out(prog(t, T("Cinco") + 0.08 * i, 0.4)) * (1 - kout)
        if ki > 0: S.frame_card(fr, _cover(PH[k_], tw * 2, th * 2), xs + i * (tw + gap) + tw / 2, EY + 470 + (1 - ki) * 20, tw, th, ki, 14)
    cw, ch, g2 = 290, 380, 20; xs = W / 2 - (3 * cw + 2 * g2) / 2
    for i, (name, k_, w) in enumerate(COLS):              # three finishes, each on its word
        ki = ease_out(prog(t, T(w, 35) - 0.08, 0.4))
        if ki <= 0: continue
        cx = xs + i * (cw + g2) + cw / 2; cy = EY + 330
        S.frame_card(fr, _cover(PH[k_], cw * 2, ch * 2, 0.5, 0.4), cx, cy + (1 - ki) * 24, cw, ch, ki, 18)
        put(fr, text(name.upper(), MF(600, 24), CREAM + (255,), 4), cx, cy + ch / 2 + 22, ki, "mt")
    return fr

def sc_imagine(t):                                       # 35.85 - 42.05 «¿Te imaginas cocinando así en tu jardín?»
    fr = V.GROUND.copy(); V.label_swap(fr, [(35.9, "Tres acabados"), (T("imaginas") - 0.2, "En tu jardín")], t)
    c = cardk("tv", 1.02 + 0.06 * prog(t, 37.6, 4.5))
    r = V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 37.7, 0.45)))
    if t < 37.7:                                          # before the photo: the three finishes stay in the panel
        cw, ch, g2 = 290, 300, 20; xs = W / 2 - (3 * cw + 2 * g2) / 2
        for i, (name, k_, w) in enumerate(COLS):
            cx = xs + i * (cw + g2) + cw / 2
            S.frame_card(fr, _cover(PH[k_], cw * 2, ch * 2, 0.5, 0.4), cx, V.CARD_CY, cw, ch, 1.0, 18)
    return fr

def sc_cta(t):                                           # 42.05 - end: picture + subtitles only (no button)
    fr = V.GROUND.copy(); V.label_swap(fr, [(41.8, "Escribe COCINA")], t)
    V.show_card(fr, Image.blend(cardk("tv", 1.08), cardk("wide", 1.0 + 0.03 * prog(t, 42, 3)), ease_io(prog(t, 41.9, 0.5))), V.CARD_CY, 1.0)
    return fr

V.SCENES[:] = [(0.0, 3.2, sc_hook), (3.2, 8.3, sc_hero), (8.3, 12.5, sc_sculpt), (12.5, 23.1, sc_open), (23.1, 26.4, sc_secret),
               (26.4, 30.2, sc_night), (30.2, 34.4, sc_close), (34.4, 35.85, sc_models), (35.85, 42.05, sc_imagine), (42.05, 99, sc_cta)]

# ---------------------------------------------------------------- sound
def make_sfx(path):
    SR = L.SR; total = np.zeros((int(TOTAL * SR) + SR * 2, 2))
    def add(t, snd, g):
        i = max(0, int(t * SR)); seg = snd * L.db(g); total[i:i + len(seg)] += seg[:len(total) - i]
    for w in ("Parrilla", "inducción", "fregadero", "nevera", "campana"): add(T(w), L.sfx_pop(1100, 650, 0.12), -21)
    add(T("Cinco"), L.sfx_pop(1200, 700, 0.12), -19)
    add(LOGO_T, L.sfx_boom(), -12); add(LOGO_T + 0.05, L.sfx_shimmer(), -24)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(total, -1, 1) * 32767).astype("<i2").tobytes())

def extract():
    d = TMP + "/v6_frames"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.SRC, "-vf", f"scale={W}:{H}", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
    A.GIRL[:3] = [A.GIRL[3]] * 3                         # the lip-sync's first 3 frames are a different pose (jump)
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v6o/{i:04d}.jpg"; M.compose(i / FPS).convert("RGB").save(p, quality=95, subsampling=0); return p
def run(out):
    import shutil; shutil.rmtree(TMP + "/v6o", ignore_errors=True)
    extract(); os.makedirs(TMP + "/v6o", exist_ok=True)
    sfx = TMP + "/v6_sfx.wav"; make_sfx(sfx); mus = TMP + "/v6_music.wav"; music.write(mus, TOTAL, LOGO_T + 0.6)
    n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v6o/%04d.jpg", "-i", A.SRC, "-i", sfx, "-i", mus,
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
        for tt in sys.argv[3].split(","): M.compose(float(tt)).convert("RGB").save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
