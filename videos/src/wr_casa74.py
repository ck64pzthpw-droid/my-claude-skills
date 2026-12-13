#!/usr/bin/env python3
# Reel «CASA 74» (Polina 2026-12-08). Source: Alena lipsync ElevenLabs_video_sync-3_2026-12-08T20_18_45.mp4 (30 fps, 47 s).
# Self-contained engine on the current rules (light «Лён» ground, black watermark at y 150, no music, dark subtitles on the
# light ground / white with a letter shadow over Alena, never on her face, Alena always at the bottom in the split,
# ending = darkened photo + white logo + logo sound).
# The source loops a base clip: visible jumps at 8.17 16.37 24.57 32.77 s, a location change at 38.33 s, her hand over the
# face at 42.3–43.0 s, and weak lip-sync overall -> Alena is shown only ~12 s; the rest is full-screen isometric visuals.
# Usage: wr_casa74.py preview OUT_PREFIX t1,t2,... | wr_casa74.py full OUT.mp4
import os, sys, re, glob, math, wave, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SS = 1080, 1920, 30, 2
TMP = os.environ.get("TMP74", "/tmp/c74/render")
SRC = os.environ.get("SRC74", "/mnt/project-files/ElevenLabs_video_sync-3_2026-12-08T20_18_45.mp4")
RC = HERE + "/refs/c74/"

# palette «Лён» (brandbook 07.12)
BG = (245, 240, 232); WHITE = (255, 255, 255); BEIGE = (231, 220, 205); DBEIGE = (200, 179, 154)
INK = (31, 28, 25); INK2 = (51, 46, 41); MUTE = (107, 98, 88)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d) if d > 0 else float(t >= t0)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 3 * x * x - 2 * x * x * x
def lerp(a, b, k): return a + (b - a) * k
def MF(w, s): return ImageFont.truetype(f"{HERE}/fonts/montserrat-latin-{w}-normal.woff", s)
def alpha(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im
def text(s, f, fill=INK, tr=0.0):
    w = int(sum(f.getlength(c) for c in s) + tr * max(0, len(s) - 1)) + 8; asc, desc = f.getmetrics()
    im = Image.new("RGBA", (w, asc + desc + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 2
    for c in s: d.text((x, 2), c, font=f, fill=fill + (255,) if len(fill) == 3 else fill); x += f.getlength(c) + tr
    return im.crop(im.getbbox() or (0, 0, 1, 1))
def put(fr, im, x, y, a=1.0, anchor="lt"):
    if a <= 0: return
    if anchor == "mm": x, y = x - im.width / 2, y - im.height / 2
    elif anchor == "mt": x = x - im.width / 2
    fr.alpha_composite(alpha(im, a), (int(round(x)), int(round(y))))
class Canvas:                                            # supersampled vector layer
    def __init__(s, w=W, h=H): s.w, s.h = w, h; s.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(x * SS, y * SS) for x, y in pts]
    def line(s, pts, col, a=1.0, w=2.0): s.d.line(s.P(pts), fill=col + (int(255 * a),), width=max(1, int(w * SS)), joint="curve")
    def dash(s, p, q, col, a=1.0, w=1.4, dl=7):
        L = math.dist(p, q); n = max(1, int(L / dl))
        for i in range(0, n, 2): s.line([(lerp(p[0], q[0], i / n), lerp(p[1], q[1], i / n)), (lerp(p[0], q[0], (i + 1) / n), lerp(p[1], q[1], (i + 1) / n))], col, a, w)
    def poly(s, pts, col, a=1.0): s.d.polygon(s.P(pts), fill=col + (int(255 * a),))
    def rrect(s, box, r, fill=None, a=1.0, outline=None, w=2.0):
        s.d.rounded_rectangle([v * SS for v in box], r * SS, fill=fill + (int(255 * a),) if fill else None,
                              outline=outline + (int(255 * a),) if outline else None, width=int(w * SS) if outline else 0)
    def ell(s, box, fill=None, a=1.0, outline=None, w=2.0):
        s.d.ellipse([v * SS for v in box], fill=fill + (int(255 * a),) if fill else None, outline=outline + (int(255 * a),) if outline else None, width=int(w * SS) if outline else 0)
    def arc(s, box, a0, a1, col, a=1.0, w=2.0): s.d.arc([v * SS for v in box], a0, a1, fill=col + (int(255 * a),), width=int(w * SS))
    def done(s): return s.im.resize((s.w, s.h), Image.LANCZOS)
def partial(pts, k):                                     # polyline drawn up to fraction k of its length
    if k >= 1: return pts
    L = [math.dist(a, b) for a, b in zip(pts, pts[1:])]; tot = sum(L) * k; out = [pts[0]]
    for (a, b), l in zip(zip(pts, pts[1:]), L):
        if tot <= 0 or l == 0: break
        f = min(1, tot / l); out.append((lerp(a[0], b[0], f), lerp(a[1], b[1], f))); tot -= l
    return out

# ---------------------------------------------------------------- isometry
C30 = math.cos(math.radians(30))
def iso(x, y, z, o, s): return (o[0] + (x - y) * C30 * s, o[1] + (x + y) * 0.5 * s - z * s)
def iso_origin(cx, cy, dx, dy, dz, s):                  # origin so that the box (dx, dy, dz) is centred on (cx, cy)
    return (cx - (dx - dy) * C30 * s / 2, cy - ((dx + dy) * 0.5 * s - dz * s) / 2)
def solid(c, o, s, x0, y0, z0, dx, dy, dz, a=1.0, top=WHITE, front=BEIGE, side=DBEIGE, lw=2.0, edges=True):
    """a solid box: visible faces filled, ink outline (painter's order is the caller's job)"""
    P = lambda x, y, z: iso(x0 + x, y0 + y, z0 + z, o, s)
    T = [P(0, 0, dz), P(dx, 0, dz), P(dx, dy, dz), P(0, dy, dz)]; F = [P(0, dy, 0), P(dx, dy, 0), P(dx, dy, dz), P(0, dy, dz)]
    S_ = [P(dx, 0, 0), P(dx, dy, 0), P(dx, dy, dz), P(dx, 0, dz)]
    for poly_, col in ((T, top), (F, front), (S_, side)): c.poly(poly_, col, a)
    if edges:
        for pp in (T, F, S_): c.line(pp + [pp[0]], INK, a, lw)

HOUSE = (11.5, 6.45, 2.35)                               # CASA 74 (E70 Max) 11,5 × 6,45 × 2,35 m
LEG = 0.35
def house(c, o, s, k=1.0, a=1.0, fill=0.0, glass=0.0, facade=WHITE, z0=0.0, legs=True, dz=2.35, hidden=True, xo=0.0):
    """CASA 74 as line art: k draws the edges in, fill paints the faces, glass draws the panoramic glass wall on the front"""
    dx, dy = HOUSE[0], HOUSE[1]; zb = z0 + (LEG if legs else 0)
    P = lambda x, y, z: iso(x + xo, y, z + zb, o, s)
    if fill > 0:
        side = tuple(int(v * 0.86) for v in facade)
        c.poly([P(0, 0, dz), P(dx, 0, dz), P(dx, dy, dz), P(0, dy, dz)], tuple(min(255, int(v * 1.0)) for v in facade), a * fill)
        c.poly([P(0, dy, 0), P(dx, dy, 0), P(dx, dy, dz), P(0, dy, dz)], tuple(int(v * 0.93) for v in facade), a * fill)
        c.poly([P(dx, 0, 0), P(dx, dy, 0), P(dx, dy, dz), P(dx, 0, dz)], side, a * fill)
    if glass > 0:                                        # glass wall on the long front, in a rounded frame
        g0, g1, gz0, gz1 = 0.45, dx - 0.45, 0.28, dz - 0.32
        c.poly([P(g0, dy, gz0), P(g1, dy, gz0), P(g1, dy, gz1), P(g0, dy, gz1)], (58, 66, 70), a * 0.78 * glass)
        c.poly([P(g0, dy, gz1 - 0.5), P(g0 + 2.2, dy, gz1), P(g0 + 1.2, dy, gz1), P(g0, dy, gz1 - 0.3)], WHITE, a * 0.18 * glass)
        for i in range(1, 9):
            xx = lerp(g0, g1, i / 9); kk = clamp(glass * 1.6 - i * 0.07)
            if kk > 0: c.line([P(xx, dy, gz0), P(xx, dy, lerp(gz0, gz1, kk))], (225, 222, 216), a * 0.9, 2.0)
        c.line([P(g0, dy, gz0), P(g1, dy, gz0), P(g1, dy, gz1), P(g0, dy, gz1), P(g0, dy, gz0)], INK, a * glass, 2.0)
        for i in range(3):                               # small windows on the short side
            yy = lerp(1.0, dy - 1.0, (i + 0.5) / 3)
            c.poly([P(dx, yy - 0.18, 0.9), P(dx, yy + 0.18, 0.9), P(dx, yy + 0.18, 1.9), P(dx, yy - 0.18, 1.9)], (58, 66, 70), a * 0.7 * glass)
    v = [(x, y, z) for x in (0, dx) for y in (0, dy) for z in (0, dz)]
    E = [((0, dy, 0), (dx, dy, 0)), ((dx, 0, 0), (dx, dy, 0)), ((dx, dy, 0), (dx, dy, dz)), ((0, dy, 0), (0, dy, dz)),
         ((dx, 0, 0), (dx, 0, dz)), ((0, 0, dz), (dx, 0, dz)), ((dx, 0, dz), (dx, dy, dz)), ((dx, dy, dz), (0, dy, dz)), ((0, dy, dz), (0, 0, dz))]
    HID = [((0, 0, 0), (dx, 0, 0)), ((0, 0, 0), (0, dy, 0)), ((0, 0, 0), (0, 0, dz))]
    n = len(E)
    for i, (p, q) in enumerate(E):
        kk = clamp(k * n * 0.75 - i * 0.6)
        if kk <= 0: continue
        pa, pb = P(*p), P(*q); c.line([pa, (lerp(pa[0], pb[0], kk), lerp(pa[1], pb[1], kk))], INK, a, 2.4)
    if hidden and k >= 1 and fill < 0.5:
        for p, q in HID: c.dash(P(*p), P(*q), MUTE, a * 0.5, 1.4, 8)
    if legs and k > 0.5:                                 # the house stands on steel legs
        for x in (0.6, dx / 2, dx - 0.6):
            for y in (0.6, dy - 0.6):
                if y < 1 and x < dx - 1: continue
                p = iso(x + xo, y, z0 + LEG, o, s); q = iso(x + xo, y, z0, o, s); c.line([p, q], INK, a * clamp(k * 2 - 1), 3.0)
def dim(fr, p0, p1, off, label, k, f=None, a=1.0):
    """dimension line parallel to p0-p1, shifted by off, label in an ink pill"""
    if k <= 0: return
    f = f or MF(600, 28); kk = eio(clamp(k * 1.4))
    A_ = (p0[0] + off[0], p0[1] + off[1]); B_ = (p1[0] + off[0], p1[1] + off[1]); bb = (lerp(A_[0], B_[0], kk), lerp(A_[1], B_[1], kk))
    c = Canvas(); c.line([A_, bb], INK, 0.85 * a, 1.6)
    for p, q in ((p0, A_), (p1, B_)):
        if q is B_ and kk < 1: continue
        c.line([(lerp(p[0], q[0], 0.25), lerp(p[1], q[1], 0.25)), (q[0] + off[0] * 0.15, q[1] + off[1] * 0.15)], INK, 0.6 * a, 1.2)
    fr.alpha_composite(c.done())
    kl = prog(k, 0.55, 0.45)
    if kl > 0: put(fr, pill(label, f, BG, INK), (A_[0] + B_[0]) / 2, (A_[1] + B_[1]) / 2, eo(kl) * a, "mm")
def pill(s, f, fg, bg, pad=(20, 11)):
    t = text(s, f, fg); w, h = t.width + 2 * pad[0], t.height + 2 * pad[1]
    c = Canvas(w, h); c.rrect([0, 0, w - 1, h - 1], h / 2, fill=bg); im = c.done(); im.alpha_composite(t, (pad[0], pad[1])); return im

# ---------------------------------------------------------------- photos
def load(p): return Image.open(p).convert("RGB")
EXT = load(RC + "ext_olivos.png"); BED = load(RC + "int_dormitorio.png"); BED2 = load(RC + "int_dormitorio2.png"); INT = load(RC + "int_salon.png"); PLAN = Image.open(RC + "plan_3d.png").convert("RGBA")
def crop_rel(im, x0, y0, x1, y1): w, h = im.size; return im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
EXT_WIDE = crop_rel(EXT, 0, 200 / 700, 1, 543 / 700)    # the whole house, sky and gravel trimmed (never crop the house)
EXT_MID = crop_rel(EXT, 0, 150 / 700, 1, 600 / 700)
INT_SQ = INT
def card(fr, img, cx, cy, w, h, a=1.0, z=1.0, r=26, zc=(0.5, 0.5)):
    if a <= 0: return
    iw, ih = img.size; tw = iw / z; th = tw * h / w
    if th > ih / z: th = ih / z; tw = th * w / h
    x0 = (iw - tw) * zc[0]; y0 = (ih - th) * zc[1]
    im = img.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + tw, y0 + th)).convert("RGBA")
    m = Canvas(w, h); m.rrect([0, 0, w - 1, h - 1], r, fill=(255, 255, 255)); im.putalpha(m.done().getchannel("A"))
    put(fr, im, cx - w / 2, cy - h / 2, a)

