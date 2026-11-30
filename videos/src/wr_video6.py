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
_u = np.clip((_y - 1030) / 330, 0, 1); P3.BAND = P3._g(0.55 * (1 - _u * _u * (3 - 2 * _u)) * (_y >= 940))   # soft shade under the seam (Polina: the hard band looked odd)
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

# ---------------------------------------------------------------- v3 (Polina 2026-11-30): every picture is a rounded card with margins,
# subtitles never on a picture (always on the dark ground under it), each picture matches the words, no location jump in the intro
A.EDGE[:] = [(0.0, 0), (2.9, 0), (3.36, 2), (4.5, 2), (4.95, 0),       # marina -> logo card on «White Room Group» -> promenade
             (6.25, 0), (6.45, 2), (8.15, 2), (8.45, 1),                # «más elegante»: kitchens
             (11.85, 1), (12.15, 2), (14.0, 2), (14.35, 1),            # cut 12.28
             (22.8, 1), (23.1, 2), (35.5, 2), (35.85, 1),              # cuts 23.2, 33.44
             (41.75, 1), (42.05, 2), (99, 2)]
_gf = A.girl_frame
def girl_frame(t, split):                                 # slow push while she is full screen
    g, y0 = _gf(t, split)
    if split > 0.01: return g, y0
    z = 1.0 + 0.04 * prog(t, 0, 3.3) if t < 3.5 else 1.10 + 0.04 * prog(t, 4.5, 2.0)
    cw, ch = W / z, H / z; x0 = (W - cw) / 2; yy0 = 560 - 560 / z
    return g.resize((W, H), Image.LANCZOS, box=(x0, yy0, x0 + cw, yy0 + ch)), y0
A.girl_frame = girl_frame
M.end_photo = lambda t: V.GROUND.copy()                   # logo on our dark ground

CX0, CT, CWW, CHH = 40, 300, W - 80, 600                 # the picture card: 40 px margins, rounded, ends at 900 (panel edge 960)
OBJ_H, OBJ_CY = 560, 600
def pcard(fr, img, z=1.0, fx=0.5, fy=0.5, k=1.0):
    if k <= 0: return
    c = card_crop(img, z, fx, fy)
    S.frame_card(fr, c, W / 2, CT + CHH / 2, CWW, CHH, k, 28)
def card_crop(img, z=1.0, fx=0.5, fy=0.5):
    """float crop box -> the picture zooms smoothly, no integer steps"""
    s = max(CWW / img.width, CHH / img.height) * z; bw, bh = CWW / s, CHH / s
    x = (img.width - bw) * fx; y = (img.height - bh) * fy
    return img.convert("RGB").resize((CWW, CHH), Image.LANCZOS, box=(x, y, x + bw, y + bh))
def xcard(fr, t, items, zs=0.035, xf=0.45, fy=0.5):
    """even, calm sequence: each picture slowly zooms, soft crossfade into the next"""
    for i, (t0, k) in enumerate(items):
        t1 = items[i + 1][0] if i + 1 < len(items) else 1e9
        if t < t0 or t >= t1 + xf: continue
        a = 1.0 if i == 0 else ease_io(prog(t, t0, xf))
        im = PH[k] if isinstance(k, str) else k
        c = card_crop(im, 1.0 + zs * prog(t, t0, 2.5), 0.5, fy)
        S.frame_card(fr, c, W / 2, CT + CHH / 2, CWW, CHH, a, 28)
def montage(fr, t, items, z0=1.10, z1=1.0, d=0.35, fy=0.5):
    cur = max([i for i, (t0, _) in enumerate(items) if t >= t0] or [0]); t0, k = items[cur]
    pcard(fr, PH[k], lerp(z0, z1, ease_out(prog(t, t0, d))) + 0.02 * prog(t, t0 + d, 2.0), 0.5, fy)
CLIP = sorted(glob.glob(TMP + "/clipB_*.jpg"))              # factory hall: a row of lit kitchens
def clip_frame(t_src):
    im = Image.open(CLIP[min(len(CLIP) - 1, int(t_src * 25))]).convert("RGB")
    im = ImageEnhance.Color(im).enhance(1.08); im = ImageEnhance.Contrast(im).enhance(1.08); return ImageEnhance.Brightness(im).enhance(0.92)
