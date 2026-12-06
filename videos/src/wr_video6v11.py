#!/usr/bin/env python3
# «Кухня» v11 (Polina 2026-12-06, on v10):
#  - light ground (#F6F3EE), no hard shadows, black watermark lower (y 150), ink subtitles on the light ground
#  - no music; the sound effects inside and the logo sound at the end stay
#  - after «…que vas a ver» Alena and the picture leave: the kitchen alone in the middle of the frame. First a line drawing
#    with its dimensions (2,80 × 0,96 × 1,15 m, model D), then the real closed kitchen, it opens on «Hasta que la abres» and
#    stays open and lit until «Parrilla…» (the factory clip at 19 s is gone)
#  - stickers in the site / deck colours: bronze #A06A3F with #F3EEE6 text
#  - after «Escribe COCINA» Alena stays, full screen, then the darkened kitchen photo + logo (photo to be replaced by Polina)
# Usage: wr_video6v11.py preview OUT_PREFIX t1,... (T) | wr_video6v11.py full OUT.mp4
import os, sys, inspect, textwrap, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import wr_video6v10 as N
from wr_video6v10 import A, V, M, K, K6, W, H, FPS, TMP, prog, ease_io, lerp, clamp, s2T, T2s
import wr_style as S, wr15_luban as L, wr_video3 as P3
from wr15_luban import ease_out, ss_canvas, ss_done, SS

BG = (246, 243, 238); INKD = (28, 26, 23); BRONZE = (160, 106, 63); LIGHT = (243, 238, 230); MUTE = (122, 113, 102)

# ---------------------------------------------------------------- light theme
V.GROUND = S.GROUND = Image.new("RGBA", (W, H), BG + (255,))
P3.GRAD0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))       # no dark top/bottom shade on the light ground
for m in (S, K, M, V):
    if hasattr(m, "GOLD"): m.GOLD = BRONZE
S.LINE = INKD; K.CREAM = INKD
exec(textwrap.dedent(inspect.getsource(S.frame_card)).replace("0.35 * a", "0.0"), S.__dict__)   # no drop shadow under the cards
_pill = S.pill
def pill(s, f, fg=None, bg=None, pad=(22, 10), outline=None): return _pill(s, f, LIGHT + (255,), BRONZE + (255,), pad)
S.pill = K.pill = pill
src = textwrap.dedent(inspect.getsource(K.place)).replace("fill=GOLD + (int(60 * k),)", "fill=(60, 50, 40, int(26 * k))")
exec(src, K.__dict__)                                    # soft contact shadow instead of the gold glow
_wm = V.WM.copy(); a_ = _wm.getchannel("A"); V.WM = Image.new("RGBA", _wm.size, INKD + (255,)); V.WM.putalpha(a_)
V.WM_POS = (V.WM_POS[0], 150)                            # lower: Instagram crops the very top

# subtitles: white with a shade over her video, ink without a shade on the light ground
DARK = [False]
_y = np.arange(H, dtype=np.float32); SOFT = P3._g(0.42 * np.exp(-((_y - V.SUB_CY) / 130) ** 2))   # no hard edge
_ds = M._draw_subs
def draw_subs(layer, t):
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); _ds(tmp, t)
    if not DARK[0] and N.edge(None) < 1:                # v11.3 (Polina): no gradient band, only a shadow under the letters
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(tmp.getchannel("A").point(lambda v: int(v * 0.55)).filter(ImageFilter.GaussianBlur(9)))
        layer.alpha_composite(sh, (0, 3)); layer.alpha_composite(tmp); return
    a = np.asarray(tmp).astype(np.float32); lum = a[..., :3].mean(2) / 255; al = a[..., 3] * np.clip((lum - 0.25) / 0.6, 0, 1)
    out = np.zeros_like(a); out[..., :3] = INKD; out[..., 3] = al
    layer.alpha_composite(Image.fromarray(out.astype(np.uint8), "RGBA"))
M._draw_subs = draw_subs
P3.BAND = Image.new("RGBA", (W, H), (0, 0, 0, 0))         # v11.3: no shade under the seam either

