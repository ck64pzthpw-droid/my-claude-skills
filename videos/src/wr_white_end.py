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
        install(P.M, "compose", P.V); shutil.rmtree(P.TMP + "/v13o", ignore_errors=True)
    else:
        import wr_video2v7 as P
        _y = np.arange(H, dtype=np.float32); _u = np.clip((_y - 1030) / 330, 0, 1)
        P.BAND = P._g(0.55 * (1 - _u * _u * (3 - 2 * _u)) * (_y >= 940))      # soft shade under the seam, like «Cocina» v9
        install(P.V, "compose", P.V); shutil.rmtree(P.V.TMP + "/v2o", ignore_errors=True)
    if len(sys.argv) > 3:
        (P.M.extract() if which == "1" else P.Q.extract())
        f = (lambda t: P.M.compose(P.src_t(t))) if which == "1" else P.V.compose
        for tt in sys.argv[3].split(","): f(float(tt)).convert("RGB").save(f"{out}_{float(tt):05.2f}.jpg", quality=85)
    else:
        (P.run if which == "1" else P.Q.run)(out)