# ---------------------------------------------------------------- words and timings (no ASR: syllables inside the pauses)
SEGS = [(0.34, 5.23, "Esta es la CASA 74, la joya de nuestra colección en WHITEROOM Group."),
        (5.83, 11.91, "74 metros cuadrados, grandes ventanales panorámicos y un diseño elegante."),
        (12.33, 13.17, "En su interior:"),
        (13.48, 16.09, "un salón-comedor lleno de luz natural,"),
        (16.43, 19.62, "dormitorios, cocina, baño completo,"),
        (19.79, 22.39, "climatización y tecnología inteligente."),
        (22.89, 24.30, "Personalízala a tu gusto:"),
        (24.67, 26.35, "fachada, mobiliario,"),
        (26.62, 29.55, "suelo radiante e incluso un proyector."),
        (30.06, 31.38, "¿Necesitas más espacio?"),
        (31.76, 35.09, "Añade una segunda planta y duplica su superficie."),
        (35.53, 39.47, "La fabricamos e instalamos en tu terreno en solo cuatro meses,"),
        (39.65, 42.49, "con un precio fijo desde la firma del contrato."),
        (42.88, 46.85, "Escribe «CASA» en comentarios y te ayudamos a elegir la tuya.")]
SPOKEN = {"74": "setentaycuatro", "WHITEROOM": "uaitrum", "Group": "grup"}
def syl(w):
    w = SPOKEN.get(re.sub(r"[^\wáéíóúñ]", "", w), w).lower()
    return max(1, len(re.findall(r"[aeiouáéíóúü]+", w)))
WORDS = []                                               # (word, start, end)
for t0, t1, s in SEGS:
    ws = s.split(); n = [syl(w) + (0.6 if w[-1] in ",:" else 0) for w in ws]; tot = sum(n); t = t0
    for w, k in zip(ws, n):
        d = (t1 - t0) * k / tot; WORDS.append((w, t, t + d)); t += d
def T(word, after=0.0):
    for w, a, b in WORDS:
        if a >= after - 0.01 and re.sub(r"[^\wáéíóúñ]", "", w).lower() == word.lower(): return a
    raise KeyError(word)
# v6 (Polina): subtitles as in the earlier Reels: a small lead line + a big accent line («=»), words appear one by one
CHUNKS_TXT = ["Esta es / =la CASA 74,", "la joya de nuestra colección / =en WHITEROOM Group.", "=74 metros cuadrados,",
              "grandes / =ventanales panorámicos", "y un diseño / =elegante.", "En su / =interior:", "un salón-comedor / =lleno de luz natural,",
              "=dormitorios, cocina, / =baño completo,", "climatización y / =tecnología inteligente.", "Personalízala / =a tu gusto:",
              "=fachada, mobiliario,", "suelo radiante e incluso / =un proyector.", "¿Necesitas / =más espacio?",
              "Añade / =una segunda planta", "y duplica / =su superficie.", "La fabricamos e instalamos / =en tu terreno",
              "en solo / =cuatro meses,", "con un / =precio fijo", "desde la firma / =del contrato.", "Escribe / =«CASA»",
              "en comentarios / y te ayudamos", "a elegir / =la tuya."]
