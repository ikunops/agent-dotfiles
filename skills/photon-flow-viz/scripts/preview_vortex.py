# -*- coding: utf-8 -*-
"""
Preview: two ways of making lanes belong to the node.

Renders the same tiny scene twice -- one incoming lane, one outgoing lane --
once with a nebula core and once with a black hole, and crops tight so the
lane/node junction is what you actually see.

    python preview_vortex.py
"""
import math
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

W, H = 900, 560
CX, CY = 450.0, 280.0
R = 96.0


def build(style, phase):
    s = 2.0
    Wp, Hp = int(W * s), int(H * s)
    buf = np.zeros((Hp, Wp, 3), np.float32)
    rng = np.random.default_rng(11)

    core_col = (0.55, 0.80, 1.00)
    in_col = (0.42, 0.78, 1.00)
    out_col = (0.42, 1.00, 0.78)

    # two lanes arriving from opposite sides, both ending at the core
    lane_in = [(20.0, 90.0), (180.0, 130.0), (300.0, 210.0), (CX - R * 0.55, CY - R * 0.30)]
    lane_out = [(CX + R * 0.55, CY + R * 0.30), (700.0, 400.0), (820.0, 470.0), (880.0, 520.0)]

    # the node first, so lanes can be drawn on top and read as entering it
    V.node(buf, s, CX, CY, R, core_col, style=style, phase=phase, rng=rng, intensity=2.4)

    # lanes that spiral into the same swirl
    V.draw_absorbed(buf, s, lane_in, CX, CY, R, in_col, phase, rng,
                    strands=9, spread=18.0, amp=0.85, pulse=3,
                    pulse_amp=9.0, wind=0.62, tail_frac=0.42)
    V.draw_absorbed(buf, s, lane_out, CX, CY, R, out_col, phase + 0.5, rng,
                    strands=9, spread=18.0, amp=0.85, pulse=3,
                    pulse_amp=9.0, wind=0.62, tail_frac=0.42)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros((Hp, Wp, 3), np.float32)
    bg[..., 2] = 0.016
    img = Image.fromarray(F.tonemap(light, gain=3.4, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def label(img, text, sub=""):
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 15)
    fs = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 12)
    d.text((16, 12), text, font=fb, fill=(205, 230, 245))
    if sub:
        d.text((16, 33), sub, font=fs, fill=(110, 140, 158))
    return img


def main():
    panels = []
    for style, name, sub in [
        ("nebula", "NEBULA CORE", "lanes spiral in and ride the arms"),
        ("blackhole", "EVENT HORIZON", "lanes stretched, beamed, then swallowed"),
    ]:
        for ph, tag in [(0.0, "t=0"), (0.35, "t=0.35")]:
            im = build(style, ph)
            panels.append(label(im, "%s  %s" % (name, tag), sub))

    cols, rows = 2, 2
    pad = 10
    sh = Image.new("RGB", (cols * W + (cols + 1) * pad,
                           rows * H + (rows + 1) * pad), (6, 8, 12))
    for i, p in enumerate(panels):
        r, c = divmod(i, cols)
        sh.paste(p, (pad + c * (W + pad), pad + r * (H + pad)))

    out = os.path.join(OUT, "vortex-preview.png")
    sh.save(out)
    print("wrote", out, sh.size)


if __name__ == "__main__":
    main()
