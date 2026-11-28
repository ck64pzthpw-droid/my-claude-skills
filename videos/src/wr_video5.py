#!/usr/bin/env python3
# Video 5 «Diseño»: Alena (lip-sync video video5_src.mp4, 25 fps, 41.24 s) + atmosphere scenes in style v2.
# Engine: wr_video1v6.py (Video 1 v12): Alena always at the bottom, long full-screen pictures over the jump cuts
# (3.96 14.16 19.56 25.64 33.56 40.16), centred subtitles, ending photo + logo with Sergey's sound.
# New here: soft music bed (Polina 2026-11-28), no lower third, «Escribe CASA» CTA as a big accent, logo v4.
# Photos: Polina's generations from Figma (refs/v5/), placeholders until she sends final ones.
# Usage: wr_video5.py preview OUT_PREFIX t1,t2,...   |   wr_video5.py full OUT.mp4
import os, sys, io, math, glob, re, subprocess, wave
from multiprocessing import Pool
import numpy as np
import cairosvg
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import wr15_luban as L
import wr_alena90 as A
import wr_alena90s as V
import wr_video1v6 as M
import wr_style as S
import music
from wr_style import MF, text, put, pill, eyebrow, INK
from wr15_luban import W, H, GOLD, SS, clamp, prog, ease_out, ease_io, lerp, with_alpha, ss_canvas, ss_done

HERE, TMP, FPS = V.HERE, V.TMP, 25
RV = HERE + "/refs/v5/"
CWD, CHD, X0, EY, CYP = V.CWD, V.CHD, V.X0, V.EY, V.CYP

A.SRC = HERE + "/video5_src.mp4"; A.FPS = FPS
V.VID_END = VID_END = 41.24; V.LOGO_T = LOGO_T = 41.6; V.TOTAL = TOTAL = 44.6
V.LT = (-10, -9)                                       # no lower third (Polina)
V.CTA_T = 99                                           # CTA is a scene of its own here

# ---------------------------------------------------------------- presenter framing per source shot (row ~95 px above her head)
A.SHOTS[:] = [(0.0, 1.3, 0.68, 330), (3.96, 1.0, 0.5, 205), (14.16, 1.0, 0.5, 185), (19.56, 1.0, 0.5, 275),
              (25.64, 1.0, 0.5, 335), (33.56, 1.5, 0.52, 450), (40.16, 1.0, 0.5, 335)]
# 0 = Alena full screen, 1 = split (picture on top), 2 = picture full screen (hides a jump cut)
A.EDGE[:] = [(0.0, 0), (0.3, 0), (0.7, 1), (3.55, 1), (3.8, 2), (4.4, 2), (4.85, 0),        # cut 3.96
             (8.45, 0), (8.85, 1), (13.75, 1), (13.98, 2), (15.35, 2), (15.7, 1),            # cut 14.16
             (18.25, 1), (18.55, 2), (25.95, 2), (26.3, 1),                                  # cuts 19.56 + 25.64: one long picture
             (33.15, 1), (33.38, 2), (34.55, 2), (34.9, 1),                                  # cut 33.56
             (39.75, 1), (39.98, 2), (99, 2)]                                                # cut 40.16 -> ending

# ---------------------------------------------------------------- words: syllable-weighted inside each spoken segment
# segments = speech between the pauses of the source (silencedetect -35 dB), text = Polina's script 5 «Diseño»
SEG = [(0.00, 2.32, "Hay casas que se compran por necesidad"),
       (2.44, 3.77, "Esta se compra"), (3.93, 5.16, "por cómo te hace sentir"),
       (5.36, 8.61, "Abres los ojos y lo primero que ves no es una pared:"),
       (8.83, 9.82, "es el paisaje,"), (10.03, 11.35, "al otro lado del cristal"),
       (11.56, 14.83, "El café, la luz de la mañana entrando despacio"),
       (15.06, 18.17, "y un silencio que solo se rompe cuando tú quieres"),
       (18.40, 20.87, "Al caer la tarde, fuera se apaga el día"),
       (21.07, 23.12, "y dentro la luz se vuelve cálida"),
       (23.32, 25.11, "Las cortinas se cierran solas"),
       (25.32, 27.91, "Todo funciona sin que tengas que pensar en nada"),
       (28.14, 29.34, "Y cada vez que llegas,"), (29.47, 31.33, "miras tu casa como el primer día"),
       (31.56, 33.99, "Es ese lugar al que siempre quieres volver"),
       (34.19, 37.22, "Y puede estar en tu terreno en tan solo cuatro meses"),
       (37.44, 41.09, "Escribe «CASA» en comentarios y te ayudamos a elegir la tuya")]
