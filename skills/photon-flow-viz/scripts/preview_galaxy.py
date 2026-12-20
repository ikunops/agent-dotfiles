# -*- coding: utf-8 -*-
"""
Composite the galaxy layers and compare against the reference's measurements.

Layer order matters, and so does which layers get bloomed:

    gas + dust + nucleus  ->  full bloom        (these SHOULD glow)
    stars                 ->  tight bloom only  (these must stay sharp)

Putting the stars through the wide bloom is what made the earlier version look
out of focus. Bright points smeared by a 17px gaussian stop being points.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import galaxy as G

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 980, 780
CX, CY = 490.0, 390.0
R = 300.0          # disc scale radius
TILT_COS = 0.58    # ~55 deg inclination: an ellipse, not a circle
TILT_DEG = -22.0   # position angle of the major axis
CORE_OFF = (0.0, -14.0)
REACH = 1.85


def render(phase, gain=1.48, gas_i=1.55, star_count=34000, seed=5):
    s = 2.0
    Wp, Hp = int(W * s), int(H * s)

    # ---- layer A: gas + dust + nucleus, bloomed wide ---------------------
    a = np.zeros((Hp, Wp, 3), np.float32)
    G.gas_layer(a, s, CX, CY, R, phase, arms=2, reach=REACH,
                intensity=gas_i, seed=seed,
                tilt_cos=TILT_COS, tilt_deg=TILT_DEG, core_off=CORE_OFF)
    G.dust_layer(a, s, CX, CY, R, phase, strength=1.05, seed=seed,
                 tilt_cos=TILT_COS, tilt_deg=TILT_DEG, core_off=CORE_OFF)
    G.nucleus_layer(a, s, CX, CY, R, phase, intensity=0.55, seed=seed,
                    tilt_cos=TILT_COS, tilt_deg=TILT_DEG, core_off=CORE_OFF)

    lightA = F.bloom(a, s, scales=(1.5, 4.5, 11.0), weights=(0.62, 0.22, 0.07))

    # ---- layer B: stars, bloomed tight ----------------------------------
    b = np.zeros((Hp, Wp, 3), np.float32)
    G.star_layer(b, s, CX, CY, R, phase, count=star_count,
                 seed=seed + 500, reach=REACH, sharp=True,
                 tilt_cos=TILT_COS, tilt_deg=TILT_DEG)
    lightB = F.bloom(b, s, scales=(0.9, 2.2), weights=(0.75, 0.22))

    light = lightA * 1.0 + lightB * 1.0

    bg = np.zeros((Hp, Wp, 3), np.float32)
    bg[..., 0] = 0.008
    bg[..., 1] = 0.012
    bg[..., 2] = 0.020          # faintly blue ambient

    img = Image.fromarray(F.tonemap(light, gain=gain, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def stats(im, tag=""):
    a = np.asarray(im).astype(float)
    h, w, _ = a.shape
    cy, cx = h // 2, w // 2
    core = a[cy - 40:cy + 40, cx - 40:cx + 40]
    outer = a[10:110, 10:110]
    over = (core.max(2) > 245).mean() * 100
    print("%-8s mean %6.1f   RGB %5.1f/%5.1f/%5.1f   core %s   outer %s   clipped %.1f%%"
          % (tag, a.mean(),
             a[..., 0].mean(), a[..., 1].mean(), a[..., 2].mean(),
             "/".join("%.0f" % v for v in core.reshape(-1, 3).mean(0)),
             "/".join("%.0f" % v for v in outer.reshape(-1, 3).mean(0)),
             over))
    return a


def main():
    want_anim = "--anim" in sys.argv
    n = 20 if want_anim else 1

    frames = []
    for i in range(n):
        im = render(i / float(n))
        frames.append(im)
        if i == 0:
            print("reference: mean 119.4   RGB  98.7/119.2/140.3   core 241/237/228   outer 69/121/154")
            stats(im, "mine")

    out = os.path.join(OUT, "galaxy_still.png")
    frames[0].save(out)
    print("wrote", out)

    if want_anim:
        small = [f.resize((int(f.width * 0.60), int(f.height * 0.60)),
                          Image.LANCZOS) for f in frames]
        gif = os.path.join(OUT, "galaxy.gif")
        small[0].save(gif, save_all=True, append_images=small[1:],
                      duration=90, loop=0, optimize=True)
        print("wrote", gif, os.path.getsize(gif) // 1024, "KB")


if __name__ == "__main__":
    main()
