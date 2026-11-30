#!/usr/bin/env python3
# Video 2 «domótica» v7 (Polina 2026-11-29): her new pictures and screen recording, ground in our tone #1C1A17.
#  - opening: new screen recording (Google results for modular houses, 2026-11-29), frames in TMP_DIR/recf2:
#      ffmpeg -ss 3.0 -i "Запись экрана 2026-11-29 в 16.43.04.mov" -vf "crop=2952:1436:0:0,setpts=PTS/1.3,fps=30,scale=1200:-2" -t 5.8 recf2/r_%04d.jpg
#  - 100 -> 200 m²: long capsule -> big single-storey -> two-storey (refs/v2v7, Polina's generations)
#  - interior, sci-fi control and the final "casa de tus sueños": her interiors / house
# Usage: wr_video2v7.py preview OUT_PREFIX t1,t2,...   |   wr_video2v7.py full OUT.mp4
import sys, glob, wave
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
    for x in range(0, W + 1, 90): d.line([(x, 0), (x, H)], fill=(255, 238, 215, 6), width=1)
    for y in range(V.CYP % 90, H, 90): d.line([(0, y), (W, y)], fill=(255, 238, 215, 6), width=1)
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

# v7.3 (Polina): the source lip-sync is 25 fps padded to 30 (a duplicate every 6th frame -> visible stutter).
# Drop the duplicates (decimate) and render the whole video at 25 fps.
import os, subprocess
Q.FPS = A.FPS = 25
def extract():
    d = V.TMP + "/v2_frames25"; os.makedirs(d, exist_ok=True)
    if not glob.glob(d + "/*.jpg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.SRC, "-vf", f"decimate=cycle=6,scale={W}:{H}", "-q:v", "2", d + "/g_%04d.jpg"], check=True)
    A.GIRL[:] = sorted(glob.glob(d + "/*.jpg"))
    A.GIRL[:3] = [A.GIRL[3]] * 3                         # v7.4: the lip-sync's first 3 frames are a different pose (jump) -> hold frame 4
Q.extract = extract
# v7.3 (Polina): Alena alone, full screen, until «pequeña y estrecha»; only then the scrolling search results come in
A.EDGE[:] = [(0.0, 0), (2.15, 0), (2.55, 1)] + [e for e in A.EDGE if e[0] >= 7.7]
T_IN = 2.3
def sc_hook(t):
    fr = V.GROUND.copy()
    V.label_swap(fr, [(T_IN + 0.05, "Casas modulares"), (3.84, "Cosa del pasado")], t)
    i = min(len(Q.REC) - 1, max(0, int((min(t, 5.0) - T_IN) * 30 * 1.25)))      # recording frames are 30 fps; a bit faster
    im = Image.open(Q.REC[i]).convert("RGB")
    kg = Q.ease_io(Q.prog(t, 4.88, 0.5))
    if kg > 0:
        g = im.convert("L").convert("RGB"); im = Image.blend(im, Image.blend(g, Image.new("RGB", im.size, (20, 20, 22)), 0.35), kg)
    V.show_card(fr, V.card_img(im, 1.02 + 0.05 * Q.prog(t, T_IN, 2.7)), V.CARD_CY, Q.ease_out(Q.prog(t, T_IN, 0.4)))
    return fr
V.SCENES[:] = [(a, b, sc_hook if f is Q.sc_hook else f) for a, b, f in V.SCENES]


# v7.5 (Polina): no blue or grey on the dark ground -> cards and strokes in our warm palette
import inspect, textwrap
CARD_W = (38, 35, 31)                                     # card a touch lighter than #1C1A17, same warm hue
MUTE = (122, 113, 102)                                    # #7A7166, the site's muted tone (instead of grey/white hairlines)
CREAM = "(240, 230, 214, 230)"                            # labels: warm white
Q.CARD_W, Q.MUTE = CARD_W, MUTE
_REPL = [("(24, 24, 28", "(38, 35, 31"), ("(26, 26, 30", "(38, 35, 31"), ("(20, 20, 22", "(29, 27, 26"),
         ("(255, 255, 255, 40)", "MUTE + (150,)"), ("(255, 255, 255, 60)", "MUTE + (170,)"), ("(255, 255, 255, 70)", "MUTE + (180,)"),
         ("(255, 255, 255, 50)", "MUTE + (200,)"), ("(255, 255, 255, 80)", "MUTE + (230,)"),
         ("(255, 255, 255), 0.2", "MUTE, 0.6"), ("(255, 255, 255), 0.6", "MUTE, 1"),
         ("(255, 255, 255, 200)", CREAM), ("(255, 255, 255, 230)", CREAM)]
_new = {}
for _n, _f in list(vars(Q).items()):
    if not inspect.isfunction(_f) or _f.__module__ != Q.__name__: continue
    _src = textwrap.dedent(inspect.getsource(_f)); _s2 = _src
    for a, b in _REPL: _s2 = _s2.replace(a, b)
    if _s2 != _src: exec(_s2, Q.__dict__); _new[_f] = Q.__dict__[_n]
V.SCENES[:] = [(a, b, _new.get(f, f)) for a, b, f in V.SCENES]
print("warm-patched:", sorted(f.__name__ for f in _new))


# v7.6 (Polina): new ending audio instead of «Escríbenos por mensaje privado…»; extra pause trimmed;
# her lips no longer match, so from here on only the design is shown (full-screen cover, no face)
END_MP3 = RP + "alena-ending-v4.mp3"
T0 = 47.55                                                # old «Escríbenos» started at 47.64
A_SEG, B_SEG = (0.05, 1.68), (1.95, 7.0)                  # 0.36 s silence after «¿…así?» cut to ~0.18 s
OFF_A = T0 - A_SEG[0]; OFF_B = T0 + (A_SEG[1] - A_SEG[0]) - B_SEG[0]
_wa = [("¿Te", 0.08), ("imaginas", 0.30), ("viviendo", 0.80), ("así?", 1.38)]
_wb = [("Escribe", 2.05), ("CASA", 2.75), ("en", 3.10), ("comentarios", 3.30), ("y", 4.33), ("te", 4.45), ("ayudamos", 4.60),
       ("a", 5.12), ("elegir", 5.20), ("tu", 5.72), ("casa", 5.95), ("del", 6.42), ("futuro", 6.62)]
_i = [w for w, _ in A.WL].index("Escríbenos")
A.WL[_i:] = [(w, round(x + OFF_A, 2)) for w, x in _wa] + [(w, round(x + OFF_B, 2)) for w, x in _wb]
A.CH_TXT[-3:] = ["¿Te imaginas / =viviendo así?", "Escribe / =CASA / en comentarios", "y te ayudamos / =a elegir", "tu casa / =del futuro"]
VID_END = round(OFF_B + 6.92 + 0.22, 2); LOGO_T = VID_END + 0.22; TOTAL = LOGO_T + 2.75
for m in (Q, V): m.VID_END, m.LOGO_T, m.TOTAL = VID_END, LOGO_T, TOTAL
CTA_T = round(OFF_B + 2.05 - 0.1, 2); Q.CTA_T = V.CTA_T = CTA_T
A.EDGE[:] = [e for e in A.EDGE if e[0] < T0 - 0.4] + [(T0 - 0.35, 1), (T0 - 0.05, 2), (99, 2)]
L.CHUNKS = V.build_chunks(); L.CHUNKS[-1].end = VID_END
exec(textwrap.dedent(inspect.getsource(V.cta_button)).replace('"Escríbenos"', '"Escribe CASA"'), V.__dict__)
END_IMGS = [(T0, L.cover(RP + "p17-interior-olivos.png", V.CWD * 2, V.CHD * 2, 0.5, 0.5)),     # «¿Te imaginas viviendo así?»
            (OFF_B + 2.0, A.HOUSE),                                                            # «Escribe CASA en comentarios»
            (OFF_B + 4.3, L.cover(RP + "p11.png", V.CWD * 2, V.CHD * 2, 0.5, 0.55))]           # «te ayudamos a elegir tu casa del futuro»
ECY = 820                                                 # full-screen end: house card centred lower (no Alena below any more)
V.CTA_CY = ECY + V.CHD / 2
def sc_cta(t):
    fr = V.GROUND.copy()
    V.label_swap(fr, [(T0 + 0.05, "Así se vive"), (OFF_B + 4.3, "Tu casa del futuro")], t, ECY - V.CHD / 2 - 62)
    c = V.card_img(END_IMGS[0][1], 1.0 + 0.03 * Q.prog(t, T0, 7.0))
    for t1, im in END_IMGS[1:]:                           # v7.7 (Polina): not one picture for 7 s -> interior, house, house
        k = Q.ease_io(Q.prog(t, t1 - 0.2, 0.4))
        if k > 0: c = Image.blend(c, V.card_img(im, 1.0 + 0.03 * Q.prog(t, t1, 4.0)), k)
    V.show_card(fr, c, ECY, Q.ease_out(Q.prog(t, T0 - 0.05, 0.5)))
    return fr
V.SCENES[:] = [(a, b, sc_cta if f.__name__ == "sc_cta" else f) for a, b, f in V.SCENES]
SUB_END = int(V.CTA_CY + 95)
V.CTA_T = Q.CTA_T = 1e6                                  # v7.8 (Polina): no «Escribe CASA» button at the end, only pictures + subtitles
_draw0 = L.draw_subs
def draw_subs2(layer, t):                                 # on the end cover: subtitles under the house card
    if t < T0 - 0.05: return _draw0(layer, t)
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); Q._draw_subs(tmp, t); sh = SUB_END - V.SUB_CY
    layer.alpha_composite(tmp.crop((0, 0, W, H - sh)), (0, sh))