def syl(w):
    w = re.sub(r"[^a-záéíóúüñ]", "", w.lower())
    n = len(re.findall(r"[iuü]?[aeoáéíóú][iuy]?|[iuü]+", w)) if w else 1
    return max(1, n) + 0.6                              # + a little per word for consonants / word gap
WL = []
for a, b, s in SEG:
    ws = s.split(); wt = [syl(w) for w in ws]; tot = sum(wt); acc = 0
    for w, x in zip(ws, wt): WL.append((w, round(a + (b - a) * acc / tot, 2))); acc += x
A.WL[:] = WL
A.CH_TXT[:] = ["Hay casas que / se compran / =por necesidad", "Esta se compra / por cómo / =te hace sentir",
    "Abres los ojos / y lo primero que ves", "=no es una pared:", "es / =el paisaje,", "al otro lado / =del cristal",
    "=El café,", "la luz de / =la mañana", "entrando / =despacio", "y un / =silencio", "que solo se rompe / =cuando tú quieres",
    "Al caer / =la tarde,", "fuera se apaga / =el día", "y dentro la luz / =se vuelve cálida", "Las cortinas / =se cierran solas",
    "Todo funciona / =sin que tengas", "que pensar / =en nada", "Y cada vez / =que llegas,", "miras tu casa / =como el primer día",
    "Es ese lugar / al que siempre / =quieres volver", "Y puede estar / =en tu terreno", "en tan solo / =cuatro meses",
    "Escribe / =«CASA»", "en comentarios / y te ayudamos", "a elegir / =la tuya"]
L.CHUNKS = V.build_chunks(); L.CHUNKS[-1].end = VID_END
M._centre_lines()
M.SUB_COVER[:] = [(0, 1330), (99, 1330)]

# ---------------------------------------------------------------- logo v4 (white, no background)
def _logo(w):
    png = cairosvg.svg2png(url=HERE + "/refs/wr_logo_v4.svg", output_width=w * 2)
    im = Image.open(io.BytesIO(png)).convert("RGBA"); m = im.width // 60
    pad = Image.new("RGBA", (im.width + 2 * m, im.height + 2 * m), (0, 0, 0, 0)); pad.alpha_composite(im, (m, m))
    return pad.resize((w, round(pad.height * w / pad.width)), Image.LANCZOS)
V.WM = with_alpha(_logo(280), 0.92); V.WM_POS = ((W - V.WM.width) // 2, 84)
V.END_LOGO = _logo(600)

# ---------------------------------------------------------------- photos (Polina's generations, Figma 2026-11-28)
def card(name, cx=0.5, cy=0.5): return L.cover(RV + name, CWD * 2, CHD * 2, cx, cy)
WHITE13 = card("casa13-blanco.png", 0.5, 0.5)
WHITE13_G = ImageEnhance.Color(WHITE13).enhance(0.0)                 # "por necesidad": grey, neutral
AFRAME = card("aframe-vinedo-tarde.png", 0.5, 0.62)
AFRAME_R = card("aframe-vinedo-tarde.png", 0.5, 0.45)
BED = card("dormitorio-vista.png", 0.5, 0.5)
OLIVOS = card("casa13-olivos.png", 0.5, 0.6)
def _day(im):                                                        # the same evening photo, as a cool bright day
    d = ImageEnhance.Color(im).enhance(0.55); d = ImageEnhance.Brightness(d).enhance(1.12)
    return Image.blend(d, Image.new("RGB", d.size, (170, 200, 235)), 0.16)
AFRAME_DAY = _day(AFRAME)
_e = Image.open(RV + "aframe-vinedo-tarde.png").convert("RGB")
END_BIG = _e.resize((round(_e.width * H / _e.height), H), Image.LANCZOS)   # 1707 x 1920, panned across
def end_photo(t):
    x = lerp(0, END_BIG.width - W, ease_io(prog(t, 39.9, 4.6)))
    return END_BIG.crop((int(x), 0, int(x) + W, H)).convert("RGBA")
M.end_photo = end_photo

def cardk(img, z=1.0, cx=0.5, cy=0.5): return V.card_img(img, z, cx, cy)

# ---------------------------------------------------------------- scenes
def sc_hook(t):                                        # 0 - 4.85 bought out of need -> bought for how it feels
    fr = V.GROUND.copy()
    V.label_swap(fr, [(0.55, "Por necesidad"), (2.5, "Por cómo te hace sentir")], t)
    c = V.wipe_seq(cardk(WHITE13_G, 1.02 + 0.03 * prog(t, 0.4, 2.2)),
                   [(2.45, cardk(AFRAME, 1.03 + 0.06 * prog(t, 2.45, 2.6), 0.5, 0.55))], t)
    V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 0.45, 0.45)))
    return fr

