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
i = A.EDGE.index((6.25, 0)); A.EDGE[i:i + 2] = [(6.55, 0), (6.57, 2)]   # 6 s: she dissolves into the dark ground, then the switch is invisible
T_OUT = 5.95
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
    if not (2.6 < t < 4.6): return g, y0
    if VAR == "fade":
        k = ease_io(prog(t, CUT, 0.7))
        if 0 < k < 1:
            a, _ = _g(CUT - 1 / FPS, split); g = Image.blend(a.convert("RGB"), g.convert("RGB"), k).convert("RGBA")
        return g, y0
    k = ease_io(prog(t, 2.85, 0.55)) if t < CUT else 1 - ease_io(prog(t, 3.85, 0.6))
    if k > 0:
        g = g.convert("RGB").filter(ImageFilter.GaussianBlur(28 * k)); g = ImageEnhance.Brightness(g).enhance(1 - 0.62 * k).convert("RGBA")
        lk = ease_io(prog(t, 3.0, 0.4)) * (1 - ease_io(prog(t, 3.9, 0.4)))
        if lk > 0: put(g, LOGO, W / 2, 760, lk, "mm")
    return g, y0
A.girl_frame = girl_frame

_ds, _se = M.L.draw_subs, M.screen_edge
def draw_subs(layer, t):                                 # subtitles glide down to the cover position instead of jumping at 6.57
    if 6.0 <= t <= 7.0:
        M.screen_edge = lambda tt: H * ease_io(prog(tt, 6.15, 0.75))
        try: return _ds(layer, t)
        finally: M.screen_edge = _se
    return _ds(layer, t)
M.L.draw_subs = draw_subs
_sc = K.sc_elegant
def sc_elegant(t):                                       # first kitchen fades in softly, slight settle
    fr = V.GROUND.copy(); k = ease_io(prog(t, 6.6, 0.6))
    K.xcard(fr, t, [(6.3, "light"), (K.T("vas") - 0.25, "wide")])
    return Image.blend(V.GROUND.convert("RGBA"), fr.convert("RGBA"), k) if k < 1 else fr
V.SCENES[:] = [(a, b, sc_elegant if f is K.sc_elegant else f) for a, b, f in V.SCENES]

def preview(out, t1=8.0):
    import shutil; from multiprocessing import Pool
    d = f"{TMP}/v6t_{VAR}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); K.extract()
    with Pool(os.cpu_count()) as p: p.map(_fr, [(d, i) for i in range(int(t1 * FPS))], chunksize=4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", d + "/%04d.jpg", "-i", A.SRC, "-map", "0:v", "-map", "1:a",
                    "-t", str(t1), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
def _fr(a):
    d, i = a
    if not A.GIRL: K.extract()
    M.compose(i / FPS).convert("RGB").save(f"{d}/{i:04d}.jpg", quality=92)

if __name__ == "__main__":
    if sys.argv[1] == "preview": preview(sys.argv[2])
    elif sys.argv[1] == "full": K.run(sys.argv[2])
    else:
        K.extract()
        for tt in sys.argv[3].split(","): M.compose(float(tt)).convert("RGB").save(f"{sys.argv[2]}_{VAR}_{float(tt):05.2f}.jpg", quality=85)