OPEN = sorted(glob.glob(TMP + "/opencut/o_*.png"))         # Polina's opening video, cut out frame by frame (24 fps, 97 frames)
_oc = {}
def open_frame(i):
    i = int(clamp(i, 0, len(OPEN) - 1))
    if i not in _oc: _oc[i] = Image.open(OPEN[i]).convert("RGBA")
    return _oc[i]
FRONT = {k: Image.open(RK + f"fr_{k}.png").convert("RGBA") for k in ("gris", "grafito", "cobre")}

def place(fr, im, k=1.0, h=OBJ_H, cy=OBJ_CY):
    """a cut-out kitchen standing still on the dark ground (fade only)"""
    if k <= 0: return None
    w = h * im.width / im.height
    if w > CWW - 40: w = CWW - 40; h = w * im.height / im.width
    o = im.resize((round(w), round(h)), Image.LANCZOS)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(gl); by = cy + h / 2
    d.ellipse([W / 2 - w * 0.5, by - 22, W / 2 + w * 0.5, by + 26], fill=GOLD + (int(60 * k),))
    fr.alpha_composite(gl.filter(ImageFilter.GaussianBlur(24)))
    x0, y0 = round(W / 2 - w / 2), round(cy - h / 2); put(fr, o, x0, y0, k)
    return (x0, y0, w, h)
def brackets(d, box, k, pad=24, ln=56):
    x0, y0, w, h = box; x0 -= pad; y0 -= pad; x1 = x0 + w + 2 * pad; y1 = y0 + h + 2 * pad; L_ = ln * k
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        hair(d, [(cx + sx * L_, cy), (cx, cy), (cx, cy + sy * L_)], GOLD, k, 3)

# ---------------------------------------------------------------- scenes (each one = what she is saying)
def sc_alena(t): return V.GROUND.copy()

def sc_logo(t):                                          # 3.3 - 3.98 «de White Room Group»: our logo between the two locations
    fr = V.GROUND.copy(); lg = V.END_LOGO.resize((480, round(480 * V.END_LOGO.height / V.END_LOGO.width)), Image.LANCZOS)
    k = ease_io(prog(t, 3.2, 0.4)) * (1 - ease_io(prog(t, 4.3, 0.4))); lg = lg.resize((round(lg.width * (0.96 + 0.04 * prog(t, 3.2, 1.6))), round(lg.height * (0.96 + 0.04 * prog(t, 3.2, 1.6)))), Image.LANCZOS)
    if lg is not None: put(fr, lg, W / 2, CT + CHH / 2, k, "mm")
    else: put(fr, text("WHITEROOM GROUP", MF(500, 64), CREAM + (255,), 8), W / 2, CT + CHH / 2, k, "mm")
    return fr

def sc_elegant(t):                                       # 6.45 - 8.45 «la cocina exterior más elegante que vas a ver»
    fr = V.GROUND.copy(); xcard(fr, t, [(6.3, "light"), (T("vas") - 0.25, "wide")])
    return fr

def sc_sculpt(t):                                        # 8.45 - 12.5 «por fuera, una escultura de acero. Nadie diría…»
    fr = V.GROUND.copy()
    V.label_swap(fr, [(8.45, "Por fuera"), (T("Nadie") - 0.1, "¿Una cocina?")], t)
    box = place(fr, open_frame(0), prog(t, 8.3, 0.4), 500)
    if not box: return fr
    lay, d = layer(); brackets(d, box, ease_io(prog(t, T("escultura") - 0.1, 0.6))); done(fr, lay)
    yb = box[1] + box[3] + 48
    gpill("Escultura de acero", prog(t, T("escultura") - 0.05, 0.4) * (1 - prog(t, T("Nadie") - 0.2, 0.2)), fr, W / 2, yb)
    gpill("Nadie diría que es una cocina", prog(t, T("Nadie"), 0.4), fr, W / 2, yb, fg=CREAM)
    return fr