def _light(c, k, t):                                   # warm morning light entering slowly from the window side
    if k <= 0: return c
    w, h = c.size; x = np.arange(w, dtype=np.float32)[None, :]; y = np.arange(h, dtype=np.float32)[:, None]
    front = lerp(w * 1.1, -w * 0.2, k)
    band = np.clip((x + 0.35 * y - front) / (w * 0.55), 0, 1) ** 1.4 * 0.33 * min(1, k * 3)
    lay = np.zeros((h, w, 4), np.uint8); lay[..., :3] = (255, 196, 128); lay[..., 3] = (band * 255).astype(np.uint8)
    c = c.copy(); c.alpha_composite(Image.fromarray(lay, "RGBA")); return c
def sc_view(t):                                        # 8.45 - 15.7 the landscape behind the glass, then morning light
    fr = V.GROUND.copy()
    V.label_swap(fr, [(8.9, "El paisaje"), (11.6, "La luz de la mañana")], t)
    z = 1.02 + 0.16 * ease_io(prog(t, 8.8, 7.0))
    c = _light(cardk(BED, z, 0.8, 0.5), ease_io(prog(t, 11.6, 3.6)), t)
    V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 8.8, 0.45)))
    return fr

def sc_silence(t):                                     # 15.7 - 18.55 sound waves calm down to one quiet line
    fr = V.GROUND.copy()
    V.label_swap(fr, [(15.6, "Silencio")], t)
    lay, d = ss_canvas(W, H); s = SS
    cy = V.CARD_CY; x0, x1 = 150, W - 150; n = 260
    calm = ease_io(prog(t, 15.9, 1.4)); pulse = math.exp(-((t - 17.35) / 0.28) ** 2)    # "cuando tú quieres": one soft beat
    for j, (amp, al, ph) in enumerate(((150, 255, 0.0), (95, 120, 1.7), (60, 70, 3.1))):
        pts = []
        for i in range(n + 1):
            u = i / n; env = math.sin(math.pi * u) ** 1.5
            a = amp * env * ((1 - calm) + 0.55 * pulse * math.exp(-((u - 0.5) / 0.08) ** 2) * (j == 0))
            y = cy + a * math.sin(2 * math.pi * (u * (5 + 2 * j)) + ph + t * 3.2)
            pts.append(((x0 + (x1 - x0) * u) * s, y * s))
        d.line(pts, fill=GOLD + (al,), width=int((2.2 if j == 0 else 1.4) * s), joint="curve")
    fr.alpha_composite(with_alpha(ss_done(lay, W, H), ease_out(prog(t, 15.65, 0.4))))
    return fr

def _curtains(c, k):                                   # two linen panels slide in from both sides and meet in the middle
    if k <= 0: return c
    w, h = c.size; c = c.copy(); half = int(w / 2 * k) + 1
    pnl = Image.new("RGBA", (w // 2 + 2, h), (233, 225, 212, 250)); d = ImageDraw.Draw(pnl)
    for i in range(0, pnl.width, 46):                  # soft folds
        d.rectangle([i, 0, i + 18, h], fill=(214, 204, 188, 250))
    pnl = pnl.filter(ImageFilter.GaussianBlur(9))
    c.alpha_composite(pnl.crop((pnl.width - half, 0, pnl.width, h)), (0, 0))
    c.alpha_composite(pnl.crop((0, 0, half, h)), (w - half, 0))
    return c
def _dusk(img, k):                                     # evening: the room darkens a little, warm light inside
    if k <= 0: return img
    return Image.blend(img, ImageEnhance.Brightness(Image.blend(img, Image.new("RGBA", img.size, (255, 170, 90, 255)), 0.12)).enhance(0.78), k)
def sc_evening(t):                                     # 18.55 - 25.95 full screen: day goes out, warm light, curtains close
    fr = V.GROUND.copy()
    V.label_swap(fr, [(18.6, "Al caer la tarde"), (21.15, "Luz cálida"), (23.4, "Cortinas automáticas")], t)
    kd = ease_io(prog(t, 19.0, 2.6))                   # day -> golden hour
    c = Image.blend(cardk(AFRAME_DAY, 1.04 + 0.05 * prog(t, 18.5, 4.8)), cardk(AFRAME, 1.04 + 0.05 * prog(t, 18.5, 4.8)), kd)
    kb = ease_io(prog(t, 23.2, 0.6))                   # the bedroom window at dusk, curtains close by themselves
    if kb > 0:
        b = _curtains(_dusk(cardk(BED, 1.18, 0.8, 0.5), 1.0), ease_io(prog(t, 23.75, 1.5)))
        c = L.wipe(c, b, kb * (CWD + 80), 80, line=kb < 1)
    V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 18.55, 0.4)))
    return fr

