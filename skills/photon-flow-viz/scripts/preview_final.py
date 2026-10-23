# -*- coding: utf-8 -*-
"""
FINAL comparison: nebula vs event horizon.

Both versions now share everything that should be shared:

  · the same five lanes, the same geometry, the same rim radius
  · the same exact-join algorithm (lane_join), so neither has a kink
  · the same luminance budget (mean ~17-25, bright pixels ~10-14%), which is
    what the reference images use and what "looks real" turned out to mean

They differ only where they should:

  nebula       continuous arm field, 4 arms, lanes dissolve into them
  black hole   dark shadow, photon ring, beamed disk, lanes smeared and
               redshifted then cut at the ring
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
import lane_to_arm as LA
import infall as INF

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 900, 720
CX, CY = 450.0, 360.0
R = 118.0

# warm gold for the galaxy, hot orange for the horizon
NEB_CORE = (1.00, 0.82, 0.56)
NEB_IN = (1.00, 0.74, 0.42)
NEB_OUT = (1.00, 0.92, 0.70)

BH_CORE = (1.00, 0.60, 0.30)
BH_IN = (1.00, 0.70, 0.42)
BH_OUT = (0.86, 0.90, 1.00)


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


# ---------------------------------------------------------------- arm field
def arm_field(buf, s, cx, cy, R, col, phase, intensity=1.0, reach=1.75,
              tilt=1.0):
    Hh, Ww = buf.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    px = xx / s - cx
    py = (yy / s - cy) / tilt
    rr = np.hypot(px, py)
    th = np.arctan2(py, px)

    disc = np.exp(-(rr / (R * 0.50)) ** 2.4) * 0.014 * intensity
    acc = np.zeros((Hh, Ww), np.float32) + disc.astype(np.float32)

    specs = [(0.00, 1.00, 0.30, 0.92),
             (math.pi, 1.00, 0.30, 0.92),
             (math.pi * 0.5, 0.52, 0.20, 1.06),
             (math.pi * 1.5, 0.52, 0.20, 1.06)]
    for idx, (off, wgt, width, pitch) in enumerate(specs):
        base_th = off + phase * 0.55
        ph2 = th - pitch * 2.0 * math.pi * np.log(np.maximum(rr, 1e-3) / (R * 0.06))
        dphi = np.arctan2(np.sin(ph2 - base_th), np.cos(ph2 - base_th))
        arm = np.exp(-(dphi / width) ** 2)
        radial = np.exp(-(rr / (R * reach)) ** 2.6) * 0.99 + 0.01
        wave = 0.74 + 0.26 * np.sin(ph2 * 0.9 + phase * 6.28 + idx * 1.7)
        acc += (arm * radial * wave * 0.40 * wgt * intensity).astype(np.float32)

    nucleus = np.exp(-(rr / (R * 0.060)) ** 2.4) * 1.55
    bulge = np.exp(-(rr / (R * 0.20)) ** 1.4) * 0.60
    halo = np.exp(-(rr / (R * 0.45)) ** 1.0) * 0.20
    glow = 0.90 + 0.10 * math.sin(phase * 6.28)
    acc += ((nucleus + bulge + halo) * glow * intensity).astype(np.float32)

    for c in range(3):
        buf[..., c] += acc * col[c]


def build(style, phase):
    s = 2.0
    buf = np.zeros((int(H * s), int(W * s), 3), np.float32)
    rng = np.random.default_rng(5)

    if style == "nebula":
        arm_field(buf, s, CX, CY, R, NEB_CORE, phase, intensity=2.0)
        for P, kind in lanes():
            col = NEB_IN if kind == "in" else NEB_OUT
            LA.draw_dissolving_lane(buf, s, P, CX, CY, R, col, phase, rng,
                                    strands=11, spread=16.0, amp=0.72,
                                    pulse=2, pulse_amp=5.5,
                                    arms=2, arm_phase=phase, sub_turns=1.30)
        gain = 2.2
    else:
        V.node(buf, s, CX, CY, R, BH_CORE, style="blackhole", phase=phase,
               rng=rng, tilt=0.32, intensity=5.2, disk_reach=2.15)
        for P, kind in lanes():
            col = BH_IN if kind == "in" else BH_OUT
            INF.draw_infall_lane(buf, s, P, CX, CY, R, col, phase, rng,
                                 strands=9, spread=15.0, amp=1.35, pulse=2,
                                 pulse_amp=11.0, sub_turns=0.42)
        gain = 2.2

    light = F.bloom(buf, s, scales=(1.8, 5.5, 17.0), weights=(0.44, 0.20, 0.10))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.015
    bg[..., 1] = 0.008
    bg[..., 2] = 0.011
    return Image.fromarray(F.tonemap(light, gain=gain, bg=bg), "RGB").resize(
        (W, H), Image.LANCZOS)


def stats(im):
    a = np.asarray(im).astype(float)
    return a.mean(), [(a.max(2) > t).mean() * 100 for t in (40, 80, 140)]


def main():
    want_anim = "--anim" in sys.argv

    stills = {}
    for style in ("nebula", "blackhole"):
        im = build(style, 0.0)
        stills[style] = im
        im.save(os.path.join(OUT, "final_%s.png" % style))
        m, pcts = stats(im)
        print("%-10s mean %6.2f   >40 %.1f%%  >80 %.1f%%  >140 %.1f%%"
              % (style, m, pcts[0], pcts[1], pcts[2]))

    pad = 12
    lh = 46
    fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 16)
    fs = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 12)
    sheet = Image.new("RGB", (2 * W + 3 * pad, H + 2 * pad + lh), (7, 9, 13))
    d = ImageDraw.Draw(sheet)
    caps = {
        "nebula": ("NEBULA   lanes dissolve into the arms",
                   "四条旋臂连续成雾；线从远处展宽变淡，汇入旋臂后不可分辨"),
        "blackhole": ("EVENT HORIZON   lanes smeared and cut at the ring",
                      "暗盘 + 光子环 + 多普勒增亮的吸积盘；线被拉伸升温后在环上掐断"),
    }
    for i, style in enumerate(("nebula", "blackhole")):
        x = pad + i * (W + pad)
        d.text((x, pad + 4), caps[style][0], font=fb, fill=(215, 232, 245))
        d.text((x, pad + 24), caps[style][1], font=fs, fill=(112, 142, 160))
        sheet.paste(stills[style], (x, pad + lh))
    out = os.path.join(OUT, "FINAL_compare.png")
    sheet.save(out)
    print("wrote", out, sheet.size)

    if want_anim:
        n = 24
        for style in ("nebula", "blackhole"):
            frames = [build(style, i / float(n)) for i in range(n)]
            print("  %s 24 frames" % style)
            small = [f.resize((int(f.width * 0.62), int(f.height * 0.62)),
                              Image.LANCZOS).quantize(colors=160,
                                                      method=Image.MEDIANCUT)
                     for f in frames]
            gif = os.path.join(OUT, "final_%s.gif" % style)
            small[0].save(gif, save_all=True, append_images=small[1:],
                          duration=80, loop=0, optimize=True, disposal=2)
            print("  wrote", gif, os.path.getsize(gif) // 1024, "KB")


if __name__ == "__main__":
    main()
