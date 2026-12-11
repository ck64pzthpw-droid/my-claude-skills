#!/usr/bin/env python3
# Reel «Cocinas exteriores» (Polina 2026-12-11). Source: Alena lipsync ElevenLabs_video_veed-lipsync-2-0_2026-12-11T15_41_06.mp4
# (25 fps, 38.2 s). Jump cuts in the source: 3.96 14.16 19.56 25.24 27.2 s.
# Polina's picks: Alena is good on «El lujo no siempre está dentro de casa» (0–2.5 s), on «Todo lo que tienes… al aire libre»
# (20.6–24.5 s) and from «Cinco modelos…» to the end (29.1–38.2 s); everything else is covered by visuals.
# Same rules as wr_casa74.py: light «Лён» ground, black watermark at y 150, no music, dark subtitles on the ground /
# white with a letter shadow over Alena, Alena at the bottom in the split, dips through the ground (no double exposure),
# ending = darkened photo + white logo + logo sound.
# Usage: wr_cocinas.py preview OUT_PREFIX t1,t2,... | wr_cocinas.py full OUT.mp4 | wr_cocinas.py words
import os, sys, re, glob, math, wave, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from wr_casa74 import (clamp, prog, eo, eio, lerp, MF, alpha, text, put, Canvas, partial, dim, BG, WHITE, BEIGE, DBEIGE,
                       INK, INK2, MUTE, logo_w)

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 25
TMP = os.environ.get("TMPCOC", "/tmp/coc/render")
SRC = os.environ.get("SRCCOC", "/mnt/user-data/uploads/3c4dd830-ElevenLabs_video_veed-lipsync-2-0_2026-12-11T15_41_06.mp4")
RC = HERE + "/refs/cocinas/"
BRONZE = (160, 106, 63); LIGHT = (243, 238, 230)

# ---------------------------------------------------------------- words (no ASR: syllables inside the pauses, silencedetect −32 dB)
SEGS = [(0.10, 2.54, "El lujo no siempre está dentro de casa."),
        (2.87, 4.59, "Soy Alena, de WHITEROOM Group,"),
        (4.73, 9.73, "y nuestras cocinas exteriores están diseñadas para quienes disfrutan tanto de cocinar"),
        (9.88, 11.29, "como de recibir invitados."),
        (11.64, 14.53, "¿Por qué pasar la mitad de la velada en la cocina"),
        (14.64, 16.00, "mientras todos disfrutan del jardín?"),
        (16.44, 18.02, "Parrilla, inducción, nevera,"),
        (18.13, 20.29, "fregadero y campana."),
        (20.59, 22.62, "Todo lo que tienes en tu cocina de casa,"),
        (22.79, 24.48, "ahora también al aire libre."),
        (24.77, 28.80, "Y cuando no la utilizas, se convierte en una elegante pieza de diseño."),
        (29.11, 32.14, "Cinco modelos para disfrutar de tu jardín"),
        (32.25, 33.78, "de una forma completamente diferente."),
        (34.07, 34.55, "Escribe"),
        (34.69, 38.02, "«COCINA» en los comentarios y te ayudamos a elegir la tuya.")]
SPOKEN = {"WHITEROOM": "uaitrum", "Group": "grup"}
def norm(w): return re.sub(r"[^\wáéíóúñ]", "", w)
def syl(w):
    w = SPOKEN.get(norm(w), w).lower()
    return max(1, len(re.findall(r"[aeiouáéíóúü]+", w)))
WORDS = []
for t0, t1, s in SEGS:
    ws = s.split(); n = [syl(w) + (0.6 if w[-1] in ",:" else 0) for w in ws]; tot = sum(n); t = t0
    for w, k in zip(ws, n):
        d = (t1 - t0) * k / tot; WORDS.append((w, t, t + d)); t += d
def T(word, after=0.0):
    for w, a, b in WORDS:
        if a >= after - 0.01 and norm(w).lower() == word.lower(): return a
    raise KeyError(word)