TOGGLES = [("Luz", 25.6), ("Clima", 26.15), ("Cortinas", 26.7)]
def sc_smart(t):                                       # 25.95 - 28.1 everything works without thinking
    fr = V.GROUND.copy()
    V.label_swap(fr, [(25.4, "Todo funciona solo")], t)
    f = MF(500, 34); gap = 30; rw, rh = CWD, 120; y = V.CARD_TOP + 40
    for i, (name, t0) in enumerate(TOGGLES):
        kin = ease_out(prog(t, 25.35 + i * 0.12, 0.45))
        if kin <= 0: continue
        yy = y + i * (rh + gap) + (1 - kin) * 18
        row, d = ss_canvas(rw, rh); s = SS
        d.rounded_rectangle([0, 0, rw * s - 1, rh * s - 1], 22 * s, fill=(255, 255, 255, 10), outline=(255, 255, 255, 46), width=s)
        on = ease_io(prog(t, t0, 0.35)); tw_, th_ = 104, 56; tx = rw - 48 - tw_; ty = (rh - th_) / 2
        col = tuple(int(lerp(a, b, on)) for a, b in zip((70, 70, 76), GOLD))
        d.rounded_rectangle([tx * s, ty * s, (tx + tw_) * s, (ty + th_) * s], th_ / 2 * s, fill=col + (255,))
        kx = tx + 6 + (tw_ - th_) * on; d.ellipse([kx * s, (ty + 6) * s, (kx + th_ - 12) * s, (ty + th_ - 6) * s], fill=(255, 255, 255, 255))
        row = ss_done(row, rw, rh); row.alpha_composite(text(name, f), (44, (rh - 44) // 2))
        put(fr, row, (W - rw) / 2, yy, kin)
    return fr

def sc_home(t):                                        # 28.1 - 34.9 your house as on the first day; the place to come back to
    fr = V.GROUND.copy()
    V.label_swap(fr, [(28.2, "Como el primer día"), (31.6, "Siempre quieres volver")], t)
    c = V.wipe_seq(cardk(OLIVOS, 1.12 - 0.1 * ease_io(prog(t, 28.1, 3.3)), 0.45, 0.55),
                   [(31.5, cardk(AFRAME_R, 1.12 - 0.1 * ease_io(prog(t, 31.5, 3.4)), 0.4, 0.5))], t)
    V.show_card(fr, c, V.CARD_CY, ease_out(prog(t, 28.0, 0.45)))
    return fr

def sc_4m(t):                                          # 34.9 - 37.4 on your plot in only four months
    fr = V.GROUND.copy()
    V.label_swap(fr, [(34.3, "En tu terreno")], t)
    r = V.show_card(fr, cardk(OLIVOS, 1.02 + 0.07 * prog(t, 34.2, 3.4), 0.5, 0.6), V.CARD_CY, ease_out(prog(t, 34.15, 0.45)))
    k4 = prog(t, 36.05, 0.45)                          # on "cuatro meses"
    if r and k4 > 0:
        n = text("4", MF(300, 150), (255, 255, 255, 255), -2); u = text("meses", MF(400, 50), GOLD + (255,), 1)
        x, y = r[0] + 40, r[1] + CHD - 40 - n.height
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.alpha_composite(n, (int(x), int(y))); lay.alpha_composite(u, (int(x + n.width + 10), int(y + n.height - u.height - 26)))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6)))
        fr.alpha_composite(with_alpha(sh, ease_out(k4))); fr.alpha_composite(with_alpha(lay, ease_out(k4)), (0, int((1 - ease_out(k4)) * 16)))
    return fr

