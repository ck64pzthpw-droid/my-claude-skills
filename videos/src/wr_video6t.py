"""«Кухня» intro transition variants (Polina 2026-11-30: the logo card between her two locations still feels off).
VAR=blur : Alena stays on screen; picture softly blurs and darkens, our logo floats in, the new location sharpens back
VAR=fade : a slow cross-dissolve from the marina to the promenade, no logo"""
import os, sys, subprocess
from PIL import Image, ImageFilter, ImageEnhance
import wr_video6 as K
from wr_video6 import A, V, M, S, W, H, FPS, TMP, prog, ease_io, put
VAR = os.environ.get("VAR", "blur")
CUT = 3.4
A.EDGE[:5] = [(0.0, 0), (3.12, 0)]                       # no panel over her at the cut
# v6 (Polina): calm intro. On «la cocina exterior» the kitchen card appears over her, then glides up into the top half (split)
T_IN = K.T("exterior") - 0.1; T_UP = T_IN; T_RISE = 0.8; T_SPLIT = T_IN + 1.05   # v7: rises from the bottom, never sits on her face
i = A.EDGE.index((6.25, 0)); j = A.EDGE.index((8.45, 1)); A.EDGE[i:j + 1] = [(T_IN + 0.45, 0), (T_SPLIT, 1)]   # the dark top opens behind the card as it arrives
T_OUT = 1e9
V.SCENES[:3] = [(0.0, 6.3, K.sc_alena)]
_g = A.girl_frame
LOGO = V.END_LOGO.resize((520, round(520 * V.END_LOGO.height / V.END_LOGO.width)), Image.LANCZOS)
def girl_frame(t, split):
    g, y0 = _g(t, split)
    if split > 0.01: return g, y0
    if T_OUT <= t:                                       # blur + fade to our ground before the kitchens
        k = ease_io(prog(t, T_OUT, 0.6))
        g = g.convert("RGB").filter(ImageFilter.GaussianBlur(28 * k))
        return Image.blend(g, Image.new("RGB", g.size, K.INK), k).convert("RGBA"), y0
    if not (2.6 < t < 5.4): return g, y0
    if VAR == "fade":
        k = ease_io(prog(t, CUT, 0.7))
        if 0 < k < 1:
            a, _ = _g(CUT - 1 / FPS, split); g = Image.blend(a.convert("RGB"), g.convert("RGB"), k).convert("RGBA")
        return g, y0
    k = ease_io(prog(t, 2.85, 0.55)) if t < CUT else 1 - ease_io(prog(t, 4.7, 0.6))   # logo held ~1 s longer
    if k > 0:
        g = g.convert("RGB").filter(ImageFilter.GaussianBlur(28 * k)); g = ImageEnhance.Brightness(g).enhance(1 - 0.62 * k).convert("RGBA")
        lk = ease_io(prog(t, 3.0, 0.4)) * (1 - ease_io(prog(t, 4.6, 0.45)))
        if lk > 0: put(g, LOGO, W / 2, 760, lk, "mm")
    return g, y0
A.girl_frame = girl_frame

KIT = K.PH["light"]
def sc_elegant(t):                                       # one kitchen, slow zoom, no cuts («…la cocina exterior más elegante que vas a ver»)
    fr = V.GROUND.copy()
    if t >= T_SPLIT: K.pcard(fr, KIT, 1.0 + 0.04 * prog(t, T_SPLIT, 2.5))
    return fr
V.SCENES[:] = [(a, b, f) for a, b, f in V.SCENES if f is not K.sc_elegant]
k0 = [n for n, (a, b, f) in enumerate(V.SCENES) if f is K.sc_sculpt][0]
V.SCENES[k0 - 1] = (V.SCENES[k0 - 1][0], T_IN, K.sc_alena); V.SCENES.insert(k0, (T_IN, 8.45, sc_elegant))
_cmp = M.compose
def compose(t):
    fr = _cmp(t)
    if T_IN <= t < T_SPLIT:                              # the card over Alena, then gliding to its place in the top half
        u = ease_io(prog(t, T_UP, T_RISE)); a_ = K.ease_out(prog(t, T_IN, 0.25))
        w = round(K.lerp(900, K.CWW, u)); h = round(w * K.CHH / K.CWW); cy = K.lerp(H + 120, K.CT + K.CHH / 2, u)
        f = fr.convert("RGBA"); S.frame_card(f, K.card_crop(KIT, 1.0), W / 2, cy, w, h, a_, 28); fr = f.convert("RGB")
    return fr