CHUNKS_TXT = ["El lujo no siempre / =está dentro de casa.", "Soy Alena, / =de WHITEROOM Group,", "y nuestras / =cocinas exteriores",
              "están diseñadas para quienes / =disfrutan tanto de cocinar", "como de / =recibir invitados.",
              "¿Por qué pasar la mitad / =de la velada en la cocina", "mientras todos / =disfrutan del jardín?",
              "=Parrilla, inducción, nevera,", "=fregadero y campana.", "Todo lo que tienes / =en tu cocina de casa,",
              "ahora también / =al aire libre.", "Y cuando / =no la utilizas,", "se convierte en una / =elegante pieza de diseño.",
              "=Cinco modelos", "para disfrutar / =de tu jardín", "de una forma / =completamente diferente.", "Escribe / =«COCINA»",
              "en los comentarios", "y te ayudamos / =a elegir la tuya."]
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
    for big, row, f, tr, lh in rows:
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
        H2 = 420; txt = Image.new("RGBA", (W, H2), (0, 0, 0, 0))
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
            if not mode:
                sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6)))
                txt.alpha_composite(sh, (0, 4))
            txt.alpha_composite(lay)
        fr.alpha_composite(txt, (0, int(cy - H2 / 2)))

# ---------------------------------------------------------------- layout
P = 1000                                                 # split: visual panel 0..P, Alena below
JUMPS = [3.96, 14.16, 19.56, 25.24, 27.2]
SEAM = [(0, H), (28.95, H), (29.5, P), (35.95, P), (36.5, 0), (99, 0)]
PA = [(0, 0), (2.42, 0), (2.85, 1), (20.3, 1), (20.62, 0), (24.4, 0), (24.78, 1), (99, 1)]   # the ground over Alena
def _kf(K, t, dflt=1):
    for (a0, v0), (a1, v1) in zip(K, K[1:]):
        if a0 <= t <= a1: return lerp(v0, v1, eio((t - a0) / (a1 - a0)) if a1 > a0 else 1)
    return dflt
def seam(t): return _kf(SEAM, t, 0)
def panel_alpha(t): return _kf(PA, t, 1)
for j in JUMPS: assert all(panel_alpha(j + d) >= 0.999 and seam(j + d) >= H - 1 for d in (-0.08, 0, 0.08)), j

# ---------------------------------------------------------------- Alena
GIRL = []
def extract():
    d = TMP + "/girl"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
def girl(t, s):
    g = Image.open(GIRL[min(int(round(t * FPS)), len(GIRL) - 1)]).convert("RGB")
    head = 430                                            # top of her head at the cruise-ship location (27.2 s →)
    z = lerp(1.0, 1.12, s); y0 = lerp(0, P + 40 - head * z, s)
    if t >= 36.5:                                         # full screen at the end: a slow push
        z = 1.0 + 0.04 * prog(t, 36.5, 2.5); y0 = -(z - 1) * 600
    if z == 1 and y0 == 0: return g
    gw, gh = int(W * z), int(H * z); gg = g.resize((gw, gh), Image.LANCZOS)
    out = Image.new("RGB", (W, H), BG); out.paste(gg, (int((W - gw) / 2), int(y0))); return out

# ---------------------------------------------------------------- photos
def load(p): return Image.open(p).convert("RGB")
A_EXT, B_EXT, C_EXT, D_EXT, E_EXT = (load(RC + n + "_ext.jpg") for n in "ABCDE")
D_OPEN = Image.open(RC + "D_open.png").convert("RGBA"); D_CLOSED = Image.open(RC + "D_closed.png").convert("RGBA")
D_CLOSED = D_CLOSED.crop(D_CLOSED.getchannel("A").getbbox())
def card(fr, img, cx, cy, w, h, a=1.0, z=1.0, c=(0.5, 0.5), r=26):
    """photo in a rounded card; z zooms in, c = point of the photo (fractions) to keep in the middle"""
    if a <= 0: return
    iw, ih = img.size; th = ih / z; tw_ = th * w / h
    if tw_ > iw / z: tw_ = iw / z; th = tw_ * h / w
    x0 = clamp(c[0] * iw - tw_ / 2, 0, iw - tw_); y0 = clamp(c[1] * ih - th / 2, 0, ih - th)
    im = img.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + tw_, y0 + th)).convert("RGBA")
    m = Canvas(w, h); m.rrect([0, 0, w - 1, h - 1], r, fill=(255, 255, 255)); im.putalpha(m.done().getchannel("A"))
    put(fr, im, cx - w / 2, cy - h / 2, a)
    return (x0, y0, tw_, th)