def sc_cta(t):                                         # 37.4 - end: «CASA» in a comment bubble, the accent of the video
    fr = V.GROUND.copy()
    kin = ease_out(prog(t, 37.45, 0.45))
    eyebrow(fr, "Escribe en comentarios", W / 2, EY + 10, kin, center=True)
    bw, bh, tail = 760, 300, 46; cx, cy = W / 2, V.CARD_CY - 10
    pop = 1 + 0.035 * math.sin(math.pi * prog(t, 37.75, 0.35))
    lay, d = ss_canvas(bw + 4, bh + tail + 4); s = SS
    d.rounded_rectangle([2 * s, 2 * s, (bw + 2) * s, (bh + 2) * s], 40 * s, fill=(255, 255, 255, 12), outline=GOLD + (255,), width=3 * s)
    d.polygon([(130 * s, (bh + 1) * s), (130 * s, (bh + tail) * s), (200 * s, (bh + 1) * s)], fill=GOLD + (255,))
    d.polygon([(134 * s, (bh - 1) * s), (134 * s, (bh + tail - 12) * s), (190 * s, (bh - 1) * s)], fill=INK + (255,))
    b = ss_done(lay, bw + 4, bh + tail + 4)
    word = "CASA"; nshow = int(clamp(prog(t, 37.8, 0.5)) * len(word) + 0.999) if t >= 37.8 else 0
    wt = text(word, MF(600, 150), GOLD + (255,), 18)
    if nshow:
        part = text(word[:nshow], MF(600, 150), GOLD + (255,), 18)
        b.alpha_composite(part, (int((b.width - wt.width) / 2), int((bh - wt.height) / 2) + 4))
    if (t * 2.2) % 1 < 0.55 or nshow < len(word):     # typing caret
        xx = (b.width - wt.width) / 2 + (text(word[:nshow], MF(600, 150), GOLD + (255,), 18).width if nshow else 0) + 6
        ImageDraw.Draw(b).rectangle([xx, bh / 2 - 62, xx + 5, bh / 2 + 62], fill=(255, 255, 255, 220))
    b = b.resize((round(b.width * pop), round(b.height * pop)), Image.LANCZOS)
    put(fr, b, cx - b.width / 2, cy - (bh * pop) / 2 + (1 - kin) * 24, kin)
    ks = ease_out(prog(t, 39.0, 0.5))                  # "y te ayudamos a elegir la tuya"
    put(fr, text("Te ayudamos a elegir la tuya", MF(400, 34), (255, 255, 255, 230)), W / 2, cy + bh / 2 + tail + 40 + (1 - ks) * 14, ks, "mt")
    return fr

V.SCENES[:] = [(0.0, 4.85, sc_hook), (8.45, 15.7, sc_view), (15.7, 18.55, sc_silence), (18.55, 25.95, sc_evening),
               (25.95, 28.1, sc_smart), (28.1, 34.9, sc_home), (34.9, 37.4, sc_4m), (37.4, 99, sc_cta)]

# ---------------------------------------------------------------- sound: VO + soft music bed (ducked) + a few ticks + the logo sound
def make_sfx(path):
    SR = L.SR; total = np.zeros((int(TOTAL * SR) + SR * 2, 2))
    def add(t, snd, g):
        i = max(0, int(t * SR)); seg = snd * L.db(g); total[i:i + len(seg)] += seg[:len(total) - i]
    for _, t0 in TOGGLES: add(t0, L.sfx_tick(), -19)
    add(37.85, L.sfx_tick(), -15); add(36.05, L.sfx_pop(1200, 700, 0.12), -19)
    add(LOGO_T, L.sfx_boom(), -12); add(LOGO_T + 0.05, L.sfx_shimmer(), -24)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(total, -1, 1) * 32767).astype("<i2").tobytes())

def extract():
    d = TMP + "/v5_frames"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
def _frame(i):
    if not A.GIRL: extract()
    p = f"{TMP}/v5o/{i:04d}.jpg"; M.compose(i / FPS).save(p, quality=95, subsampling=0); return p
def run(out):
    extract(); os.makedirs(TMP + "/v5o", exist_ok=True)
    sfx = TMP + "/v5_sfx.wav"; make_sfx(sfx); mus = TMP + "/v5_music.wav"; music.write(mus, TOTAL, LOGO_T + 0.6)
    n = int(round(TOTAL * FPS))
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v5o/%04d.jpg", "-i", A.SRC, "-i", sfx, "-i", mus,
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
