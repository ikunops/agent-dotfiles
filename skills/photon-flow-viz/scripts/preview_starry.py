# -*- coding: utf-8 -*-
"""
Scene built from star arms: a galaxy as a long exposure.

Composition follows the reference:
  · several arm bundles entering off-frame, packed like a fibre bundle
  · a dense warm bulge, no disc edge
  · stars of mixed temperature, mixed size, unevenly clustered
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import starry_arms as ST

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 960, 760
CX, CY = 480.0, 380.0
CORE_R = 150.0


def make_arms():
    arms = []

    # bundle A: five streams from upper-left
    for k in range(5):
        arms.append(ST.StarArm(
            th0=math.radians(184 + k * 7),
            pitch=0.62 + k * 0.035,
            r_start=880.0, r_end=16.0,
            width=30.0 - k * 3.2,
            phase_offset=k * 0.06,
            stars=6800 - k * 320,
            warm_bias=0.35,
            knot_count=6 + k,
        ))

    # bundle B: five streams from lower-right
    for k in range(5):
        arms.append(ST.StarArm(
            th0=math.radians(6 + k * 7),
            pitch=0.66 + k * 0.030,
            r_start=900.0, r_end=16.0,
            width=28.0 - k * 3.0,
            phase_offset=0.5 + k * 0.06,
            stars=6400 - k * 300,
            warm_bias=0.45,
            knot_count=7 + k,
        ))

    # grand arms filling the rest of the disc
    for k, deg in enumerate((92, 172, 268, 348)):
        arms.append(ST.StarArm(
            th0=math.radians(deg),
            pitch=0.52 + 0.03 * k,
            r_start=800.0, r_end=18.0,
            width=17.0,
            phase_offset=0.2 + 0.25 * k,
            stars=4200,
            warm_bias=0.20,
            knot_count=5 + k,
        ))

    return arms


def render(arms, phase, gain=1.05, brightness=0.40, underlay=0.34):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)
    rng = np.random.default_rng(23)   # same seed every frame: stars are fixed

    ST.draw_core(buf, s, CX, CY, CORE_R, phase, intensity=0.95, rng=rng)

    for i, a in enumerate(arms):
        ST.draw_star_arm(buf, s, a, phase, cx=CX, cy=CY,
                         rng=np.random.default_rng(100 + i),  # fixed per arm
                         underlay=underlay, size_scale=1.0,
                         brightness=brightness, halo_frac=0.05)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.014
    bg[..., 1] = 0.008
    bg[..., 2] = 0.011
    img = Image.fromarray(F.tonemap(light, gain=gain, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def stats(im):
    a = np.asarray(im).astype(float)
    return a.mean(), [(a.max(2) > t).mean() * 100 for t in (40, 80, 140, 200)]


def main():
    want_anim = "--anim" in sys.argv
    arms = make_arms()

    n = 24 if want_anim else 1
    frames = [render(arms, i / float(n)) for i in range(n)]

    m, p = stats(frames[0])
    print("mean %.2f   >40 %.1f%%  >80 %.1f%%  >140 %.1f%%  >200 %.1f%%"
          % (m, p[0], p[1], p[2], p[3]))
    print("reference: 17.28   13.5 / 9.0 / 6.1 / 4.6")

    out = os.path.join(OUT, "star_still.png")
    frames[0].save(out)
    print("wrote", out)

    if want_anim:
        small = [f.resize((int(f.width * 0.62), int(f.height * 0.62)),
                          Image.LANCZOS).quantize(colors=200,
                                                  method=Image.MEDIANCUT)
                 for f in frames]
        gif = os.path.join(OUT, "star.gif")
        small[0].save(gif, save_all=True, append_images=small[1:],
                      duration=80, loop=0, optimize=True, disposal=2)
        print("wrote", gif, os.path.getsize(gif) // 1024, "KB")

        picks = [frames[int(i * n / 6)] for i in range(6)]
        tw, th = W // 2, H // 2
        pad = 8
        sheet = Image.new("RGB", (3 * tw + 4 * pad, 2 * th + 3 * pad), (7, 9, 13))
        for k, im in enumerate(picks):
            r_, c_ = divmod(k, 3)
            sheet.paste(im.resize((tw, th), Image.LANCZOS),
                        (pad + c_ * (tw + pad), pad + r_ * (th + pad)))
        sp = os.path.join(OUT, "star_sheet.png")
        sheet.save(sp)
        print("wrote", sp)


if __name__ == "__main__":
    main()