M.compose = compose

# ---------------------------------------------------------------- ending (Polina 2026-11-30): logo over a kitchen photo, or dark logo on white
END = os.environ.get("END", "photo")
_tv = K.PH["tv"]; END_TV = _tv.resize((round(_tv.width * H / _tv.height), H), Image.LANCZOS)
def end_photo(t):                                        # Polina 2026-12-01: kitchen with the villa around it, darkened, logo on top
    x = K.lerp((END_TV.width - W) * 0.76, (END_TV.width - W) * 0.82, ease_io(prog(t, V.LOGO_T - 0.6, 3.5)))
    return END_TV.resize((W, H), Image.LANCZOS, box=(x, 0, x + W, H)).convert("RGBA")
M.end_photo = end_photo
_cmp2 = M.compose
LOGO_DARK = V.END_LOGO.copy(); _a = LOGO_DARK.getchannel("A"); LOGO_DARK = Image.new("RGBA", LOGO_DARK.size, (28, 26, 23, 255)); LOGO_DARK.putalpha(_a)
WHITE = Image.new("RGB", (W, H), (250, 248, 244))
def compose_end(t):
    FB0 = V.LOGO_T - 0.45
    if t < FB0: return _cmp2(t)
    if END != "white":                                   # soft dissolve from the last card into the darkened kitchen photo
        k = ease_io(prog(t, FB0, 0.7))
        return _cmp2(t) if k >= 1 else Image.blend(_cmp2(FB0 - 0.001), _cmp2(max(t, V.VID_END)), k)
    fr = Image.blend(_cmp2(min(t, FB0 - 0.001)), WHITE, ease_io(prog(t, FB0, 0.45))).convert("RGBA")
    lk = K.ease_out(prog(t, V.LOGO_T, 1.0))
    if lk > 0:
        sc = 0.97 + 0.03 * K.ease_out(prog(t, V.LOGO_T, 1.4))
        lg = LOGO_DARK.resize((round(LOGO_DARK.width * sc), round(LOGO_DARK.height * sc)), Image.LANCZOS)
        put(fr, lg, (W - lg.width) // 2, (H - lg.height) // 2, lk)
    return fr.convert("RGB")
M.compose = compose_end

def preview(out, t1=8.0, t0=0.0):
    import shutil; from multiprocessing import Pool
    d = f"{TMP}/v6t_{VAR}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); K.extract()
    with Pool(os.cpu_count()) as p: p.map(_fr, [(d, i) for i in range(int(t0 * FPS), int(t1 * FPS))], chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(int(t0 * FPS)), "-i", d + "/%04d.jpg", "-ss", str(t0), "-i", A.SRC, "-map", "0:v", "-map", "1:a",
                    "-t", str(t1 - t0), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
def _fr(a):
    d, i = a
    if not A.GIRL: K.extract()
    M.compose(i / FPS).convert("RGB").save(f"{d}/{i:04d}.jpg", quality=92)

if __name__ == "__main__":
    if sys.argv[1] == "preview": preview(sys.argv[2], *map(float, sys.argv[3:5])) if len(sys.argv) > 3 else preview(sys.argv[2])
    elif sys.argv[1] == "full": K.run(sys.argv[2])
    else:
        K.extract()
        for tt in sys.argv[3].split(","): M.compose(float(tt)).convert("RGB").save(f"{sys.argv[2]}_{VAR}_{float(tt):05.2f}.jpg", quality=85)
