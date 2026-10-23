# -*- coding: utf-8 -*-
"""
Two node physics, same scene, for side-by-side judging.

    python preview_compare.py            # stills + contact sheet
    python preview_compare.py --anim     # also writes looping gifs

Each style gets its own lane treatment, because they are not the same motion:

    nebula     lanes curve in along the arms and merge with them
    blackhole  lanes are stretched, Doppler-brightened, then cut at the ring

The point of the pair is to show that the seam between "line" and "node" is
gone in both -- the two just dissolve it differently.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import vortex as V

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 860, 700
CX, CY = 430.0, 350.0
R = 108.0

# ------------------------------------------------------------------ palette
NEB_CORE = (1.00, 0.78, 0.48)      # warm gold
NEB_IN = (1.00, 0.66, 0.34)
NEB_OUT = (1.00, 0.88, 0.62)

BH_CORE = (1.00, 0.62, 0.30)       # hotter, redder
BH_IN = (1.00, 0.52, 0.24)
BH_OUT = (0.86, 0.90, 1.00)        # the far side reads cool/blue


def three_lanes(cx, cy, r):
    """Three lanes arriving from different directions, plus two leaving."""
    return [
        # upper left, near horizontal
        ([(20.0, 150.0), (160.0, 175.0), (260.0, 260.0),
          (cx - r * 1.45, cy - r * 0.62)], "in"),
        # left, lower
        ([(10.0, 430.0), (150.0, 460.0), (250.0, 430.0),
          (cx - r * 1.45, cy + r * 0.30)], "in"),
        # top
        ([(cx - 40.0, 10.0), (cx - 20.0, 110.0), (cx + 30.0, 190.0),
          (cx + r * 0.20, cy - r * 1.45)], "in"),
        # lower right, leaving
        ([(cx + r * 1.42, cy + r * 0.45), (700.0, 470.0),
          (790.0, 520.0), (845.0, 600.0)], "out"),
        # right, leaving upward
        ([(cx + r * 1.42, cy - r * 0.20), (700.0, 250.0),
          (780.0, 170.0), (845.0, 90.0)], "out"),
    ]


def build(style, phase):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)
    rng = np.random.default_rng(5 if style == "nebula" else 17)

    if style == "nebula":
        V.node(buf, s, CX, CY, R, NEB_CORE, style="nebula",
               phase=phase, rng=rng, arms=3, intensity=2.6)
    else:
        V.node(buf, s, CX, CY, R, BH_CORE, style="blackhole",
               phase=phase, rng=rng, tilt=0.30, intensity=2.4)

    lanes = three_lanes(CX, CY, R)
    for P, kind in lanes:
        if style == "nebula":
            col = NEB_IN if kind == "in" else NEB_OUT
            V.draw_absorbed(buf, s, P, CX, CY, R, col, phase, rng,
                            strands=9, spread=19.0, amp=0.80, pulse=3,
                            pulse_amp=8.5, wind=0.62, tail_frac=0.46,
                            alpha_mul=1.0, snap_arms=3, snap_phase=phase,
                            r_hand_frac=1.02)
        else:
            col = BH_IN if kind == "in" else BH_OUT
            V.draw_infall(buf, s, P, CX, CY, R, col, phase, rng,
                          strands=9, spread=17.0, amp=0.80, pulse=3,
                          pulse_amp=8.5, alpha_mul=1.0)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.018
    bg[..., 1] = 0.009
    bg[..., 2] = 0.013
    img = Image.fromarray(F.tonemap(light, gain=3.2, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def label(img, title, sub):
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 17)
    fs = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 12)
    d.text((20, 16), title, font=fb, fill=(225, 238, 250))
    d.text((20, 40), sub, font=fs, fill=(120, 148, 166))
    return img


def main():
    want_anim = "--anim" in sys.argv

    # ---------------- stills
    stills = {}
    for style in ("nebula", "blackhole"):
        im = build(style, 0.0)
        stills[style] = im
        p = os.path.join(OUT, "compare_%s.png" % style)
        im.save(p)
        print("wrote", p)

    # ---------------- two-up sheet
    pad = 12
    sheet = Image.new("RGB", (2 * W + 3 * pad, H + 2 * pad), (7, 9, 13))
    lab = [
        ("NEBULA — lanes merge into the arms",
         "traffic joins the spiral, same curve as the stars"),
        ("BLACK HOLE — lanes torn at the horizon",
         "stretched, Doppler-beamed, cut at the photon ring"),
    ]
    for i, style in enumerate(("nebula", "blackhole")):
        panel = label(stills[style].copy(), *lab[i])
        sheet.paste(panel, (pad + i * (W + pad), pad))
    out = os.path.join(OUT, "compare_vortex_vs_horizon.png")
    sheet.save(out)
    print("wrote", out, sheet.size)

    # ---------------- animation
    if want_anim:
        n = 24
        for style in ("nebula", "blackhole"):
            frames = []
            for i in range(n):
                frames.append(build(style, i / float(n)))
                print("  %s frame %d/%d" % (style, i + 1, n), end="\r")
            print()
            gif = os.path.join(OUT, "anim_%s.gif" % style)
            frames[0].save(gif, save_all=True, append_images=frames[1:],
                           duration=80, loop=0, optimize=True)
            print("wrote", gif, os.path.getsize(gif) // 1024, "KB")

            picks = [frames[int(i * n / 8)] for i in range(8)]
            cols, rows = 4, 2
            tw, th = W // 2, H // 2
            sh = Image.new("RGB", (cols * tw + (cols + 1) * pad,
                                   rows * th + (rows + 1) * pad), (7, 9, 13))
            for k, im in enumerate(picks):
                r_, c_ = divmod(k, cols)
                sh.paste(im.resize((tw, th), Image.LANCZOS),
                         (pad + c_ * (tw + pad), pad + r_ * (th + pad)))
            sp = os.path.join(OUT, "sheet_%s.png" % style)
            sh.save(sp)
            print("wrote", sp)


if __name__ == "__main__":
    main()