# ---------------------------------------------------------------- the kitchen reveal, full screen, no Alena
T = K.T
T_SC, T_NAD, T_HAS = T("escultura") - 0.1, T("Nadie") - 0.1, T("Hasta") - 0.1
T_OPEN = T("abres") + 0.05                               # the lid rises on «Hasta que la abres» (4 s of Polina's clip)
DX, DY, DZ = 2.80, 0.96, 1.15                            # model D (plegable), closed
SC = 200; O = (W / 2 - (DX - DY) / 2 * S.C30 * SC, 520 - ((DX + DY) * 0.25 - DZ / 2) * SC)
def lineart(fr, t, a):
    if a <= 0: return
    S.iso_box(fr, O, SC, (DX, DY, DZ), ease_io(prog(t, 8.2, 1.1)), 0.0, 0.0, a, windows=False)
    P = lambda x, y, z: S.iso(x, y, z, O, SC); f = S.MF(500, 26)
    if a > 0.99:
        S.iso_dim(fr, P(0, DY, 0), P(DX, DY, 0), (-26, 46), "2,80 m", prog(t, 8.9, 0.6), f)
        S.iso_dim(fr, P(DX, DY, 0), P(DX, 0, 0), (40, 22), "0,96", prog(t, 9.2, 0.5), f)
        S.iso_dim(fr, P(DX, 0, 0), P(DX, 0, DZ), (46, 0), "1,15", prog(t, 9.4, 0.5), f)
COBRE = os.environ.get("COBRE", "1") == "1"                 # v11.5 option: the whole reveal in Polina's copper renders
CLOSED = Image.open(K.RK + ("d_cobre_closed.png" if COBRE else "d_gris_closed.png")).convert("RGBA"); CLOSED = CLOSED.crop(CLOSED.getchannel("A").getbbox())
OPEN_CU = Image.open(K.RK + "d_cobre_open_front.png").convert("RGBA"); OPEN_CU = OPEN_CU.crop(OPEN_CU.getchannel("A").getbbox())
def sc_reveal(t):                                        # «Por fuera, una escultura de acero. Nadie diría… Hasta que la abres:
    fr = V.GROUND.copy()                                 #  la tapa se eleva … se enciende la luz y aparece una cocina completa»
    V.label_swap(fr, [(8.2, "Por fuera"), (T_SC + 0.9, "Escultura de acero"), (T_NAD, "¿Una cocina?"), (T_HAS, "Hasta que la abres"),
                      (T("techo") - 0.2, "La tapa se convierte en techo"), (T("enciende") - 0.1, "Se enciende la luz"),
                      (T("aparece") - 0.1, "Cocina completa")], t)
    ko = ease_io(prog(t, T_NAD + 0.2, 1.2)); kl = 1 - ease_io(prog(t, T("cocina", T("Nadie")) + 0.05, 0.6))               # line drawing -> the real kitchen
    lineart(fr, t, kl)
    h = 500 + 40 * ease_io(prog(t, T("aparece") - 0.3, 3.0))
    kc = ease_io(prog(t, T_OPEN - 0.3, 0.3))            # closed render -> the opening kitchen
    kx = ease_io(prog(t, T_OPEN + 0.15, 0.5)) if COBRE else kc   # copper: the closed box stays until the open one has risen
    if ko > 0 and kx < 1:
        k = ko * (1 - kx); K.place(fr, CLOSED, k, 330, 560 - 14 * (1 - ko) + (85 * ease_io(prog(t, T_HAS - 0.2, 0.6)) if COBRE else 0))   # copper: sits down onto the open kitchen's base
    if COBRE:                                            # the open copper kitchen rises out of the closed one (bottom-up wipe)
        box = None
        if kc > 0:
            r = ease_io(prog(t, T_OPEN - 0.3, 1.1)); o = OPEN_CU; m = np.zeros((o.height, 1), np.float32)
            yy = np.arange(o.height); edge_ = o.height * (1.15 - 1.3 * r); m[:, 0] = np.clip((yy - edge_) / 90, 0, 1)
            a = np.asarray(o.getchannel("A")).astype(np.float32) * m; o = o.copy(); o.putalpha(Image.fromarray(a.astype(np.uint8)))
            K.place(fr, o, min(1, kc * 2), h, 560)
    else: box = K.place(fr, K.open_frame((t - T_OPEN) * 24), kc, h) if kc > 0 else None
    if False:
        lay, d = K.layer(); K.brackets(d, box, ease_io(prog(t, T_SC + 0.7, 0.6)) * (1 - ease_io(prog(t, T_OPEN, 0.3)))); K.done(fr, lay)
        yb = box[1] + box[3] + 48
        K.gpill("Escultura de acero", prog(t, T_SC + 0.7, 0.4) * (1 - prog(t, T_NAD - 0.1, 0.2)), fr, W / 2, yb)
        K.gpill("Nadie diría que es una cocina", prog(t, T_NAD + 0.1, 0.4) * (1 - prog(t, T_OPEN, 0.3)), fr, W / 2, yb)
    if t < 8.55:                                         # the kitchen photo fades out as the drawing starts
        return Image.blend(K6.sc_elegant(t), fr, ease_io(prog(t, 8.1, 0.45)))
    return fr