F_SMALL = MF(500, 40); SUB_MAXW = 900
def tw(f, s_, tr): return sum(f.getlength(c) for c in s_) + tr * max(0, len(s_) - 1)
CHUNKS = []; _i = 0
for ct in CHUNKS_TXT:
    rows = []
    for ln in ct.split("/"):
        ln = ln.strip(); big = ln.startswith("="); ws = ln.lstrip("=").split()
        assert [w for w, _, _ in WORDS[_i:_i + len(ws)]] == ws, ct
        row = [(re.sub(r"\.$", "", w), a) for w, a, _ in WORDS[_i:_i + len(ws)]]; _i += len(ws)   # no trailing periods
        if big:
            s_ = " ".join(w for w, _ in row); size = 78
            while size > 44:
                f = MF(600, size); tr = -0.02 * size
                if tw(f, s_, tr) <= SUB_MAXW: break
                size -= 2
            rows.append((big, row, f, tr, size * 1.04))
        else: rows.append((big, row, F_SMALL, 0.0, 52))
    th = sum(r[4] for r in rows); y = -th / 2; items = []
    for big, row, f, tr, lh in rows:                     # every line centred
        lw = tw(f, " ".join(w for w, _ in row), tr); x = -lw / 2; sp = f.getlength(" ") + tr
        for w, ts in row: items.append((w, ts, big, f, tr, x, y - (lh * 0.1 if big else 0))); x += tw(f, w, tr) + sp
        y += lh
    st = rows[0][1][0][1] - 0.05; CHUNKS.append([items, st, WORDS[_i - 1][2]])
assert _i == len(WORDS)
for a_, b_ in zip(CHUNKS, CHUNKS[1:]): a_[2] = min(b_[1], a_[2] + 0.6)
CHUNKS[-1][2] += 0.1
def subs(fr, t, cy, dark):
    for items, a, b in CHUNKS:
        if not (a <= t < b): continue
        out = 1 - eio(prog(t, b - 0.1, 0.1))
        H2 = 420; txt = Image.new("RGBA", (W, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
        for mode, wgt in ((1, dark), (0, 1 - dark)):
            if wgt <= 0.01: continue
            lay = Image.new("RGBA", (W, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); base = INK if mode else WHITE
            for w, ts, big, f, tr, x, y in items:
                k = prog(t, ts - 0.04, 0.2 if big else 0.14)
                if k <= 0: continue
                k = eo(k)
                if big: al = 0.35 + 0.65 * k; dy = (1 - k) * 26
                else: al = k; dy = (1 - k) * 12
                xx = W / 2 + x
                for ch in w: d.text((xx, H2 / 2 + y + dy), ch, font=f, fill=base + (int(255 * al * out * wgt),)); xx += f.getlength(ch) + tr
            if not mode:                                 # white over Alena: a soft shadow under the letters only
                sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6)))
                txt.alpha_composite(sh, (0, 4))
            txt.alpha_composite(lay)
        fr.alpha_composite(txt, (0, int(cy - H2 / 2)))

# ---------------------------------------------------------------- layout: seam = bottom edge of the visual panel (0 Alena full, P split, H visual full)
P = 1000
T_IN = T("CASA") - 0.05
SEAM = [(0, 0), (T_IN + 0.45, 0), (T_IN + 1.05, P), (5.25, P), (5.6, H), (44.6, H), (45.05, 0), (99, 0)]
JUMPS = [8.17, 16.37, 24.57, 32.77, 38.33]; HAND = (42.25, 43.05)
def seam(t):
    for (a0, v0), (a1, v1) in zip(SEAM, SEAM[1:]):
        if a0 <= t <= a1: return lerp(v0, v1, eio((t - a0) / (a1 - a0)) if a1 > a0 else 1)
    return 0
for j in JUMPS: assert all(seam(j + d) >= H - 1 for d in (-0.07, 0, 0.07)), j
assert all(seam(x) >= H - 1 for x in np.arange(HAND[0], HAND[1], 0.03))
# v8 (Polina): on «Personalízala a tu gusto» the picture softly dissolves to Alena full screen and back (no slide)
PA = [(0, 1), (22.5, 1), (22.85, 0), (23.9, 0), (24.25, 1), (99, 1)]   # the ground over Alena
CA = [(0, 1), (22.2, 1), (22.5, 0), (24.25, 0), (24.5, 1), (99, 1)]   # the picture on the ground: dip through the ground, no double exposure
def _kf(K, t):
    for (a0, v0), (a1, v1) in zip(K, K[1:]):
        if a0 <= t <= a1: return lerp(v0, v1, eio((t - a0) / (a1 - a0)))
    return 1
def panel_alpha(t):
    for (a0, v0), (a1, v1) in zip(PA, PA[1:]):
        if a0 <= t <= a1: return lerp(v0, v1, eio((t - a0) / (a1 - a0)))
    return 1
assert all(panel_alpha(j) >= 0.999 for j in JUMPS)
def fullness(t): return clamp((seam(t) - P) / (H - P))

# ---------------------------------------------------------------- Alena
GIRL = []
def extract():
    d = TMP + "/girl"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
def girl(t, s):
    g = Image.open(GIRL[min(int(round(t * FPS)), len(GIRL) - 1)]).convert("RGB")
    head = 375 if t < 38.33 else 290                     # top of her head in the source, per location
    z = lerp(1.0, 1.16, s); y0 = lerp(0, P + 50 - head * z, s)
    if t >= 44.0:                                        # full screen at the end: a slow push
        z = 1.0 + 0.05 * prog(t, 44.0, 3.2); y0 = -(z - 1) * 600
    if z == 1 and y0 == 0: return g
    gw, gh = int(W * z), int(H * z); gg = g.resize((gw, gh), Image.LANCZOS)
    out = Image.new("RGB", (W, H), BG); out.paste(gg, (int((W - gw) / 2), int(y0))); return out

# ---------------------------------------------------------------- scenes (draw on a transparent layer, positions by fullness f)
def cy_of(f): return lerp(520, 820, f)                   # centre of the content area: split panel / full screen
F_BIG = MF(200, 150); F_CAP = MF(600, 26); F_TAG = MF(600, 28)

VIDS = {}
def vid_frame(name, t0, dur, t):                         # Polina's walk-through clips (1280×720, 24 fps), stretched to dur s
    key = (name, dur)                                    # v4: motion-interpolated to 30 fps at the exact length (no judder)
    if key not in VIDS:
        d = f"{TMP}/{name}_{dur:.2f}"; os.makedirs(d, exist_ok=True)
        if not glob.glob(d + "/*.jpg"):
            f = dur / 4.0417
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", RC + name + ".mp4", "-vf",
                            f"setpts={f:.5f}*PTS,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", "-q:v", "2", d + "/s_%04d.jpg"], check=True)
        VIDS[key] = sorted(glob.glob(d + "/*.jpg"))
    fs = VIDS[key]; return load(fs[min(len(fs) - 1, max(0, int(round((t - t0) * FPS))))])
INTRO_END = 5.45
def intro_im(t): return vid_frame("seedance2", T_IN, round(INTRO_END - T_IN - 0.1, 2), t)   # v3: through the glass into the bedroom
def sc_intro(t, f):                                      # «Esta es la CASA 74, la joya…»: the house photo, slow push
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= T_IN + 1.05: card(fr, intro_im(t), W / 2, 520, 960, 540, 1)
    return fr
def intro_overlay(fr, t):                                # the card rises over Alena and glides into the panel
    if not (T_IN <= t < T_IN + 1.05): return
    u = eio(prog(t, T_IN, 1.0)); w = int(lerp(900, 960, u)); h = int(w * 540 / 960)
    card(fr, intro_im(t), W / 2, lerp(H + 150, 520, u), w, h, eo(prog(t, T_IN, 0.25)))

def house_at(f, s=None, dz=2.35, extra=0.0, cy=None):
    s = s or lerp(40, 56, f); cy = cy if cy is not None else cy_of(f)
    return iso_origin(W / 2, cy, HOUSE[0], HOUSE[1], dz + LEG + extra, s), s
T_74, T_MET, T_VEN, T_ELE = T("74", 5), T("metros"), T("ventanales"), T("diseño")
def sc_size(t, f):                                       # «74 metros cuadrados, grandes ventanales… diseño elegante»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o, s = house_at(1, 48, cy=760)
    kp = eio(prog(t, T_ELE - 0.1, 0.6))                 # the drawing turns into the real house
    if kp < 1:
        c = Canvas(); house(c, o, s, k=eo(prog(t, 5.55, 1.4)), a=1 - kp, fill=0.9 * prog(t, 6.8, 0.6), glass=eio(prog(t, T_VEN - 0.1, 1.2))); fr.alpha_composite(c.done())
        dx, dy, dz = HOUSE; z = LEG; a = 1 - kp
        dim(fr, iso(0, dy, z, o, s), iso(dx, dy, z, o, s), (-C30 * 70, 35), "11,5 m", prog(t, T_MET - 0.1, 0.8), a=a)
        dim(fr, iso(dx, 0, z, o, s), iso(dx, dy, z, o, s), (C30 * 70, 35), "6,45 m", prog(t, T_MET + 0.3, 0.8), a=a)
        dim(fr, iso(dx, 0, z, o, s), iso(dx, 0, z + dz, o, s), (C30 * 60, -35), "2,35 m", prog(t, T_MET + 0.7, 0.8), a=a)
        k = eo(prog(t, T_74 - 0.05, 0.6)) * (1 - kp)
        if k > 0:
            n = text("74 m²", F_BIG, INK); put(fr, n, W / 2 - n.width / 2, 1250 + (1 - k) * 20, k)
    if kp > 0: card(fr, EXT_MID, W / 2, 800, 1000, 643, kp, 1.0 + 0.03 * prog(t, T_ELE, 2.5))
    return fr