L.draw_subs = draw_subs2

def make_voice(path):                                     # source voice up to T0, then the new ending (level-matched)
    sr = 44100; rd = lambda f, *a: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", *a, "-i", f, "-ac", "2", "-ar", str(sr),
                    "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
    src = rd(A.SRC); new = rd(END_MP3)
    rms = lambda x: float(np.sqrt((x ** 2).mean()) + 1e-9)
    g = rms(src[int(40 * sr):int(47 * sr)]) / rms(new[int(0.1 * sr):int(6.9 * sr)])
    out = np.zeros((int((TOTAL + 1) * sr), 2), np.float32); n0 = int(T0 * sr); fade = int(0.04 * sr)
    out[:n0] = src[:n0]; out[n0 - fade:n0] *= np.linspace(1, 0, fade)[:, None]
    for (a, b), off in ((A_SEG, OFF_A), (B_SEG, OFF_B)):
        seg = new[int(a * sr):int(b * sr)] * g; f2 = int(0.02 * sr); seg[:f2] *= np.linspace(0, 1, f2)[:, None]; seg[-f2:] *= np.linspace(1, 0, f2)[:, None]
        i = int((off + a) * sr); out[i:i + len(seg)] += seg
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(sr); f.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
def run(out):
    Q.extract(); os.makedirs(V.TMP + "/v2o", exist_ok=True); sfx = V.TMP + "/v2_sfx.wav"; Q.make_sfx(sfx)
    voice = V.TMP + "/v2_voice.wav"; make_voice(voice); n = int(round(TOTAL * Q.FPS))
    from multiprocessing import Pool
    with Pool(os.cpu_count()) as pool: pool.map(Q._frame, range(n), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(Q.FPS), "-i", f"{V.TMP}/v2o/%04d.jpg", "-i", voice, "-i", sfx,
        "-filter_complex", "[1:a]aresample=44100,apad[v];[2:a]aresample=44100[s];"
        "[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)
Q.run = run

if __name__ == "__main__":
    if sys.argv[1] == "full":
        import shutil; shutil.rmtree(V.TMP + "/v2o", ignore_errors=True); Q.run(sys.argv[2])
    else:
        Q.extract()
        for tt in sys.argv[3].split(","): V.compose(float(tt)).convert("RGB").save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