T_OPEN = T("tapa") - 0.35                                 # the lid starts on «la tapa se eleva…», lights at the end ≈ «se enciende la luz»
T_CLIP = T("aparece") - 0.1                               # «y aparece una cocina completa»: real footage
T_MARK = T("Parrilla") - 0.15
def sc_open(t):                                          # 12.5 - 19.9 «hasta que la abres: la tapa se eleva … se enciende la luz»
    fr = V.GROUND.copy()
    V.label_swap(fr, [(12.0, "¿Una cocina?"), (T("Hasta") - 0.1, "Hasta que la abres"), (T("techo") - 0.2, "La tapa se convierte en techo"),
                      (T("enciende") - 0.1, "Se enciende la luz")], t)
    place(fr, open_frame((t - T_OPEN) * 24), 1.0, 500)
    return fr
def sc_full(t):                                          # «y aparece una cocina completa»
    fr = V.GROUND.copy(); V.label_swap(fr, [(T_CLIP, "Cocina completa")], t)
    pcard(fr, clip_frame(2.6 + (t - T_CLIP) * 0.9), 1.0, 0.5, 0.42)
    return fr
MARK = [("Parrilla", "Parrilla", (0.575, 0.66)), ("Inducción", "inducción", (0.733, 0.645)), ("Fregadero", "fregadero", (0.283, 0.64)),
        ("Nevera", "nevera", (0.393, 0.81)), ("Campana", "campana", (0.64, 0.37))]
def sc_marks(t):                                         # «parrilla, inducción, fregadero, nevera y campana»
    fr = V.GROUND.copy(); V.label_swap(fr, [(T_MARK, "Todo incluido")], t)
    box = place(fr, FRONT["gris"], 1.0, 560)
    x0, y0, w, h = box; lay, d = layer(); marks = []
    for i, (name, word, (fx, fy)) in enumerate(MARK):
        k = ease_out(prog(t, T(word) - 0.05, 0.3))
        if k <= 0: continue
        px, py = x0 + w * fx, y0 + h * fy; marks.append((name, fx, px, py, k))
        r = 9; d.ellipse([(px - r) * SS, (py - r) * SS, (px + r) * SS, (py + r) * SS], fill=GOLD + (int(255 * k),), outline=INK + (255,), width=2 * SS)
        rr = 18 + 4 * math.sin(t * 5 + i); d.ellipse([(px - rr) * SS, (py - rr) * SS, (px + rr) * SS, (py + rr) * SS], outline=GOLD + (int(150 * k),), width=2 * SS)
    done(fr, lay)
    for name, fx, px, py, k in marks:
        pl = pill(name, MF(600, 24), INK + (255,), GOLD + (255,), (16, 8))
        put(fr, pl, px + (-26 - pl.width if fx < 0.45 else 26), py - pl.height / 2, k)
    return fr

def sc_secret(t):                                        # «es como si tu jardín guardara un secreto»
    fr = V.GROUND.copy(); V.label_swap(fr, [(23.8, "Tu jardín guarda un secreto")], t)
    pcard(fr, PH["e"], 1.10 - 0.08 * ease_io(prog(t, 23.8, 2.6)), 0.5, 0.55); return fr

def sc_night(t):                                         # «cocinas al aire libre, con los tuyos, hasta que cae la noche»
    fr = V.GROUND.copy(); V.label_swap(fr, [(26.3, "Al aire libre"), (T("tuyos") - 0.2, "Con los tuyos"), (T("noche") - 0.4, "Hasta que cae la noche")], t)
    im = PH["dark"]; nk = 0.8 * ease_io(prog(t, T("noche") - 0.5, 1.3))
    if nk > 0: im = night(im, nk).convert("RGB")
    pcard(fr, im, 1.0 + 0.07 * prog(t, 26.3, 4.0), 0.45, 0.55); return fr

T_CLOSE = T("cierras") - 0.1
def sc_close(t):                                         # «y cuando terminas, la cierras y el secreto vuelve a esconderse»
    fr = V.GROUND.copy(); V.label_swap(fr, [(30.25, "Y cuando terminas"), (T_CLOSE, "La cierras"), (T("secreto", 31) - 0.1, "El secreto vuelve a esconderse")], t)
    place(fr, open_frame(len(OPEN) - 1 - (t - T_CLOSE) * 24 * 1.6), 1.0, 500); return fr

