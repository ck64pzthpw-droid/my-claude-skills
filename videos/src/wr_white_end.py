"""White ending for finished Reels (Polina 2026-11-30): the last frame fades to a light ground with the dark logo.
usage: python wr_white_end.py 1|2 out.mp4   (1 = «120 días» v13.2, 2 = «Domótica» v7.8)"""
import sys, shutil
import numpy as np
from PIL import Image
from wr15_luban import W, H
from wr_style import put, prog, ease_io, ease_out

WHITE = Image.new("RGB", (W, H), (250, 248, 244))
def dark(logo):
    a = logo.getchannel("A"); d = Image.new("RGBA", logo.size, (28, 26, 23, 255)); d.putalpha(a); return d
def photo_end(path, cx=0.5):
    im = Image.open(path).convert("RGB"); im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
    def f(t, t0):
        z = 1.0 + 0.04 * prog(t, t0, 3.5); w, h = W / z * (H / H), H / z
        x = (im.width - W) * cx + (W - w) / 2; y = (H - h) / 2
        return Image.blend(im.resize((W, H), Image.LANCZOS, box=(x, y, x + w, y + h)), Image.new("RGB", (W, H), (29, 27, 26)), 0.58)
    return f
def install_photo(mod, attr, V, photo):
    """last frame dissolves into a darkened photo, white logo on top (the original ending, on a picture)"""
    base = getattr(mod, attr)
    def compose(t):
        FB0 = V.LOGO_T - 0.45
        if t < FB0: return base(t)
        fr = Image.blend(base(FB0 - 0.001).convert("RGB"), photo(t, FB0), ease_io(prog(t, FB0, 0.6))).convert("RGBA")
        lk = ease_out(prog(t, V.LOGO_T, 1.0))
        if lk > 0:
            sc = 0.97 + 0.03 * ease_out(prog(t, V.LOGO_T, 1.4))
            lg = V.END_LOGO.resize((round(V.END_LOGO.width * sc), round(V.END_LOGO.height * sc)), Image.LANCZOS)
            put(fr, lg, (W - lg.width) // 2, (H - lg.height) // 2, lk)
        fo = ease_io(prog(t, V.TOTAL - 0.7, 0.6))
        if fo > 0: fr = Image.blend(fr.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), fo).convert("RGBA")
        return fr.convert("RGB")
    setattr(mod, attr, compose)
def install(mod, attr, V):
    base = getattr(mod, attr); lg0 = dark(V.END_LOGO)
    def compose(t):
        FB0 = V.LOGO_T - 0.45
        if t < FB0: return base(t)
        fr = Image.blend(base(FB0 - 0.001).convert("RGB"), WHITE, ease_io(prog(t, FB0, 0.45))).convert("RGBA")
        lk = ease_out(prog(t, V.LOGO_T, 1.0))
        if lk > 0:
            sc = 0.97 + 0.03 * ease_out(prog(t, V.LOGO_T, 1.4))
            lg = lg0.resize((round(lg0.width * sc), round(lg0.height * sc)), Image.LANCZOS)
            put(fr, lg, (W - lg.width) // 2, (H - lg.height) // 2, lk)
        return fr.convert("RGB")
    setattr(mod, attr, compose)

if __name__ == "__main__":
    which, out = sys.argv[1], sys.argv[2]
    if which == "1":
        import wr_video1v13 as P
        if "--photo" in sys.argv: P.V.CTA_T = P.M.CTA_T = 1e6   # original darkened-house ending, no «Escríbenos» button (Polina 2026-12-01)
        else: install(P.M, "compose", P.V)
        shutil.rmtree(P.TMP + "/v13o", ignore_errors=True)
    else:
        import wr_video2v7 as P
        _y = np.arange(H, dtype=np.float32); _u = np.clip((_y - 1030) / 330, 0, 1)
        P.BAND = P._g(0.55 * (1 - _u * _u * (3 - 2 * _u)) * (_y >= 940))      # soft shade under the seam, like «Cocina» v9
        install_photo(P.V, "compose", P.V, photo_end(P.RP + "p11.png", 0.5)) if "--photo" in sys.argv else install(P.V, "compose", P.V)
        shutil.rmtree(P.V.TMP + "/v2o", ignore_errors=True)
    sys.argv = [x for x in sys.argv if x != "--photo"]
    if len(sys.argv) > 3:
        (P.M.extract() if which == "1" else P.Q.extract())
        f = (lambda t: P.M.compose(P.src_t(t))) if which == "1" else P.V.compose
        for tt in sys.argv[3].split(","): f(float(tt)).convert("RGB").save(f"{out}_{float(tt):05.2f}.jpg", quality=85)
    else:
        (P.run if which == "1" else P.Q.run)(out)