SC_END = K.T_MARK
V.SCENES[:] = [(a, b, f) for a, b, f in V.SCENES if f not in (K.sc_sculpt, K.sc_open, K.sc_full)]
V.SCENES[:] = [(a, 8.1 if f is K6.sc_elegant else b, f) for a, b, f in V.SCENES]
i = [n for n, (a, b, f) in enumerate(V.SCENES) if f is K6.sc_elegant][0]
V.SCENES.insert(i + 1, (8.1, SC_END, sc_reveal))

# Polina's renders of model D (2026-12-06) for «gris claro, grafito o cobre»; the «Parrilla…» marks stay on the old front view
K.FRONT_MARK = K.FRONT["cobre" if COBRE else "gris"]
exec(textwrap.dedent(inspect.getsource(K.sc_marks)).replace('FRONT["gris"]', "FRONT_MARK"), K.__dict__)
V.SCENES[:] = [(a, b, K.sc_marks if f.__name__ == "sc_marks" else f) for a, b, f in V.SCENES]
exec(textwrap.dedent(inspect.getsource(K.sc_finish)).replace("1.0, 470, 650", "1.0, 560, 640").replace("ts[cur], 0.3)), 470, 650", "ts[cur], 0.3)), 560, 640")
     .replace("        if k > 0: put(", "        if False: put("), K.__dict__)          # v11.3: no colour names (too close to the kitchen)
V.SCENES[:] = [(a, b, K.sc_finish if f.__name__ == "sc_finish" else f) for a, b, f in V.SCENES]
for k in ("gris", "grafito", "cobre"): K.FRONT[k] = Image.open(K.RK + f"d_{k}_open.png").convert("RGBA")

T_NIGHT_END = T("cierras") - 0.25
V.SCENES[:] = [(a, T_NIGHT_END, f) if f.__name__ == "sc_night" else (T_NIGHT_END, b, f) if f.__name__ == "sc_close" else (a, b, f) for a, b, f in V.SCENES]

# ending photo (Polina 2026-12-06): model D in the garden with the villa, full screen, slow push, darkened under the logo
_eb = Image.open(K.RK + "end_d_jardin.jpg").convert("RGB")
END_IM = _eb.resize((W, round(_eb.height * W / _eb.width)), Image.LANCZOS)
def end_photo(t):
    z = 1.0 + 0.05 * ease_io(prog(t, V.LOGO_T - 0.6, 3.5)); cw, ch = W / z, H / z
    x0 = (END_IM.width - cw) / 2; y0 = (END_IM.height - ch) * 0.55
    return END_IM.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
M.end_photo = end_photo

N.SHOTS[2] = (18.8, 1.25, 0.5, 150)                     # v11.4: her head lower in the split, away from the subtitles
N.SHOTS[0] = (0.0, 1.3, 0.5, 200)
# ---------------------------------------------------------------- layout on T
N.EDGE_T[:] = [(0, 0), (N.E_IN, 0), (N.E_SPLIT, 1),
               (8.15, 1), (8.55, 2), (20.0, 2), (20.35, 1),         # the kitchen alone; cuts 9.77 and 18.8 under it
               (26.4, 1), (26.7, 2), (38.3, 2), (38.85, 0), (99, 0)]   # cuts 26.87, 31.67, 36.57; Alena full screen from «¿Te imaginas…» to the end
for c in N.CUTS:
    for dt in (-0.06, 0, 0.06):
        N.CUR[0] = c + dt; assert N.edge(None) >= H - 1, ("cut visible", c)

def frame_at(T_):
    N.CUR[0] = T_; DARK[0] = N.edge(None) > A.PANEL_H + (H - A.PANEL_H) * 0.5
    return M.compose(T2s(T_)).convert("RGB")
def _frame(i):
    if not A.GIRL: N.extract()
    p = f"{TMP}/v6no/{i:04d}.jpg"; frame_at(i / FPS).save(p, quality=95, subsampling=0); return p
def run(out):
    import shutil; shutil.rmtree(TMP + "/v6no", ignore_errors=True)
    N.extract(); os.makedirs(TMP + "/v6no", exist_ok=True)
    sfx = TMP + "/v6n_sfx.wav"; N.make_sfx(sfx)
    with Pool(os.cpu_count()) as pool: pool.map(_frame, range(int(round(N.TOTAL * FPS))), chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{TMP}/v6no/%04d.jpg", "-i", N.SRC, "-i", sfx,
        "-filter_complex", "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad[v];[2:a]aresample=44100[s];"
        "[v][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(N.TOTAL), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "full": run(sys.argv[2])
    else:
        N.extract()
        for tt in sys.argv[3].split(","): frame_at(float(tt)).save(f"{sys.argv[2]}_{float(tt):05.2f}.jpg", quality=85)
