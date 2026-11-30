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
V.SCENES[:3] = [(0.0, 6.3, K.sc_alena)]
_g = A.girl_frame
LOGO = V.END_LOGO.resize((520, round(520 * V.END_LOGO.height / V.END_LOGO.width)), Image.LANCZOS)
def girl_frame(t, split):
    g, y0 = _g(t, split)
    if split > 0.01 or not (2.6 < t < 4.6): return g, y0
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
