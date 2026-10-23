# -*- coding: utf-8 -*-
"""
Test: continuous nebula + seamless lane handover.

Renders three variations of the same 5-lane layout so the two fixes can be
judged independently and together:

    A  old dots + old handover        (the version that looked fake / bent)
    B  continuous field + old handover
    C  continuous field + exact handover   <- the one we want
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import vortex as V
import nebula_smooth as NS
import lane_join as LJ

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 820, 680
CX, CY = 410.0, 340.0
R = 104.0

CORE = (1.00, 0.80, 0.50)
IN_C = (1.00, 0.70, 0.38)
OUT_C = (1.00, 0.90, 0.66)


def lanes():
    cx, cy, r = CX, CY, R
    return [
        ([(16.0, 120.0), (150.0, 150.0), (246.0, 236.0),
          (cx - r * 1.5, cy - r * 0.66)], "in"),
        ([(10.0, 470.0), (140.0, 500.0), (250.0, 452.0),
          (cx - r * 1.5, cy + r * 0.26)], "in"),
        ([(cx - 30.0, 8.0), (cx - 10.0, 96.0), (cx + 34.0, 176.0),
          (cx + r * 0.16, cy - r * 1.5)], "in"),
        ([(cx + r * 1.5, cy + r * 0.40), (660.0, 466.0),
          (748.0, 520.0), (806.0, 596.0)], "out"),
        ([(cx + r * 1.5, cy - r * 0.24), (660.0, 236.0),
          (742.0, 158.0), (806.0, 76.0)], "out"),
    ]


def build(variant, phase):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)
    rng = np.random.default_rng(5)

    if variant == "A":
        V.node(buf, s, CX, CY, R, CORE, style="nebula", phase=phase,
               rng=rng, arms=3, intensity=2.4)
    else:
        NS.nebula_field(buf, s, CX, CY, R, CORE, phase=phase, rng=rng,
                        arms=2, intensity=2.2, striations=3, dust=True)

    for P, kind in lanes():
        col = IN_C if kind == "in" else OUT_C
        if variant == "A":
            V.draw_absorbed(buf, s, P, CX, CY, R, col, phase, rng,
                            strands=9, spread=19.0, amp=0.80, pulse=3,
                            pulse_amp=8.5, wind=0.62, tail_frac=0.46,
                            alpha_mul=1.0, snap_arms=3, snap_phase=phase,
                            r_hand_frac=1.02)
        elif variant == "B":
            V.draw_absorbed(buf, s, P, CX, CY, R, col, phase, rng,
                            strands=9, spread=19.0, amp=0.80, pulse=3,
                            pulse_amp=8.5, wind=0.62, tail_frac=0.40,
                            alpha_mul=1.0, snap_arms=2, snap_phase=phase,
                            r_hand_frac=1.0)
        else:
            LJ.draw_lane_into_vortex(buf, s, P, CX, CY, R, col, phase, rng,
                                     strands=9, spread=17.0, amp=0.80,
                                     pulse=3, pulse_amp=8.5,
                                     arms=2, arm_phase=phase,
                                     sub_turns=1.25)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.016
    bg[..., 1] = 0.008
    bg[..., 2] = 0.012
    img = Image.fromarray(F.tonemap(light, gain=3.1, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def main():
    caps = {
        "A": ("A  dots + blended handover", "the kink and the grain"),
        "B": ("B  continuous field + blended handover", "gas looks right, junction still bends"),
        "C": ("C  continuous field + exact handover", "what we want: no seam, no grain"),
    }
    imgs = []
    for v in ("A", "B", "C"):
        im = build(v, 0.0)
        p = os.path.join(OUT, "join_%s.png" % v)
        im.save(p)
        print("wrote", p)
        imgs.append((v, im))

    pad = 10
    fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 15)
    fs = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 11)
    lh = 42
    sheet = Image.new("RGB", (3 * W + 4 * pad, H + 2 * pad + lh), (7, 9, 13))
    d = ImageDraw.Draw(sheet)
    for i, (v, im) in enumerate(imgs):
        x = pad + i * (W + pad)
        d.text((x, pad + 4), caps[v][0], font=fb, fill=(215, 232, 245))
        d.text((x, pad + 23), caps[v][1], font=fs, fill=(112, 142, 160))
        sheet.paste(im, (x, pad + lh))
    out = os.path.join(OUT, "join_compare.png")
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
