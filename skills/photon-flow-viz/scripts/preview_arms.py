# -*- coding: utf-8 -*-
"""
Rebuild the scene the way the reference is actually built: as arms.

There is no node in this file. There is no lane table either. A "connection"
is just an arm whose outer end happens to leave the frame, which is
indistinguishable from a lane arriving -- and that indistinguishability is the
entire point.

Composition rules taken from the reference:
  · arms enter from off-frame, so none of them "starts" on screen
  · several arms share a similar angle, packed side by side like a fibre
    bundle, which is what makes the flow in/out readable
  · pitch tightens with radius, so the picture spirals rather than sweeps
  · the core has no edge -- brightness just falls off
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import spiral_arms as SA

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 960, 760
CX, CY = 480.0, 380.0
CORE_R = 140.0          # not a boundary, only the scale of the core glow


def make_arms():
    """Two bundles of streams plus two grand arms.

    Angles are chosen so the bundles read as "traffic coming in from upper-left
    and lower-right", while the grand arms fill the rest of the disc. Every
    entry is an Arm -- they are all the same kind of object.
    """
    arms = []

    # --- bundle A: three streams entering from the upper left --------------
    for k in range(5):
        arms.append(SA.Arm(
            th0=math.radians(184 + k * 7),
            pitch=0.62 + k * 0.04,
            r_start=900.0, r_end=18.0,
            width=26.0 - k * 3.5,
            color_lit=(1.00, 0.88, 0.66),
            color_in=(1.00, 0.76, 0.42),
            phase_offset=k * 0.05,
        ))

    # --- bundle B: three streams entering from the lower right ------------
    for k in range(5):
        arms.append(SA.Arm(
            th0=math.radians(6 + k * 7),
            pitch=0.66 + k * 0.03,
            r_start=920.0, r_end=18.0,
            width=24.0 - k * 3.0,
            color_lit=(1.00, 0.90, 0.72),
            color_in=(1.00, 0.80, 0.48),
            phase_offset=0.5 + k * 0.05,
        ))

    # --- grand arms: thinner, fill the rest of the disc --------------------
    for k, deg in enumerate((92, 172, 268, 348)):
        arms.append(SA.Arm(
            th0=math.radians(deg),
            pitch=0.52,
            r_start=820.0, r_end=20.0,
            width=13.0,
            color_lit=(0.86, 0.72, 0.55),
            color_in=(1.00, 0.82, 0.52),
            phase_offset=0.2 + 0.3 * k,
        ))

    return arms


def render(arms, phase, gain=2.9, amp=0.95, core_i=0.85):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)

    SA.draw_core(buf, s, CX, CY, CORE_R, phase,
                 color=(1.00, 0.88, 0.66), intensity=core_i)

    for a in arms:
        SA.draw_arm(buf, s, a, phase, cx=CX, cy=CY, amp=amp,
                    filaments=3, grain=0.0)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.014
    bg[..., 1] = 0.008
    bg[..., 2] = 0.010
    img = Image.fromarray(F.tonemap(light, gain=gain, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def stats(im):
    a = np.asarray(im).astype(float)
    return a.mean(), [(a.max(2) > t).mean() * 100 for t in (40, 80, 140, 200)]


def main():
    want_anim = "--anim" in sys.argv
    arms = make_arms()

    frames = []
    n = 24 if want_anim else 1
    for i in range(n):
        frames.append(render(arms, i / float(n)))

    m, p = stats(frames[0])
    print("mean %.2f   >40 %.1f%%  >80 %.1f%%  >140 %.1f%%  >200 %.1f%%"
          % (m, p[0], p[1], p[2], p[3]))
    print("reference: 17.28   13.5 / 9.0 / 6.1 / 4.6")

    out = os.path.join(OUT, "arms_still.png")
    frames[0].save(out)
    print("wrote", out)

    if want_anim:
        small = [f.resize((int(f.width * 0.62), int(f.height * 0.62)),
                          Image.LANCZOS).quantize(colors=160,
                                                  method=Image.MEDIANCUT)
                 for f in frames]
        gif = os.path.join(OUT, "arms.gif")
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
        sp = os.path.join(OUT, "arms_sheet.png")
        sheet.save(sp)
        print("wrote", sp)


if __name__ == "__main__":
    main()