def sc_models(t):                                        # «cinco modelos»
    fr = V.GROUND.copy(); V.label_swap(fr, [(34.25, "Cinco modelos")], t); tc = T("Cinco") - 0.08
    g = 16; tw = (CWW - 2 * g) // 3; th = (CHH - g) // 2
    pos = [(0, 0), (1, 0), (2, 0), (0.5, 1), (1.5, 1)]
    for i, (k, (cx, ry)) in enumerate(zip(("light", "tv", "wide", "e", "dark"), pos)):
        a = ease_out(prog(t, tc + 0.18 * i, 0.35))
        if a <= 0: continue
        tile = _cover(PH[k], round(tw), round(th), 0.5, 0.55)
        x = CX0 + cx * (tw + g) + tw / 2; y = CT + ry * (th + g) + th / 2 + (1 - a) * 14
        S.frame_card(fr, tile, x, y, tw, th, a, 20)
    return fr

FIN = [("gris", "gris", "Gris claro"), ("grafito", "grafito", "Grafito"), ("cobre", "cobre", "Cobre")]
def sc_finish(t):                                        # «en gris claro, grafito o cobre»: the same kitchen changes colour in place
    fr = V.GROUND.copy()
    ts = [T(w, 35) - 0.1 for w, _, _ in FIN]
    V.label_swap(fr, [(35.8, "Tres acabados")], t)
    cur = max([i for i in range(3) if t >= ts[i]] or [0])
    place(fr, FRONT[FIN[cur - 1][1] if cur else FIN[0][1]], 1.0, 470, 650)
    if cur: place(fr, FRONT[FIN[cur][1]], ease_io(prog(t, ts[cur], 0.3)), 470, 650)
    for i in range(3):                                   # big colour name above the kitchen, crossfades with the word
        k = ease_io(prog(t, max(ts[i], 35.8), 0.3)) * (1 - ease_io(prog(t, ts[i + 1] if i < 2 else 1e9, 0.3)))
        if k > 0: put(fr, text(FIN[i][2], MF(500, 56), CREAM + (255,), 2), W / 2, 345 + (1 - k) * 8, k, "mm")
    return fr

def sc_imagine(t):                                       # «¿te imaginas cocinando así en tu jardín? Escribe «COCINA»…»
    fr = V.GROUND.copy()
    if t < T("Escribe") - 0.1: pcard(fr, PH["tv"], 1.0 + 0.06 * prog(t, 37.8, 2.4))
    else: pcard(fr, PH["wide"], 1.0 + 0.05 * prog(t, T("Escribe") - 0.1, 4.0))
    return fr

V.XF = 0.001
V.SCENES[:] = [(0.0, 3.1, sc_alena), (3.1, 4.9, sc_logo), (4.9, 6.3, sc_alena), (6.3, 8.45, sc_elegant), (8.45, 12.4, sc_sculpt),
               (12.4, T_CLIP, sc_open), (T_CLIP, T_MARK, sc_full), (T_MARK, 23.8, sc_marks), (23.8, 26.3, sc_secret),
               (26.3, 30.2, sc_night), (30.2, 34.25, sc_close), (34.25, 35.8, sc_models), (35.8, T("imaginas") - 0.3, sc_finish),
               (T("imaginas") - 0.3, 99, sc_imagine)]

# ---------------------------------------------------------------- sound
def make_sfx(path):
    SR = L.SR; total = np.zeros((int(TOTAL * SR) + SR * 2, 2))
    def add(t, snd, g):
        i = max(0, int(t * SR)); seg = snd * L.db(g); total[i:i + len(seg)] += seg[:len(total) - i]
    for w in ("Parrilla", "inducción", "fregadero", "nevera", "campana"): add(T(w), L.sfx_pop(1100, 650, 0.12), -21)
    add(T("Cinco") - 0.08, L.sfx_pop(1200, 700, 0.12), -19)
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