# ---------------------------------------------------------------- model D (open) in 3D, traced from the factory render
# metres: x along the front (0..2,80), y depth (0 front .. 0,96 back), z up (0..2,11)
def PX(px): return (px - 122) / 338.6                    # D_open at 1191 px wide: 122..1070 px = 2,80 m
def PZ(py): return (738 - py) / 337.4                    # 738..26 px = 0..2,11 m
def box(x0, x1, y0, y1, z0, z1):
    v = lambda x, y, z: (x, y, z)
    return [[v(x0, y0, z0), v(x1, y0, z0), v(x1, y0, z1), v(x0, y0, z1)],   # front (y0)
            [v(x1, y1, z0), v(x0, y1, z0), v(x0, y1, z1), v(x1, y1, z1)],   # back
            [v(x0, y1, z0), v(x0, y0, z0), v(x0, y0, z1), v(x0, y1, z1)],   # left
            [v(x1, y0, z0), v(x1, y1, z0), v(x1, y1, z1), v(x1, y0, z1)],   # right
            [v(x0, y0, z1), v(x1, y0, z1), v(x1, y1, z1), v(x0, y1, z1)],   # top
            [v(x0, y1, z0), v(x1, y1, z0), v(x1, y0, z0), v(x0, y0, z0)]]   # bottom