T_LUZ = T("luz")
SC_INT = (12.05, 16.5)
def sc_interior(t, f):                                   # «En su interior: un salón-comedor lleno de luz natural»: Polina's walk-through video
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im = vid_frame("seedance1", SC_INT[0], SC_INT[1] - SC_INT[0] - 0.1, t)
    card(fr, im, W / 2, 820, 1000, 800, 1, 1.0)
    k = 0
    if k > 0:
        y = np.linspace(0, 1, 1000)[None, :]; x = np.linspace(0, 1, 1000)[:, None]
        m = np.clip((y * 0.8 + (1 - x) * 0.4 - 0.45), 0, 1) * k
        g = np.zeros((1000, 1000, 4), np.uint8); g[..., 0] = 255; g[..., 1] = 236; g[..., 2] = 205; g[..., 3] = (m * 255).astype(np.uint8)
        gl = Image.fromarray(g); mk = Canvas(1000, 1000); mk.rrect([0, 0, 999, 999], 26, fill=(255, 255, 255))
        gl.putalpha(Image.fromarray(np.minimum(np.asarray(gl.getchannel("A")), np.asarray(mk.done().getchannel("A")))))
        fr.alpha_composite(gl, (40, 340))
    return fr

# plan: rooms in file pixels (2787 × 1958)
ROOMS = {"bed": [(73, 183, 900, 919), (73, 961, 900, 1631)], "kit": [(943, 183, 2203, 572)], "bath": [(2251, 183, 2708, 1631)],
         "liv": [(943, 572, 2203, 1631)]}
PL_W = 1000; PL_S = PL_W / PLAN.width; PL_H = int(PLAN.height * PL_S)
PLAN_SM = PLAN.resize((PL_W, PL_H), Image.LANCZOS)
T_DOR, T_COC, T_BAN, T_CLI, T_TEC = T("dormitorios"), T("cocina"), T("baño"), T("climatización"), T("tecnología")
def icon(kind, sz=64, col=INK, k=1.0):
    c = Canvas(sz, sz); s = sz / 64
    if kind == "luz":
        c.arc([18 * s, 8 * s, 46 * s, 36 * s], 135, 405, col, k, 2.2); c.line([(24 * s, 33 * s), (24 * s, 44 * s), (40 * s, 44 * s), (40 * s, 33 * s)], col, k, 2.2)
        c.line([(26 * s, 50 * s), (38 * s, 50 * s)], col, k, 2.2); c.line([(28 * s, 55 * s), (36 * s, 55 * s)], col, k, 2.2)
    elif kind == "clima":
        for ang in (90, 30, -30):
            r = math.radians(ang); dx_, dy_ = math.cos(r) * 22 * s, math.sin(r) * 22 * s
            c.line([(32 * s - dx_, 32 * s + dy_), (32 * s + dx_, 32 * s - dy_)], col, k, 2.2)
            for sg in (1, -1):
                ex, ey = 32 * s + sg * dx_ * 0.75, 32 * s - sg * dy_ * 0.75; r2 = math.radians(ang + 40 * sg)
                c.line([(ex, ey), (ex - sg * math.cos(r2 - math.radians(80 * sg)) * 0, ey)], col, k, 2.0)
        c.ell([27 * s, 27 * s, 37 * s, 37 * s], outline=col, a=k, w=2.0)
    elif kind == "cortinas":
        c.line([(8 * s, 12 * s), (56 * s, 12 * s)], col, k, 2.4)
        for x0_, sg in ((12, 1), (52, -1)):
            pts = [(x0_ * s + sg * 3 * s * math.sin(i / 3) , 14 * s + i * 2.4 * s) for i in range(17)]; c.line(pts, col, k, 2.0)
            c.line([(x0_ * s, 14 * s), (x0_ * s + sg * 14 * s, 14 * s), (x0_ * s + sg * 10 * s, 54 * s)], col, k, 2.0)
    elif kind == "acceso":
        c.rrect([16 * s, 28 * s, 48 * s, 54 * s], 5 * s, outline=col, a=k, w=2.2); c.arc([22 * s, 12 * s, 42 * s, 40 * s], 180, 360, col, k, 2.2)
        c.line([(22 * s, 26 * s), (22 * s, 29 * s)], col, k, 2.2); c.line([(42 * s, 26 * s), (42 * s, 29 * s)], col, k, 2.2)
        c.ell([29 * s, 37 * s, 35 * s, 43 * s], fill=col, a=k)
    elif kind == "lock":
        c.rrect([16 * s, 28 * s, 48 * s, 54 * s], 5 * s, fill=col, a=k); c.arc([22 * s, 12 * s, 42 * s, 40 * s], 180, 360, col, k, 3.0)
        c.line([(22 * s, 26 * s), (22 * s, 29 * s)], col, k, 3.0); c.line([(42 * s, 26 * s), (42 * s, 29 * s)], col, k, 3.0)
    return c.done()
