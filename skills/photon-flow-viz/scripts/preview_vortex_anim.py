# -*- coding: utf-8 -*-
"""
Animate the vortex so the swirl can be judged in motion, not just in a still.

A static frame cannot tell you whether the absorption reads as "being pulled in"
or as "a line that happens to curl". Motion is where that lives, and motion is
also where it breaks: if the spiral's phase and the arms' phase are not driven
by the same clock, the lane visibly detaches from the arm on some frames.

Outputs:
    _out/vortex_anim.gif     looping animation
    _out/vortex_sheet.png    8-up contact sheet of the loop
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

W, H = 760, 500
CX, CY = 380.0, 250.0
R = 92.0

# warm palette, closer to the reference stills
CORE = (1.00, 0.80, 0.52)
IN_COL = (1.00, 0.72, 0.40)
OUT_COL = (1.00, 0.90, 0.68)


def frame(phase, style="nebula"):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)
    rng = np.random.default_rng(11)

    lane_in = [(10.0, 70.0), (150.0, 110.0), (250.0, 190.0),
               (CX - R * 0.6, CY - R * 0.34)]
    lane_out = [(CX + R * 0.6, CY + R * 0.34), (600.0, 360.0),
                (700.0, 430.0), (740.0, 480.0)]

    V.node(buf, s, CX, CY, R, CORE, style=style, phase=phase, rng=rng,
           intensity=2.6)

    # lanes share the node's phase so arm and lane move as one body
    V.draw_absorbed(buf, s, lane_in, CX, CY, R, IN_COL, phase, rng,
                    strands=9, spread=18.0, amp=0.85, pulse=3,
                    pulse_amp=9.0, wind=0.62, tail_frac=0.46,
                    alpha_mul=1.0, snap_arms=3, snap_phase=phase,
                    r_hand_frac=1.0)
    V.draw_absorbed(buf, s, lane_out, CX, CY, R, OUT_COL, phase, rng,
                    strands=9, spread=18.0, amp=0.85, pulse=3,
                    pulse_amp=9.0, wind=0.62, tail_frac=0.46,
                    alpha_mul=1.0, snap_arms=3, snap_phase=phase,
                    r_hand_frac=1.0)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.020
    bg[..., 1] = 0.010
    bg[..., 2] = 0.014
    img = Image.fromarray(F.tonemap(light, gain=3.4, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def main():
    n = 24
    frames = []
    for i in range(n):
        ph = i / float(n)
        frames.append(frame(ph))
        print("frame %d/%d" % (i + 1, n), end="\r")
    print()

    gif = os.path.join(OUT, "vortex_anim.gif")
    frames[0].save(gif, save_all=True, append_images=frames[1:],
                   duration=70, loop=0, optimize=True)
    print("wrote", gif, os.path.getsize(gif) // 1024, "KB")

    # contact sheet: 8 evenly spaced frames
    picks = [frames[int(i * n / 8)] for i in range(8)]
    cols, rows = 4, 2
    pad = 8
    tw, th = W // 2, H // 2
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad,
                              rows * th + (rows + 1) * pad), (6, 8, 12))
    fd = ImageDraw.Draw(sheet)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 13)
    for i, im in enumerate(picks):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        fd.text((x + 6, y + 4), "t=%.2f" % (i / 8.0), font=fb, fill=(190, 215, 230))
    out = os.path.join(OUT, "vortex_sheet.png")
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