def front_rect(x0, x1, z0, z1, y): return [[(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]]
def top_rect(x0, x1, y0, y1, z): return [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]
def circle(cx, cz, r, y, n=24): return [[(cx + r * math.cos(2 * math.pi * i / n), y, cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]]
ZC = PZ(468)                                             # counter top
DARKF = (58, 58, 60)
SOLIDS = [  # (faces, fill, is_detail)
    (box(0, PX(168), 0, 0.96, 0.0, PZ(380)), None, False),             # left end panel
    (box(PX(1040), 2.80, 0, 0.96, 0.0, PZ(375)), None, False),         # right end panel
    (box(PX(168), PX(1040), 0.02, 0.90, 0.0, ZC), None, False),         # cabinet body
    (box(PX(168), PX(1040), 0.0, 0.90, ZC, PZ(445)), None, False),      # counter top
    (box(PX(175), PX(1018), 0.90, 0.96, PZ(445), PZ(120)), None, False),  # back panel
    (box(PX(245), PX(395), 0.55, 0.90, PZ(445), PZ(265)), None, False),  # bar shelf
    (box(PX(437), PX(660), 0.15, 0.75, PZ(445), PZ(362)), None, False),  # grill hood
    (box(PX(430), PX(668), -0.03, 0.02, PZ(538), ZC), None, False),     # grill control panel
]
# canopy: a slab tilted up towards the front
_c0, _c1 = PX(117), PX(1077)
_cb, _cf = (0.96, PZ(120)), (0.30, PZ(52))
_t = 0.07
CANOPY = [[(_c0, _cf[0], _cf[1] - _t), (_c1, _cf[0], _cf[1] - _t), (_c1, _cf[0], _cf[1] + 0.03), (_c0, _cf[0], _cf[1] + 0.03)],
          [(_c0, _cf[0], _cf[1] + 0.03), (_c1, _cf[0], _cf[1] + 0.03), (_c1, _cb[0], _cb[1] + _t), (_c0, _cb[0], _cb[1] + _t)],
          [(_c1, _cb[0], _cb[1]), (_c0, _cb[0], _cb[1]), (_c0, _cf[0], _cf[1] - _t), (_c1, _cf[0], _cf[1] - _t)],
          [(_c0, _cb[0], _cb[1]), (_c0, _cf[0], _cf[1] - _t), (_c0, _cf[0], _cf[1] + 0.03), (_c0, _cb[0], _cb[1] + _t)],
          [(_c1, _cf[0], _cf[1] - _t), (_c1, _cb[0], _cb[1]), (_c1, _cb[0], _cb[1] + _t), (_c1, _cf[0], _cf[1] + 0.03)]]
SOLIDS.append((CANOPY, None, False))
DET = []  # flat details: (polygon, fill)
for a_, b_ in ((170, 294), (296, 420), (676, 780), (783, 888)): DET.append((front_rect(PX(a_), PX(b_), PZ(706), PZ(475), 0.019)[0], None))
DET.append((front_rect(PX(425), PX(673), PZ(618), PZ(540), 0.019)[0], None))
DET.append((front_rect(PX(425), PX(673), PZ(706), PZ(622), 0.019)[0], None))
DET.append((front_rect(PX(893), PX(1036), PZ(706), PZ(495), 0.019)[0], DARKF))     # fridge glass
DET.append((front_rect(PX(683), PX(952), PZ(320), PZ(172), 0.899)[0], DARKF))      # TV
DET.append((top_rect(PX(215), PX(385), 0.12, 0.50, PZ(445) + 0.002)[0], DARKF))  # sink
DET.append((top_rect(PX(703), PX(805), 0.20, 0.60, PZ(445) + 0.002)[0], DARKF))  # induction
for cx_ in (860, 930): DET.append((circle(PX(cx_), PZ(402), 0.075, 0.899)[0], DARKF))  # speakers
DET.append((front_rect(PX(437), PX(660), PZ(530), PZ(470), -0.031)[0], None))      # knob strip
LINES = [[(PX(285), 0.70, PZ(445)), (PX(285), 0.70, PZ(370)), (PX(300), 0.55, PZ(370))],          # tap
         [(PX(186), 0.93, PZ(375)), (PX(186), 0.93, PZ(170))], [(PX(1005), 0.93, PZ(375)), (PX(1005), 0.93, PZ(170))]]  # gas struts
MC = (1.40, 0.48, 1.05)                                  # model point kept at the screen centre
S_FRONT = 311.0                                          # px per metre in the front view (= photo scale)
def view(th, ph, s, cx, cy):
    ct, st_, cp, sp = math.cos(th), math.sin(th), math.cos(ph), math.sin(ph)
    def pr(p):
        x, y, z = p[0] - MC[0], p[1] - MC[1], p[2] - MC[2]
        x1 = x * ct + y * st_; y1 = -x * st_ + y * ct
        return (cx + x1 * s, cy - (z * cp + y1 * sp) * s)
    def depth(p):
        x, y, z = p[0] - MC[0], p[1] - MC[1], p[2] - MC[2]
        return (-x * st_ + y * ct) * cp - z * sp
    return pr, depth
def normal(f):
    a, b, c = (np.array(v, dtype=float) for v in f[:3]); n = np.cross(b - a, c - a); return n / (np.linalg.norm(n) + 1e-9)
def facing(f, th, ph):                                   # outward normal towards the camera?
    n = normal(f); ct, st_, cp, sp = math.cos(th), math.sin(th), math.cos(ph), math.sin(ph)
    return ((-n[0] * st_ + n[1] * ct) * cp - n[2] * sp) < -1e-4
def draw_model(fr, th, ph, s, cx, cy, k=1.0, fill=0.0, a=1.0):
    pr, depth = view(th, ph, s, cx, cy); c = Canvas()
    faces = []
    for fs, col, _ in SOLIDS:
        for f in fs:
            if not facing(f, th, ph): continue
            n = normal(f); shade = WHITE if n[2] > 0.5 else (BEIGE if abs(n[1]) > 0.5 else DBEIGE)
            faces.append((np.mean([depth(p) for p in f]), f, shade, 2.2))
    for f, col in DET:
        n = normal(f)
        if abs(n[1]) > 0.5 and math.cos(th) < 0.2: continue
        faces.append((np.mean([depth(p) for p in f]) - 0.05, f, col, 1.5))
    faces.sort(key=lambda q: -q[0])
    N = len(faces)
    for i, (dp, f, col, lw) in enumerate(faces):
        pts = [pr(p) for p in f]
        if fill > 0: c.poly(pts, col if col else WHITE, a * fill * (0.9 if col == DARKF else 1))
        ki = clamp((k - 0.55 * i / N) / 0.45)
        if ki > 0: c.line(partial(pts + [pts[0]], ki), INK, a * (0.9 if lw < 2 else 1), lw)
    if k > 0.6:
        for ln in LINES: c.line([pr(p) for p in ln], INK, a * clamp((k - 0.6) / 0.4), 1.6)
    fr.alpha_composite(c.done())
    return pr

# ---------------------------------------------------------------- scenes
CX, CY = W / 2, 800
T_SOY = T("Soy"); T_COC = T("cocinas"); T_DIS = T("diseñadas")
ROT0, ROT1 = T("exteriores") + 0.25, T("exteriores") + 1.35                   # the drawing turns to the front view …
PH0, PH1 = ROT1 + 0.05, ROT1 + 0.55                       # … and becomes the real kitchen
def d_open_layer(fr, a=1.0, z=1.0):
    k = S_FRONT / 338.6 * z; im = D_OPEN.resize((round(D_OPEN.width / 2 * k), round(D_OPEN.height / 2 * k)), Image.LANCZOS)
    put(fr, im, CX + (0 - (596.04 + 0)) * k + 0, CY - (738 - MC[2] * 337.4) * k, a)
def sc_draw(t, f):                                       # «Soy Alena… nuestras cocinas exteriores»: drawing → real kitchen D
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = eio(prog(t, ROT0, ROT1 - ROT0)); th = lerp(math.radians(34), 0, r); ph = lerp(math.radians(26), 0, r)
    s = lerp(232, S_FRONT, r); cy = lerp(CY + 40, CY, r)
    kp = eio(prog(t, PH0, PH1 - PH0))
    if kp < 1:
        pr = draw_model(fr, th, ph, s, CX, cy, k=eo(prog(t, 2.9, 1.5)), fill=0.95 * eio(prog(t, 3.9, 0.7)), a=1.0)
        da = 1 - eio(prog(t, ROT0 - 0.1, 0.3))
        if da > 0:
            P0 = lambda x, y, z: pr((x, y, z))
            dim(fr, P0(0, 0, 0), P0(2.8, 0, 0), (-30, 60), "2,80 m", prog(t, 4.0, 0.8), a=da)
            dim(fr, P0(2.8, 0, 0), P0(2.8, 0.96, 0), (60, 30), "0,96 m", prog(t, 4.35, 0.8), a=da)
            dim(fr, P0(2.8, 0.96, 0), P0(2.8, 0.96, 2.11), (80, -10), "2,11 m", prog(t, 4.7, 0.8), a=da)
    if kp > 0:
        z = 1.0 + 0.025 * prog(t, PH0, 3.0)
        d_open_layer(fr, kp, z)
    return fr

T_INV = T("invitados")
def sc_dext(t, f):                                       # «…diseñadas para quienes disfrutan… recibir invitados»: kitchen D in the garden
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); u = prog(t, 8.3, 3.3)
    card(fr, D_EXT, CX, CY, 1000, 820, 1, 1.0 + 0.04 * u, (0.48, 0.55)); return fr
def sc_aext(t, f):                                       # «¿Por qué pasar la mitad de la velada en la cocina mientras todos disfrutan del jardín?»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); u = eio(prog(t, 11.5, 4.8))
    card(fr, A_EXT, CX, CY, 1000, 820, 1, 1.04, (lerp(0.56, 0.30, u), 0.6)); return fr

# callouts on kitchen C (front view): target point in the photo (2400×1340) and the chip offset
CALL = [("Parrilla", (1205, 820), (-190, 210)), ("Inducción", (1400, 836), (80, -160)), ("Nevera", (1642, 990), (-210, 60)),
        ("Fregadero", (850, 832), (30, -170)), ("Campana", (1205, 600), (-190, -150))]
C_BOX = (0.52, 0.58)
F_CHIP = MF(600, 32)
def chip(s):
    t_ = text(s, F_CHIP, LIGHT); pw, ph = t_.width + 48, t_.height + 26
    c = Canvas(pw, ph); c.rrect([0, 0, pw - 1, ph - 1], ph / 2, fill=BRONZE); im = c.done(); im.alpha_composite(t_, (24, 13)); return im
CHIPS = {n: chip(n) for n, _, _ in CALL}
def sc_call(t, f):                                       # «Parrilla, inducción, nevera, fregadero y campana»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cw, ch = 1000, 860
    x0, y0, tw_, th = card(fr, C_EXT, CX, CY, cw, ch, 1, 1.32 + 0.05 * prog(t, 16.3, 4.4), C_BOX)
    sc = cw / tw_
    for name, (px, py), (ox, oy) in CALL:
        tw0 = T(name)
        k = eo(prog(t, tw0 - 0.25, 0.35))
        if k <= 0: continue
        X = CX - cw / 2 + (px - x0) * sc; Y = CY - ch / 2 + (py - y0) * sc
        c = Canvas(); qx, qy = X + ox * k, Y + oy * k
        c.line([(X, Y), (qx, qy)], WHITE, 0.95 * k, 2.4)
        c.ell([X - 13, Y - 13, X + 13, Y + 13], fill=WHITE, a=0.95 * k); c.ell([X - 7, Y - 7, X + 7, Y + 7], fill=BRONZE, a=k)
        fr.alpha_composite(c.done()); im = CHIPS[name]; put(fr, im, qx - im.width / 2, qy - im.height / 2, k)
    return fr

T_CONV = T("convierte")
def sc_close(t, f):                                      # «Y cuando no la utilizas, se convierte en una elegante pieza de diseño»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ko = 1 - eio(prog(t, T_CONV - 0.35, 0.25)); kc = eio(prog(t, T_CONV - 0.05, 0.35))
    if ko > 0: d_open_layer(fr, ko, 1.0 + 0.02 * prog(t, 24.8, 1.6))
    if kc > 0:
        z = 1.0 + 0.04 * prog(t, T_CONV, 3.0); w = int(940 * z); im = D_CLOSED.resize((w, round(D_CLOSED.height * w / D_CLOSED.width)), Image.LANCZOS)
        sh = Image.new("RGBA", (w, 60), (0, 0, 0, 0)); c = Canvas(w, 60); c.ell([w * 0.06, 14, w * 0.94, 50], fill=(60, 50, 40), a=0.16)
        shi = c.done().filter(ImageFilter.GaussianBlur(9))
        put(fr, shi, CX - w / 2, CY + im.height / 2 - 34, kc); put(fr, im, CX - w / 2, CY - im.height / 2, kc)
    return fr

GRID = [(A_EXT, (0.52, 0.55)), (B_EXT, (0.50, 0.55)), (C_EXT, (0.50, 0.57)), (D_EXT, (0.50, 0.57)), (E_EXT, (0.50, 0.55))]
T_CINCO = T("Cinco")
def sc_grid(t, f):                                       # «Cinco modelos para disfrutar de tu jardín de una forma completamente diferente»
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = 18; rh = 272; y1 = 252 + rh / 2; y2 = y1 + rh + g
    w2 = (960 - g) / 2; w3 = (960 - 2 * g) / 3
    pos = [(60 + w2 / 2, y1, w2), (60 + w2 + g + w2 / 2, y1, w2)] + [(60 + w3 / 2 + i * (w3 + g), y2, w3) for i in range(3)]
    for i, ((img, c), (x, y, w)) in enumerate(zip(GRID, pos)):
        k = eo(prog(t, T_CINCO - 0.2 + i * 0.22, 0.45))
        if k <= 0: continue
        card(fr, img, x, y + (1 - k) * 30, int(w), rh, k, 1.0 + 0.04 * prog(t, 29, 5), c, r=20)
    return fr

T_ESC, T_COCINA = T("Escribe"), T("COCINA")
LG_SMALL = logo_w(76)
def sc_cta(t, f):                                        # «Escribe COCINA en los comentarios»: a comment being typed
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); k = eo(prog(t, 33.95, 0.4))
    bw, bh = 900, 190; x0 = (W - bw) / 2; y0 = 560 - bh / 2 + (1 - k) * 30; c = Canvas()
    c.rrect([x0, y0, x0 + bw, y0 + bh], bh / 2, fill=WHITE, outline=BEIGE, w=2, a=k)
    c.ell([x0 + 40, y0 + 45, x0 + 140, y0 + 145], fill=INK, a=k)
    ka = eo(prog(t, T_COCINA + 0.75, 0.3)); ax, ay = x0 + bw - 110, y0 + bh / 2
    c.ell([ax - 45, ay - 45, ax + 45, ay + 45], fill=INK, a=k * ka)
    c.poly([(ax - 16, ay - 22), (ax + 24, ay), (ax - 16, ay + 22), (ax - 8, ay)], BG, k * ka)
    fr.alpha_composite(c.done())
    put(fr, LG_SMALL, x0 + 90 - LG_SMALL.width / 2, y0 + bh / 2 - LG_SMALL.height / 2, k)
    n = int(clamp((t - T_COCINA + 0.05) / 0.11, 0, 6)); s_ = "COCINA"[:n]
    caret = (int(t * 2.4) % 2 == 0) or 0 < n < 6
    tt = text(s_ if s_ else " ", MF(700, 66), INK, 4); put(fr, tt, x0 + 175, y0 + bh / 2 - tt.height / 2, k if s_ else 0)
    if caret and k > 0.5:
        cx = x0 + 175 + (tt.width + 8 if s_ else 0); cc = Canvas(); cc.line([(cx, y0 + 58), (cx, y0 + bh - 58)], INK, 1, 3); fr.alpha_composite(cc.done())
    hint = text("Escribe en comentarios", MF(500, 30), MUTE); put(fr, hint, W / 2 - hint.width / 2, y0 - 70, k)
    return fr

