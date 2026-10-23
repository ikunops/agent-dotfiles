# -*- coding: utf-8 -*-
"""
Final comparison: lane dissolution + a nebula that fills its frame.

Changes over the previous pass, all driven by "the reference looks evenly lit
but obviously rotating":

  · arms extend past the node radius (they leave the frame instead of ending
    in a circle), which is what makes the object feel like part of a larger
    structure rather than a badge
  · brightness is much flatter across the arm: the falloff exponent drops from
    0.85 to 0.35, so the outer arm is nearly as bright as the inner. In the
    reference you cannot point at "the bright part" -- it is uniformly luminous
  · rotation is carried by a slow travelling density wave, not by moving
    individual specks. The wave has a long wavelength so it reads as "the
    galaxy is turning", not "things are flickering"
  · lanes now dissolve instead of terminating
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import lane_to_arm as LA

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 900, 720
CX, CY = 450.0, 360.0
R = 118.0

CORE = (1.00, 0.82, 0.56)
IN_C = (1.00, 0.74, 0.42)
OUT_C = (1.00, 0.92, 0.70)


def arm_field(buf, s, cx, cy, R, col, phase, arms=2, intensity=1.0,
              reach=1.75, tilt=1.0):
    """Continuous arms that leave the frame, flatly lit, slowly rotating."""
    Hh, Ww = buf.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    px = xx / s - cx
    py = (yy / s - cy) / tilt
    rr = np.hypot(px, py)
    th = np.arctan2(py, px)

    # spiral coordinate: phi = theta - k ln(r)
    k = 0.92 * 2.0 * math.pi
    with np.errstate(divide="ignore", invalid="ignore"):
        phi = th - k * np.log(np.maximum(rr, 1e-3) / (R * 0.06))

    # base disc glow
    disc = np.exp(-(rr / (R * 0.50)) ** 2.4) * 0.014 * intensity

    acc = np.zeros((Hh, Ww), np.float32) + disc.astype(np.float32)

    # four arms: two grand-design plus two thinner interleaved ones, each
    # with slightly different pitch so they never run parallel for long
    specs = [(0.00, 1.00, 0.30, 0.92),
             (math.pi, 1.00, 0.30, 0.92),
             (math.pi * 0.5, 0.52, 0.20, 1.06),
             (math.pi * 1.5, 0.52, 0.20, 1.06)]
    for idx, (off, wgt, width, pitch) in enumerate(specs):
        base_th = off + phase * 0.55
        ph2 = th - pitch * 2.0 * math.pi * np.log(np.maximum(rr, 1e-3) / (R * 0.06))
        dphi = np.arctan2(np.sin(ph2 - base_th), np.cos(ph2 - base_th))

        arm = np.exp(-(dphi / width) ** 2)

        # flat luminosity: barely falls off with radius (this is the big one)
        radial = np.exp(-(rr / (R * reach)) ** 2.6) * 0.99 + 0.01
        radial = np.clip(radial, 0.0, 1.0)

        # travelling density wave: long wavelength so it reads as rotation
        wave = 0.74 + 0.26 * np.sin(ph2 * 0.9 + phase * 6.28 + idx * 1.7)

        acc += (arm * radial * wave * 0.40 * wgt * intensity).astype(np.float32)

    # core
    nucleus = np.exp(-(rr / (R * 0.060)) ** 2.4) * 1.55
    bulge = np.exp(-(rr / (R * 0.20)) ** 1.4) * 0.60
    halo = np.exp(-(rr / (R * 0.45)) ** 1.0) * 0.20
    glow = 0.90 + 0.10 * math.sin(phase * 6.28)
    acc += ((nucleus + bulge + halo) * glow * intensity).astype(np.float32)

    for c in range(3):
        buf[..., c] += acc * col[c]


def lanes():
    cx, cy, r = CX, CY, R
    return [
        ([(10.0, 110.0), (150.0, 140.0), (250.0, 230.0),
          (cx - r * 1.55, cy - r * 0.70)], "in"),
        ([(8.0, 500.0), (140.0, 530.0), (250.0, 470.0),
          (cx - r * 1.55, cy + r * 0.28)], "in"),
        ([(cx - 20.0, 6.0), (cx, 90.0), (cx + 36.0, 170.0),
          (cx + r * 0.18, cy - r * 1.55)], "in"),
        ([(cx + r * 1.55, cy + r * 0.42), (700.0, 500.0),
          (790.0, 556.0), (890.0, 640.0)], "out"),
        ([(cx + r * 1.55, cy - r * 0.26), (700.0, 250.0),
          (790.0, 168.0), (890.0, 80.0)], "out"),
    ]


def build(phase):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)
    rng = np.random.default_rng(5)

    arm_field(buf, s, CX, CY, R, CORE, phase, arms=2, intensity=2.0)

    for P, kind in lanes():
        col = IN_C if kind == "in" else OUT_C
        LA.draw_dissolving_lane(buf, s, P, CX, CY, R, col, phase, rng,
                                strands=11, spread=16.0, amp=0.72,
                                pulse=2, pulse_amp=5.5,
                                arms=2, arm_phase=phase, sub_turns=1.30)

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.015
    bg[..., 1] = 0.008
    bg[..., 2] = 0.011
    img = Image.fromarray(F.tonemap(light, gain=2.2, bg=bg), "RGB")
    return img.resize((W, H), Image.LANCZOS)


def main():
    n = 24 if "--anim" in sys.argv else 1
    frames = [build(i / float(n)) for i in range(n)]
    print("rendered", len(frames))

    frames[0].save(os.path.join(OUT, "final_nebula.png"))
    print("wrote final_nebula.png")

    if n > 1:
        gif = os.path.join(OUT, "final_nebula.gif")
        small = [f.resize((int(f.width * 0.62), int(f.height * 0.62)),
                          Image.LANCZOS).quantize(colors=160,
                                                  method=Image.MEDIANCUT)
                 for f in frames]
        small[0].save(gif, save_all=True, append_images=small[1:],
                      duration=80, loop=0, optimize=True, disposal=2)
        print("wrote final_nebula.gif", os.path.getsize(gif) // 1024, "KB")

        picks = [frames[int(i * n / 6)] for i in range(6)]
        tw, th = W // 2, H // 2
        pad = 8
        sheet = Image.new("RGB", (3 * tw + 4 * pad, 2 * th + 3 * pad), (7, 9, 13))
        for k, im in enumerate(picks):
            r_, c_ = divmod(k, 3)
            sheet.paste(im.resize((tw, th), Image.LANCZOS),
                        (pad + c_ * (tw + pad), pad + r_ * (th + pad)))
        sheet.save(os.path.join(OUT, "final_nebula_sheet.png"))
        print("wrote final_nebula_sheet.png")


if __name__ == "__main__":
    main()