def chip(label, ic=None, dark=True):
    f = F_TAG; t_ = text(label, f, BG if dark else INK); icw = 40 if ic else 0
    w, h = t_.width + 44 + icw, 58; c = Canvas(w, h); c.rrect([0, 0, w - 1, h - 1], h / 2, fill=INK if dark else WHITE)
    im = c.done()
    if ic: im.alpha_composite(icon(ic, 34, BG if dark else INK), (18, 12))
    im.alpha_composite(t_, (22 + icw, (h - t_.height) // 2)); return im
def sc_plan(t, f):                                       # «dormitorios, cocina, baño completo, climatización y tecnología inteligente»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x0, y0 = 40, 290
    kb = eo(prog(t, T_DOR - 0.05, 0.45)) * (1 - eio(prog(t, T_CLI - 0.05, 0.35)))
    T_SW = (T_DOR + T_CLI) / 2                            # v5: the main bedroom, then the second one (Polina's two renders)
    if kb > 0:
        ka = 1 - eio(prog(t, T_SW - 0.2, 0.2)); k2 = eio(prog(t, T_SW, 0.25))
        if ka > 0: card(fr, BED, W / 2, 1300 + (1 - kb) * 20, 1000, 480, kb * ka, 1.0 + 0.04 * prog(t, T_DOR, 3.5), zc=(0.5, 0.55))
        if k2 > 0: card(fr, BED2, W / 2, 1300, 1000, 480, kb * k2, 1.0 + 0.04 * prog(t, T_SW, 2.5), zc=(0.45, 0.55))
    put(fr, PLAN_SM, x0, y0 + (1 - eo(prog(t, 16.45, 0.5))) * 20, eo(prog(t, 16.45, 0.4)))
    def box(r): return (x0 + r[0] * PL_S, y0 + r[1] * PL_S, x0 + r[2] * PL_S, y0 + r[3] * PL_S)
    marks = [("bed", T_DOR - 0.1, "2 dormitorios"), ("kit", T_COC - 0.1, "Cocina"), ("bath", T_BAN - 0.1, "Baño")]
    c = Canvas()
    for key, ts, _ in marks:
        k = eio(prog(t, ts, 0.4))
        for r in ROOMS[key]:
            if k > 0: b = box(r); c.rrect([b[0] + 6, b[1] + 6, b[2] - 6, b[3] - 6], 14, outline=INK, a=k, w=4)
    fr.alpha_composite(c.done())
    for key, ts, lab in marks:
        k = eo(prog(t, ts + 0.1, 0.4))
        if k <= 0: continue
        r = ROOMS[key][0] if key != "bed" else (ROOMS["bed"][0][0], ROOMS["bed"][0][1], ROOMS["bed"][0][2], ROOMS["bed"][1][3])
        b = box(r); ch = chip(lab)
        if key == "bath": ch = ch.rotate(90, expand=True, resample=Image.BICUBIC)
        put(fr, ch, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + (1 - k) * 10, k, "mm")
    k = eo(prog(t, T_CLI - 0.1, 0.4))                    # climatización: chip in the living room
    if k > 0:
        b = box(ROOMS["liv"][0]); put(fr, chip("Climatización", "clima"), (b[0] + b[2]) / 2, b[1] + 0.62 * (b[3] - b[1]), k, "mm")
    labels = [("luz", "Luz"), ("clima", "Clima"), ("cortinas", "Cortinas"), ("acceso", "Acceso")]
    for i, (ic, lab) in enumerate(labels):              # tecnología inteligente: 4 smart-home tiles under the plan
        k = eo(prog(t, T_TEC - 0.15 + i * 0.22, 0.45))
        if k <= 0: continue
        tw_, th_ = 225, 190; cx = 40 + tw_ / 2 + i * (tw_ + 33); cy = 1175
        cc = Canvas(tw_, th_); cc.rrect([0, 0, tw_ - 1, th_ - 1], 22, fill=WHITE, outline=BEIGE, w=2); tile = cc.done()
        tile.alpha_composite(icon(ic, 72), ((tw_ - 72) // 2, 30)); lt = text(lab, F_CAP, INK); tile.alpha_composite(lt, ((tw_ - lt.width) // 2, 128))
        put(fr, tile, cx - tw_ / 2, cy - th_ / 2 + (1 - k) * 24, k)
    return fr

# custom options
T_FAC, T_MOB, T_SUE, T_PRO = T("fachada"), T("mobiliario"), T("suelo"), T("proyector")
FACADES = [(WHITE, "Blanco"), ((62, 60, 58), "Grafito"), (DBEIGE, "Arena")]
def facade_at(t, t0):
    i = int(max(0, t - t0) / 0.7) % 3; return FACADES[i]
def mini_house(fr, cx, cy, s, t, t0, a=1.0):
    col, name = facade_at(t, t0); o = iso_origin(cx, cy, HOUSE[0], HOUSE[1], HOUSE[2] + LEG, s)
    c = Canvas(); house(c, o, s, 1, a, fill=1.0, glass=1.0, facade=col, hidden=False); fr.alpha_composite(c.done())
    return name
def sc_custom_split(t, f):                               # «Personalízala a tu gusto»: the house changes its facade colour
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cy = cy_of(f) + lerp(10, -30, f)
    mini_house(fr, W / 2, cy, lerp(38, 56, f), t, 22.75, eo(prog(t, 22.45, 0.4)))
    col, name = facade_at(t, 22.75)
    for i, (cc, nm) in enumerate(FACADES):              # swatches under the house
        x = W / 2 + (i - 1) * 90; y = cy + lerp(200, 250, f); c = Canvas()
        c.ell([x - 26, y - 26, x + 26, y + 26], fill=cc, outline=INK if nm == name else BEIGE, w=3 if nm == name else 2); fr.alpha_composite(alpha(c.done(), eo(prog(t, 22.6 + i * 0.12, 0.3))))
    return fr
TILE = 470
def tile_base(lab):
    c = Canvas(TILE, TILE); c.rrect([0, 0, TILE - 1, TILE - 1], 28, fill=WHITE, outline=BEIGE, w=2); im = c.done()
    lt = text(lab, MF(600, 30), INK); im.alpha_composite(lt, ((TILE - lt.width) // 2, TILE - 62)); return im
def v_sofa(t, k):                                        # v4: a friendly front-view living corner (sofa, lamp, plant, rug)
    im = tile_base("Mobiliario"); c = Canvas(TILE, TILE)
    WARM, WARM2, CUSH, CUSH2 = (214, 194, 168), (188, 166, 140), (240, 232, 220), (247, 242, 234)
    c.ell([80, 334, 372, 366], fill=BEIGE)                                            # rug
    c.line([(36, 350), (436, 350)], DBEIGE, 1, 2)                                     # floor
    for x in (118, 332):                                                              # legs
        c.poly([(x - 4, 316), (x + 4, 316), (x + 2, 344), (x - 2, 344)], INK)
    c.rrect([112, 168, 338, 268], 26, fill=WARM, outline=INK, w=2.2)                  # back
    for x0 in (138, 228):                                                             # back cushions
        c.rrect([x0, 184, x0 + 84, 258], 20, fill=CUSH2, outline=INK, w=1.8)
    c.rrect([100, 292, 350, 318], 10, fill=WARM2, outline=INK, w=2.0)                 # base
    for x0 in (136, 226):                                                             # seat cushions
        c.rrect([x0, 252, x0 + 88, 300], 14, fill=CUSH, outline=INK, w=1.8)
    c.rrect([92, 212, 140, 318], 22, fill=WARM, outline=INK, w=2.2)                   # arms
    c.rrect([310, 212, 358, 318], 22, fill=WARM, outline=INK, w=2.2)
    c.rrect([150, 214, 196, 254], 12, fill=DBEIGE, outline=INK, w=1.6)                # accent pillow
    c.d.ellipse([(370 * SS, 150 * SS), (430 * SS, 250 * SS)], fill=(255, 226, 180, 70))   # warm light
    c.ell([384, 343, 416, 353], fill=INK)                                             # floor lamp
    c.line([(400, 346), (400, 168)], INK, 1, 2.4)
    c.poly([(374, 168), (426, 168), (416, 122), (384, 122)], (243, 230, 210))
    c.line([(374, 168), (426, 168), (416, 122), (384, 122), (374, 168)], INK, 1, 2)
    c.rrect([42, 306, 80, 350], 8, fill=DBEIGE, outline=INK, w=1.8)                   # plant
    for ang, ln in ((-60, 50), (-30, 62), (0, 70), (30, 60), (58, 48)):
        r = math.radians(ang - 90); bx, by = 61, 306; tx, ty = bx + math.cos(r) * ln, by + math.sin(r) * ln
        nx, ny = -math.sin(r) * 8, math.cos(r) * 8; mx, my = (bx + tx) / 2, (by + ty) / 2
        c.poly([(bx, by), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)], (122, 146, 104))
    im.alpha_composite(alpha(c.done(), k)); return im
def v_floor(t, t0):
    im = tile_base("Suelo radiante"); s = 60; o = iso_origin(TILE / 2, 215, 4.2, 3.2, 0.2, s); c = Canvas(TILE, TILE)
    solid(c, o, s, 0, 0, 0, 4.2, 3.2, 0.2, top=(250, 247, 242))
    pts = []
    for j in range(6):                                   # serpentine heating pipe
        y = 0.35 + j * 0.5; xs = (0.35, 3.85) if j % 2 == 0 else (3.85, 0.35)
        pts += [iso(xs[0], y, 0.2, o, s), iso(xs[1], y, 0.2, o, s)]
    c.line(partial(pts, eio(prog(t, t0, 1.0))), (180, 95, 60), 1, 3.2)
    kh = prog(t, t0 + 0.7, 0.6)
    for i in range(3):                                   # warm air rising
        x0 = TILE / 2 + (i - 1) * 90; yb = 170 - ((t * 40 + i * 25) % 50)
        c.line([(x0 + 8 * math.sin((yb - y) / 14), y) for y in np.linspace(yb, yb - 70, 12)], DBEIGE, kh * 0.9, 3)
    im.alpha_composite(c.done()); return im
def v_proj(t, t0):
    im = tile_base("Proyector"); s = 64; o = iso_origin(TILE / 2, 205, 3.6, 3.6, 2.6, s); c = Canvas(TILE, TILE)
    c.poly([iso(0, 0, 0, o, s), iso(3.6, 0, 0, o, s), iso(3.6, 3.6, 0, o, s), iso(0, 3.6, 0, o, s)], (247, 243, 236))
    c.poly([iso(0, 0, 0, o, s), iso(3.6, 0, 0, o, s), iso(3.6, 0, 2.6, o, s), iso(0, 0, 2.6, o, s)], BEIGE)
    c.poly([iso(0, 0, 0, o, s), iso(0, 3.6, 0, o, s), iso(0, 3.6, 2.6, o, s), iso(0, 0, 2.6, o, s)], (238, 229, 216))
    for a_, b_ in [((0, 0, 0), (3.6, 0, 0)), ((0, 0, 0), (0, 3.6, 0)), ((0, 0, 0), (0, 0, 2.6)), ((3.6, 0, 0), (3.6, 0, 2.6)), ((0, 3.6, 0), (0, 3.6, 2.6))]:
        c.line([iso(*a_, o, s), iso(*b_, o, s)], INK, 1, 2)
    kb = eio(prog(t, t0 + 0.1, 0.5))
    scr = [iso(0.5, 0, 0.7, o, s), iso(3.1, 0, 0.7, o, s), iso(3.1, 0, 2.2, o, s), iso(0.5, 0, 2.2, o, s)]
    pr = iso(1.8, 2.9, 0.45, o, s)
    if kb > 0:
        for i in range(4): c.poly([pr, scr[i], scr[(i + 1) % 4]], WHITE, 0.35 * kb)
        c.poly(scr, WHITE, kb); c.line(scr + [scr[0]], INK, kb, 1.6)
        m = iso(1.8, 0, 1.45, o, s); c.poly([(m[0] - 12, m[1] - 20), (m[0] - 12, m[1] + 14), (m[0] + 16, m[1] - 1)], INK, kb)
    solid(c, o, s, 1.5, 2.7, 0.2, 0.6, 0.5, 0.3, top=WHITE, front=INK2, side=INK, lw=1.6)
    im.alpha_composite(c.done()); return im
def v_fach(t, t0):
    im = tile_base("Fachada"); lay = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    col, name = facade_at(t, 22.75); o = iso_origin(TILE / 2, 190, HOUSE[0], HOUSE[1], HOUSE[2] + LEG, 21); c = Canvas(TILE, TILE)
    house(c, o, 21, 1, 1, fill=1.0, glass=1.0, facade=col, hidden=False); lay.alpha_composite(c.done())
    for i, (cc, nm) in enumerate(FACADES):
        x = TILE / 2 + (i - 1) * 60; y = 345; c2 = Canvas(TILE, TILE)
        c2.ell([x - 17, y - 17, x + 17, y + 17], fill=cc, outline=INK if nm == name else BEIGE, w=3 if nm == name else 2); lay.alpha_composite(c2.done())
    im.alpha_composite(lay); return im
def sc_custom(t, f):                                     # «fachada, mobiliario, suelo radiante e incluso un proyector»: 2 × 2 tiles
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    items = [(v_fach, T_FAC), (v_sofa, T_MOB), (v_floor, T_SUE), (v_proj, T_PRO)]
    for i, (fn, ts) in enumerate(items):
        k = eo(prog(t, ts - 0.2, 0.45)) if i else eo(prog(t, 24.0, 0.45))
        if k <= 0: continue
        im = fn(t, k) if fn is v_sofa else fn(t, ts)
        sc = lerp(292 / TILE, 1.0, f); ts_ = int(TILE * sc); gap = lerp(16, 30, f)
        if sc < 0.999: im = im.resize((ts_, ts_), Image.LANCZOS)
        cx = W / 2 + (i % 2 - 0.5) * (ts_ + gap); cy = lerp(378, 590, f) + (i // 2) * (ts_ + gap)
        put(fr, im, cx - ts_ / 2, cy - ts_ / 2 + (1 - k) * 30, k)
    return fr

T_NEC, T_SEG, T_DUP = T("Necesitas"), T("segunda"), T("duplica")
F_NUM = MF(200, 140)
OFF2 = 5.0                                               # v11 (Polina): the 2nd floor sits like a «Г», shifted back along the house, on a V-strut
def terrace(c, o, s, z, k, front=False):                 # roof terrace on the free part of the 1st floor (right end)
    if k <= 0: return
    dx, dy = HOUSE[0], HOUSE[1]; P = lambda x, y, zz: iso(x, y, z + zz, o, s)
    x0, x1, y0, y1, rh = dx - OFF2 + 0.05, dx - 0.25, 0.25, dy - 0.25, 1.0
    def rail(a_, b_):
        c.poly([P(*a_, 0.03), P(*b_, 0.03), P(*b_, rh), P(*a_, rh)], (170, 200, 205), k * 0.3)
        c.line([P(*a_, rh), P(*b_, rh)], INK, k, 2.2); c.line([P(*b_, 0.03), P(*b_, rh)], INK, k * 0.8, 1.6)
    if front:
        rail((x0, y1), (x1, y1)); rail((x1, y0), (x1, y1)); return
    c.poly([P(x0, y0, 0.03), P(x1, y0, 0.03), P(x1, y1, 0.03), P(x0, y1, 0.03)], (214, 196, 172), k)
    for i in range(1, 9):                                # deck boards
        yy = lerp(y0, y1, i / 9); c.line([P(x0, yy, 0.03), P(x1, yy, 0.03)], (190, 170, 145), k * 0.8, 1.2)
    rail((x0, y0), (x1, y0))
    ux, uy = x1 - 1.3, y0 + 1.4                          # parasol
    c.line([P(ux, uy, 0.03), P(ux, uy, 2.2)], INK, k, 2.2)
    rim = [P(ux + 1.1 * math.cos(a_), uy + 1.1 * math.sin(a_), 1.85) for a_ in np.linspace(0, 2 * math.pi, 25)]
    top_ = P(ux, uy, 2.35); c.poly(rim, (236, 226, 210), k)
    for q in rim[::3]: c.line([top_, q], (200, 185, 165), k, 1.2)
    c.line(rim, INK, k, 1.8)
    for cx_ in (x0 + 0.8, x0 + 2.5):                     # two lounge chairs facing the view
        solid(c, o, s, cx_, y1 - 2.2, z + 0.03, 1.1, 1.3, 0.42, a=k, lw=1.4)
        solid(c, o, s, cx_, y1 - 2.2, z + 0.03, 1.1, 0.25, 0.9, a=k, lw=1.4)
def strut(c, o, s, k, zt):                               # white V-strut under the overhang
    if k <= 0: return
    x0, y0 = -OFF2 + 2.4, HOUSE[1] - 0.7; base = iso(x0, y0, 0, o, s)
    c.poly([iso(x0 - 0.5 + 0.5 * math.cos(a_) * 1.4, y0 + 0.5 * math.sin(a_) * 1.4, 0, o, s) for a_ in np.linspace(0, 2 * math.pi, 16)], (60, 50, 40), 0.12 * k)
    for tx in (x0 - 1.8, x0 + 1.8):
        tp = iso(tx, y0, zt, o, s); bt = (lerp(tp[0], base[0], k), lerp(tp[1], base[1], k))
        c.line([tp, bt], INK, 1, 13); c.line([tp, bt], WHITE, 1, 8)
def sc_floor2(t, f):                                     # «¿Necesitas más espacio? Añade una segunda planta y duplica su superficie»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); kin = eo(prog(t, 30.7, 0.4))
    k2 = eo(prog(t, T_SEG - 0.1, 0.9)); m = eio(prog(t, T_SEG - 0.3, 0.9))   # the frame widens as the 2nd floor comes in
    span = lerp(HOUSE[0], HOUSE[0] + OFF2, m)
    s = lerp(36, lerp(48, 36, m), f); cy = lerp(580, 860, f) + (1 - m) * lerp(60, 80, f) * f
    o = iso_origin(W / 2, cy, span, HOUSE[1], 2 * HOUSE[2] + LEG, s); sh = (span - HOUSE[0])
    o = (o[0] + sh * C30 * s, o[1] + sh * 0.5 * s)        # the box now starts at x = -OFF2
    zr = LEG + HOUSE[2]; c = Canvas()
    c.poly([iso(-0.3, -0.3, 0, o, s), iso(HOUSE[0] + 0.3, -0.3, 0, o, s), iso(HOUSE[0] + 0.3, HOUSE[1] + 0.3, 0, o, s), iso(-0.3, HOUSE[1] + 0.3, 0, o, s)], (60, 50, 40), 0.08 * kin)
    house(c, o, s, 1, kin, fill=1.0, glass=1.0, hidden=False)
    terrace(c, o, s, zr, eo(prog(t, T_SEG + 0.6, 0.6)))
    if k2 > 0:
        strut(c, o, s, eo(prog(t, T_SEG + 0.5, 0.5)), zr)
        house(c, o, s, 1, k2, fill=1.0, glass=1.0, z0=zr + (1 - k2) * 4.0, legs=False, hidden=False, xo=-OFF2)
    terrace(c, o, s, zr, eo(prog(t, T_SEG + 0.6, 0.6)), front=True)
    fr.alpha_composite(c.done())
    if k2 >= 1:
        dim(fr, iso(HOUSE[0], 0, LEG, o, s), iso(HOUSE[0], 0, zr, o, s), (C30 * 60, -35), "1ª planta", prog(t, T_SEG + 0.9, 0.6))
        dim(fr, iso(-OFF2, HOUSE[1], zr, o, s), iso(-OFF2, HOUSE[1], zr + HOUSE[2], o, s), (-C30 * 60, -35), "2ª planta", prog(t, T_SEG + 1.1, 0.6))
    kd = eo(prog(t, T_DUP - 0.1, 0.5))
    if kd > 0 and f > 0.5:
        u = eio(prog(t, T_DUP + 0.1, 0.9)); n = int(round(lerp(74, 148, u)))
        im = text(f"{n} m²", F_NUM, INK); put(fr, im, W / 2 - im.width / 2, 1300 + (1 - kd) * 20, kd)
        cap = text("74 m² + 74 m²", MF(500, 30), MUTE); put(fr, cap, W / 2 - cap.width / 2, 1470, kd)
    return fr

T_FAB, T_INS, T_TER, T_CUA = T("fabricamos"), T("instalamos"), T("terreno"), T("cuatro")
def sc_build(t, f):                                      # «La fabricamos e instalamos en tu terreno en solo cuatro meses»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s = 48
    o = iso_origin(W / 2, 760, HOUSE[0], HOUSE[1], HOUSE[2] + LEG, s)
    kp = eo(prog(t, T_INS - 0.2, 0.7)); c = Canvas()
    if kp > 0:                                           # the plot: a dashed 1 m grid under the house
        gx0, gy0, nx, ny = -2.5, -2.5, 17, 12
        for i in range(nx + 1): c.dash(iso(gx0 + i, gy0, 0, o, s), iso(gx0 + i, gy0 + ny * kp, 0, o, s), MUTE, 0.45, 1.3, 6)
        for j in range(ny + 1): c.dash(iso(gx0, gy0 + j, 0, o, s), iso(gx0 + nx * kp, gy0 + j, 0, o, s), MUTE, 0.45, 1.3, 6)
    kd = eio(prog(t, T_TER - 0.4, 1.0)); lift = (1 - kd) * 3.2
    if kd > 0.05:                                        # contact shadow grows as it lands
        sh = [iso(0, 0, 0, o, s), iso(HOUSE[0], 0, 0, o, s), iso(HOUSE[0], HOUSE[1], 0, o, s), iso(0, HOUSE[1], 0, o, s)]
        c.poly(sh, (60, 50, 40), 0.10 * kd)
    house(c, o, s, eo(prog(t, T_FAB - 0.2, 1.1)), 1, fill=prog(t, T_FAB + 0.7, 0.5), glass=prog(t, T_FAB + 0.8, 0.6), z0=lift, hidden=False)
    fr.alpha_composite(c.done())
    kt = eo(prog(t, T_TER, 0.4))                   # 4 months: four bars fill one after another
    if kt > 0:
        bw, gap, y = 205, 18, 1260; x0 = W / 2 - (4 * bw + 3 * gap) / 2; cc = Canvas()
        for i in range(4):
            x = x0 + i * (bw + gap); cc.rrect([x, y, x + bw, y + 16], 8, fill=BEIGE, a=kt)
            kf = eio(prog(t, T_CUA - 0.3 + i * 0.28, 0.3))
            if kf > 0: cc.rrect([x, y, x + bw * kf, y + 16], 8, fill=INK, a=kt)
        fr.alpha_composite(cc.done())
        for i in range(4):
            lb = text(f"MES {i + 1}", MF(600, 24), INK if prog(t, T_CUA - 0.3 + i * 0.28, 0.3) > 0.5 else MUTE, 2)
            put(fr, lb, x0 + i * (bw + gap) + bw / 2 - lb.width / 2, y + 36, kt)
        ke = eo(prog(t, T_CUA + 0.3, 0.4))
        if ke > 0: im = text("4 meses", MF(300, 84), INK); put(fr, im, W / 2 - im.width / 2, 1120 + (1 - ke) * 14, ke)
    return fr

T_PRE, T_FIR = T("precio"), T("firma")
SIG = [(0, 30), (12, 8), (22, 34), (30, 4), (40, 36), (52, 14), (60, 30), (74, 22), (90, 26), (104, 14), (112, 30), (130, 20), (150, 24)]
def sc_contract(t, f):                                   # «con un precio fijo desde la firma del contrato»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); kin = eo(prog(t, 39.5, 0.45))
    cy = cy_of(f); pw, ph = 400, 540; x0 = W / 2 - 250 - pw / 2 + 90; y0 = cy - ph / 2
    c = Canvas(); c.rrect([x0, y0, x0 + pw, y0 + ph], 18, fill=WHITE, outline=BEIGE, w=2, a=kin)
    hd = text("CONTRATO", MF(600, 26), INK, 3)
    for i in range(7):
        w_ = pw - 80 - (i % 3) * 50; c.rrect([x0 + 40, y0 + 120 + i * 38, x0 + 40 + w_, y0 + 132 + i * 38], 6, fill=BEIGE, a=kin)
    c.line([(x0 + 40, y0 + ph - 70), (x0 + pw - 40, y0 + ph - 70)], MUTE, kin, 1.4)
    ks = eio(prog(t, T_FIR - 0.15, 0.8))
    if ks > 0:
        pts = [(x0 + 60 + x * 1.6, y0 + ph - 118 + y * 1.3) for x, y in SIG]; c.line(partial(pts, ks), INK, 1, 3.0)
    fr.alpha_composite(c.done()); put(fr, hd, x0 + 40, y0 + 52, kin)
    kp = eo(prog(t, T_PRE - 0.1, 0.45))                  # «precio fijo»: a price tag with a lock, fixed
    if kp > 0:
        tx = x0 + pw + 60; ty = cy - 120; tw_, th_ = 330, 230; cc = Canvas()
        cc.rrect([tx, ty, tx + tw_, ty + th_], 24, fill=INK, a=kp); fr.alpha_composite(cc.done())
        fr.alpha_composite(alpha(icon("lock", 70, BG), kp), (int(tx + 30), int(ty + 30)))
        l1 = text("Precio", MF(300, 44), BG); l2 = text("fijo", MF(600, 44), BG)
        put(fr, l1, tx + 30, ty + 118, kp); put(fr, l2, tx + 30 + l1.width + 12, ty + 118, kp)
        l3 = text("desde la firma", MF(500, 24), DBEIGE); put(fr, l3, tx + 30, ty + 180, kp)
    return fr

RECAP = ["74 m² de superficie", "2 dormitorios", "Cocina y baño completo", "Climatización y domótica", "Lista en 4 meses", "Precio fijo"]
def sc_recap(t, f):                                      # «con un precio fijo desde la firma del contrato»: all the advantages at a glance
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = text("CASA 74", MF(300, 84), INK, 4); put(fr, hd, W / 2 - hd.width / 2, 330, eo(prog(t, 40.45, 0.35)))
    rw, rh, gap = 860, 92, 14; x0 = (W - rw) / 2; y0 = 500
    for i, lab in enumerate(RECAP):
        last = i == len(RECAP) - 1; k = eo(prog(t, 40.55 + i * 0.13 if not last else T_PRE - 0.05, 0.35))
        if k <= 0: continue
        y = y0 + i * (rh + gap) + (1 - k) * 18; c = Canvas()
        c.rrect([x0, y, x0 + rw, y + rh], rh / 2, fill=INK if last else WHITE, outline=None if last else BEIGE, w=2, a=k)
        if not last:
            c.ell([x0 + 22, y + 22, x0 + 70, y + 70], fill=INK, a=k)
            c.line([(x0 + 35, y + 47), (x0 + 43, y + 55), (x0 + 58, y + 38)], BG, k, 3.2)
        fr.alpha_composite(c.done())
        if last: fr.alpha_composite(alpha(icon("lock", 52, BG), k), (int(x0 + 20), int(y + 20)))
        tl = text(lab, MF(600 if last else 500, 36), BG if last else INK); put(fr, tl, x0 + 96, y + (rh - tl.height) / 2, k)
    return fr

T_ESC = T("Escribe")
def sc_cta(t, f):                                        # «Escribe CASA en comentarios»: a comment being typed
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); k = eo(prog(t, 42.45, 0.4))
    bw, bh = 880, 190; x0 = (W - bw) / 2; y0 = 760 - bh / 2 + (1 - k) * 30; c = Canvas()
    c.rrect([x0, y0, x0 + bw, y0 + bh], bh / 2, fill=WHITE, outline=BEIGE, w=2, a=k)
    c.ell([x0 + 40, y0 + 45, x0 + 140, y0 + 145], fill=INK, a=k)
    ax, ay = x0 + bw - 110, y0 + bh / 2; c.ell([ax - 45, ay - 45, ax + 45, ay + 45], fill=INK, a=k * eo(prog(t, T_ESC + 0.9, 0.3)))
    c.poly([(ax - 16, ay - 22), (ax + 24, ay), (ax - 16, ay + 22), (ax - 8, ay)], BG, k * eo(prog(t, T_ESC + 0.9, 0.3)))
    fr.alpha_composite(c.done())
    lg = ZNAK.resize((round(60 * ZNAK.width / ZNAK.height), 60), Image.LANCZOS)          # brandbook sign in the avatar
    put(fr, lg, x0 + 90 - lg.width / 2, y0 + bh / 2 - lg.height / 2, k)
    n = int(clamp((t - T_ESC - 0.15) / 0.2, 0, 4)); s_ = "CASA"[:n]
    caret = (int(t * 2.4) % 2 == 0) or 0 < n < 4
    tt = text(s_ if s_ else " ", MF(700, 70), INK, 4); put(fr, tt, x0 + 175, y0 + bh / 2 - tt.height / 2, k if s_ else 0)
    if caret and k > 0.5:
        cx = x0 + 175 + (tt.width + 8 if s_ else 0); cc = Canvas(); cc.line([(cx, y0 + 58), (cx, y0 + bh - 58)], INK, 1, 3); fr.alpha_composite(cc.done())
    hint = text("Escribe en comentarios", MF(500, 30), MUTE); put(fr, hint, W / 2 - hint.width / 2, y0 - 70, k)
    return fr

# (t0, t1, scene, fade_in, fade_out): fades dip through the ground
SCENES = [(0.0, 5.45, sc_intro, False, True), (5.45, 12.05, sc_size, True, True), (12.05, 16.5, sc_interior, True, True),
          (16.5, 22.9, sc_plan, True, False), (23.9, 30.7, sc_custom, False, True),
          (30.7, 35.4, sc_floor2, True, True), (35.4, 40.45, sc_build, True, True), (40.45, 42.4, sc_recap, True, True),
          (42.4, 45.2, sc_cta, True, False)]
def panel(t):
    fr = Image.new("RGBA", (W, H), BG + (255,)); f = fullness(t)
    for t0, t1, fn, fi, fo in SCENES:
        if t0 <= t < t1:
            a = (eio(prog(t, t0, 0.28)) if fi else 1) * ((1 - eio(prog(t, t1 - 0.22, 0.22))) if fo else 1)
            lay = fn(t, f); fr.alpha_composite(alpha(lay, a))
    return fr

# ---------------------------------------------------------------- logo, ending
# official logo from the brandbook (Figma 1153:3, exported 13.12 to /mnt/project-files/brand/logo/)
LOGO = Image.open(HERE + "/refs/wr_logo_brandbook_white.png").convert("RGBA"); LOGO = LOGO.crop(LOGO.getbbox())
ZNAK = Image.open(HERE + "/refs/wr_znak_brandbook_white.png").convert("RGBA"); ZNAK = ZNAK.crop(ZNAK.getbbox())
def logo_w(w, col=None):
    im = LOGO.resize((w, round(LOGO.height * w / LOGO.width)), Image.LANCZOS)
    if col: c = Image.new("RGBA", im.size, col + (255,)); c.putalpha(im.getchannel("A")); im = c
    return im
WM = alpha(logo_w(300, INK), 0.92); WM_POS = ((W - WM.width) // 2, 150)
END_LOGO = logo_w(760)
VID_END = 46.95; LOGO_T = VID_END + 0.3; TOTAL = round(LOGO_T + 2.7, 2)
_e = INT.resize((H, H), Image.LANCZOS); END_IM = _e.crop(((H - W) // 2 + 120, 0, (H - W) // 2 + 120 + W, H))
def end_frame(t):
    z = 1.0 + 0.05 * eio(prog(t, VID_END, 3.5)); cw, ch = W / z, H / z
    im = END_IM.resize((W, H), Image.LANCZOS, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
    im = ImageEnhance.Brightness(im).enhance(0.5).convert("RGBA")
    lk = eo(prog(t, LOGO_T, 1.0))
    if lk > 0:
        sc = 0.97 + 0.03 * eo(prog(t, LOGO_T, 1.4)); lg = END_LOGO.resize((round(END_LOGO.width * sc), round(END_LOGO.height * sc)), Image.LANCZOS)
        put(im, lg, (W - lg.width) / 2, (H - lg.height) / 2, lk)
    return im.convert("RGB")

# v5 (Polina): on full-screen visuals the subtitles sit right under the picture, not at the bottom; they glide between places
SUB_Y = [(0, 1550), (T_ELE + 0.2, 1550), (T_ELE + 0.6, 1230), (12.0, 1230), (12.3, 1310), (16.4, 1310), (16.7, 1630),
         (T_CLI - 0.1, 1630), (T_CLI + 0.3, 1370), (22.9, 1370), (24.0, 1410), (30.6, 1410), (30.9, 1650), (35.3, 1650),
         (35.6, 1420), (40.4, 1420), (40.7, 1230), (42.35, 1230), (42.65, 960), (99, 960)]
def sub_y(t):
    for (a0, v0), (a1, v1) in zip(SUB_Y, SUB_Y[1:]):
        if a0 <= t <= a1: return lerp(v0, v1, eio((t - a0) / (a1 - a0)))
    return 960
def compose(t):
    if t >= VID_END + 0.6: return end_frame(t)
    tv = min(t, VID_END); sm = seam(tv)
    pa = panel_alpha(tv); s = clamp(sm / P) if pa >= 0.999 else 0.0; fr = girl(tv, s).convert("RGBA")
    if sm > 0.5 and pa > 0.001:
        pn = panel(tv); ca = _kf(CA, tv)
        if ca < 0.999: pn = Image.blend(Image.new("RGBA", (W, H), BG + (255,)), pn, ca)
        fr.alpha_composite(alpha(pn.crop((0, 0, W, int(round(sm)))), pa), (0, 0))
    intro_overlay(fr, tv)
    fr.alpha_composite(WM, WM_POS)
    if sm <= P: cy = lerp(1450, P - 82, s)
    else: cy = lerp(1450, lerp(P - 95, sub_y(tv), fullness(tv)), pa)
    dark = clamp((sm - 0.35 * P) / (0.4 * P)) * clamp((pa - 0.3) / 0.4); subs(fr, tv, cy, dark)
    fr = fr.convert("RGB")
    if t > VID_END: fr = Image.blend(fr, end_frame(t), eio(prog(t, VID_END, 0.6)))
    return fr

# ---------------------------------------------------------------- sound: no music; a soft tick on the comment, the logo sound at the end
def make_sfx(path):
    import wr15_luban as L
    SR = L.SR; total = np.zeros((int(TOTAL * SR) + SR * 2, 2))
    def add(t, snd, g):
        i = max(0, int(t * SR)); seg = snd * L.db(g); total[i:i + len(seg)] += seg[:len(total) - i]
    add(T_ESC + 0.9, L.sfx_tick(), -14)
    add(LOGO_T, L.sfx_boom(), -12); add(LOGO_T + 0.05, L.sfx_shimmer(), -24)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(total, -1, 1) * 32767).astype("<i2").tobytes())
MUSIC = None                                             # v8: music off (Polina 09.12); jazz kept in refs/c74/music_jazz.mp3
_MUSIC_JAZZ = RC + "music_jazz.mp3"                            # v6 (Polina): quiet jazz «Smoothest Blue – Beck and Call»; ~24 dB under the voice
def make_music(path):
    if not MUSIC:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", str(TOTAL), path], check=True); return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", MUSIC, "-t", str(TOTAL), "-af",
                    f"aresample=44100,aformat=channel_layouts=stereo,volume=-20dB,afade=t=in:d=0.8,afade=t=out:st={TOTAL - 2.2:.2f}:d=2.2", path], check=True)
def remux(video, out):                                   # new sound on an already rendered picture
    sfx = TMP + "/sfx.wav"; make_sfx(sfx); mus = TMP + "/music.wav"; make_music(mus)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", SRC, "-i", sfx, "-i", mus, "-filter_complex",
        "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad[v];[2:a]aresample=44100[s];[3:a]aresample=44100[m];"
        "[v][s][m]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)
def _frame(i):
    if not GIRL: extract()
    p = f"{TMP}/out/{i:04d}.jpg"; compose(i / FPS).save(p, quality=94, subsampling=0); return p
def run(out):
    import shutil; shutil.rmtree(TMP + "/out", ignore_errors=True); os.makedirs(TMP + "/out", exist_ok=True)
    extract(); sfx = TMP + "/sfx.wav"; make_sfx(sfx)
    mus = TMP + "/music.wav"; make_music(mus)
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(int(round(TOTAL * FPS))), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/out/%04d.jpg", "-i", SRC, "-i", sfx, "-i", mus,
        "-filter_complex", "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad[v];[2:a]aresample=44100[s];"
        "[3:a]aresample=44100[m];"
        "[v][s][m]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    elif sys.argv[1] == "remux": remux(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "words": print("\n".join(f"{a:6.2f} {w}" for w, a, b in WORDS))
    else:
        extract()
        for tt in sys.argv[3].split(","): compose(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