# (t0, t1, scene, fade_in, fade_out): fades dip through the ground
SCENES = [(2.85, 8.3, sc_draw, True, True), (8.3, 11.5, sc_dext, True, True), (11.5, 16.3, sc_aext, True, True),
          (16.3, 20.32, sc_call, True, True), (24.78, 28.75, sc_close, True, True), (28.75, 33.9, sc_grid, False, True),
          (33.9, 36.6, sc_cta, False, False)]
def panel(t):
    fr = Image.new("RGBA", (W, H), BG + (255,))
    for t0, t1, fn, fi, fo in SCENES:
        if t0 <= t < t1:
            a = (eio(prog(t, t0, 0.28)) if fi else 1) * ((1 - eio(prog(t, t1 - 0.22, 0.22))) if fo else 1)
            if a > 0: fr.alpha_composite(alpha(fn(t, 1), a))
    return fr

# ---------------------------------------------------------------- watermark, ending
WM = alpha(logo_w(280, INK), 0.92); WM_POS = ((W - WM.width) // 2, 150)
END_LOGO = logo_w(720)
VID_END = 38.2; LOGO_T = VID_END + 0.3; TOTAL = round(LOGO_T + 2.7, 2)
_e = load(RC + "D_vert.jpg"); _e = _e.resize((W, round(_e.height * W / _e.width)), Image.LANCZOS)
END_IM = _e.crop((0, (_e.height - H) // 2, W, (_e.height - H) // 2 + H)) if _e.height >= H else _e.resize((W, H))
def end_frame(t):
    z = 1.0 + 0.05 * eio(prog(t, VID_END, 3.5)); cw, ch = W / z, H / z
    im = END_IM.resize((W, H), Image.LANCZOS, box=((W - cw) / 2, (H - ch) / 2 + (H - ch) * 0.15, (W + cw) / 2, (H + ch) / 2 + (H - ch) * 0.15))
    im = ImageEnhance.Brightness(im).enhance(0.5).convert("RGBA")
    lk = eo(prog(t, LOGO_T, 1.0))
    if lk > 0:
        sc = 0.97 + 0.03 * eo(prog(t, LOGO_T, 1.4)); lg = END_LOGO.resize((round(END_LOGO.width * sc), round(END_LOGO.height * sc)), Image.LANCZOS)
        put(im, lg, (W - lg.width) / 2, (H - lg.height) / 2, lk)
    return im.convert("RGB")

# subtitles on full-screen visuals: right under the picture
SUB_Y = [(0, 1330), (16.2, 1330), (16.5, 1370), (99, 1370)]
def sub_y(t): return _kf(SUB_Y, t, 1370)
def compose(t):
    if t >= VID_END + 0.6: return end_frame(t)
    tv = min(t, VID_END); sm = seam(tv); pa = panel_alpha(tv)
    s = clamp(sm / P) if pa >= 0.999 else 0.0
    fr = girl(tv, s).convert("RGBA")
    if sm > 0.5 and pa > 0.001:
        pn = panel(tv); fr.alpha_composite(alpha(pn.crop((0, 0, W, int(round(sm)))), pa), (0, 0))
    fr.alpha_composite(WM, WM_POS)
    full = clamp((sm - P) / (H - P))
    if sm <= P: cy = lerp(1450, P - 82, s)
    else: cy = lerp(1450, lerp(P - 82, sub_y(tv), full), pa)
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
    add(T_COCINA + 0.75, L.sfx_tick(), -14)
    add(LOGO_T, L.sfx_boom(), -12); add(LOGO_T + 0.05, L.sfx_shimmer(), -24)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(total, -1, 1) * 32767).astype("<i2").tobytes())
def _frame(i):
    if not GIRL: extract()
    p = f"{TMP}/out/{i:04d}.jpg"; compose(i / FPS).save(p, quality=94, subsampling=0); return p
def run(out):
    import shutil; shutil.rmtree(TMP + "/out", ignore_errors=True); os.makedirs(TMP + "/out", exist_ok=True)
    extract(); sfx = TMP + "/sfx.wav"; make_sfx(sfx)
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(int(round(TOTAL * FPS))), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/out/%04d.jpg", "-i", SRC, "-i", sfx,
        "-filter_complex", "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad[v];[2:a]aresample=44100[s];"
        "[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    elif sys.argv[1] == "words": print("\n".join(f"{a:6.2f} {w}" for w, a, b in WORDS))
    else:
        extract()
        for tt in sys.argv[3].split(","): compose(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
