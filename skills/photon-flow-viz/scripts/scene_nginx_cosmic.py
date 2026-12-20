# -*- coding: utf-8 -*-
"""
scene_nginx_cosmic.py — the nginx topology rendered in the starfield language.

What this asks, and answers
---------------------------
A system diagram wants legibility: fixed positions, labels, measurable state.
A galaxy wants atmosphere: diffuse light, no edges, everything in motion. Those
pull in opposite directions, so this file does not just "turn up the sparkle"
on the existing scene. It re-casts each element into a role that is BOTH
physically sensible and still readable:

    nginx        the massive core everything falls toward
    upstreams    smaller stars orbiting at fixed stations
    traffic      light crossing, with a long-exposure trail
    cache hits   cyan filaments that peel off and rejoin
    rejects      paths that spiral in and are swallowed (a sink, not a node)

The labels stay. They are drawn last, crisply, after the tone map -- because the
moment you cannot read "429" off the 300ms drop, the picture has stopped being a
diagram and become wallpaper.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fibre as F
import galaxy as G
import lane_join as LJ
import flow_dynamics as FD

OUT = os.path.join(HERE, "_out")
os.makedirs(OUT, exist_ok=True)

W, H = 1600, 900
CX, CY = 800.0, 450.0
NG_R = 150.0

BOX_L = 1250.0
BACK_YS = [150.0, 350.0, 550.0, 750.0]
TRUNK_X0 = 250.0

# per-upstream hues: keep them distinguishable but all cool-ish, so the warm
# nginx core still dominates
BACK_COLS = [
    (0.55, 0.90, 1.00),
    (0.62, 1.00, 0.86),
    (0.72, 0.82, 1.00),
    (0.88, 0.78, 1.00),
]

C_TRUNK = (1.00, 0.86, 0.62)
C_CACHE = (0.42, 1.00, 0.92)
C_DENY = (0.70, 0.52, 1.00)
C_RETRY = (1.00, 0.60, 0.22)


# --------------------------------------------------------------------------
# background: a real star field, not a flat gradient
# --------------------------------------------------------------------------
def starfield(buf, s, seed=3, count=26000, intensity=1.0):
    """Scatter faint stars over the whole canvas.

    Brightness is modulated by a low-frequency fbm so the field has dense
    patches and thin gaps -- a uniform scatter reads as digital noise.
    """
    rng = np.random.default_rng(seed)
    Hh, Ww = buf.shape[:2]

    # patchiness field, sampled once at low resolution
    n = G.fbm(Hh, Ww, octaves=5, seed=seed, persistence=0.55, base=3)

    ys = rng.uniform(0, Hh, count)
    xs = rng.uniform(0, Ww, count)
    dens = n[ys.astype(int), xs.astype(int)]

    mag = rng.random(count)
    size = np.where(mag < 0.88, rng.uniform(0.7, 1.4, count),
                    np.where(mag < 0.985, rng.uniform(1.4, 2.4, count),
                             rng.uniform(2.4, 4.2, count)))
    amp = (0.020 + 0.055 * rng.random(count)) * (0.35 + 0.9 * dens)
    amp *= intensity

    # colour: mostly cool, a few warm
    warm = rng.random(count) < 0.22
    for i in range(count):
        xi, yi = float(xs[i]), float(ys[i])
        ri = float(size[i] * s)
        ai = float(amp[i])
        if warm[i]:
            col = (1.00, 0.86, 0.68)
        else:
            col = (0.74, 0.86, 1.00)
        if ri < 1.05:
            F.line_add(buf, np.array([xi, xi + 0.5]),
                       np.array([yi, yi + 0.5]),
                       np.array([ai * 1.4, ai * 1.4], dtype=np.float32), col)
        else:
            F.blob_add(buf, xi, yi, ri, ai, col)


# --------------------------------------------------------------------------
# cores
# --------------------------------------------------------------------------
def core_glow(buf, s, cx, cy, R, col, phase, intensity=1.0, halo=1.0,
              seed=0, grain=0.32):
    """A gravitational core: bright centre, soft skirt, no edge, no rings.

    The radial profile alone produces concentric banding once it is tone
    mapped, because a handful of gaussian scales become a handful of visible
    steps. Multiplying by fbm gives the emission filaments real structure and
    erases the banding at the same time.
    """
    Hh, Ww = buf.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    px = xx / s - cx
    py = yy / s - cy
    rr = np.hypot(px, py)

    pulse = 0.94 + 0.06 * math.sin(phase * 6.283)

    # Steeper than before. The old profile left a broad dim warm skirt that
    # tone-mapped into brown mud; this drops to near zero by ~0.8R.
    f = np.exp(-(rr / (R * 0.26)) ** 2.1) * 1.00
    f += np.exp(-(rr / (R * 0.095)) ** 2.8) * 0.80
    f += np.exp(-(rr / (R * 0.60)) ** 1.5) * 0.075 * halo

    # break the radial symmetry
    n = G.fbm(Hh, Ww, octaves=6, seed=seed + 41, persistence=0.58, base=5)
    f = f * (1.0 - grain + grain * 2.0 * n)

    f = f * pulse * intensity
    # No radius cutoff: exp() already reaches ~0, and a hard clamp draws a
    # perfectly circular rim which the eye spots instantly.

    # Hue shifts from the warm nucleus to a cool outer halo. A faint WARM
    # skirt tone-maps into brown mud; the same brightness in blue reads as
    # dust, which is what it is meant to be.
    cool = np.array([0.52, 0.70, 1.00], dtype=np.float32)
    warm = np.asarray(col, dtype=np.float32)
    mixr = np.clip(rr / (R * 0.85), 0.0, 1.0)[..., None] ** 1.1
    colv = warm[None, None, :] * (1.0 - mixr) + cool[None, None, :] * mixr

    for c in range(3):
        buf[..., c] += (f * colv[..., c]).astype(np.float32)


def orbit_ring(buf, s, cx, cy, R, col, phase, amp=0.5, tilt=0.22):
    """A faint ring: reads as 'this is a station', not a dot."""
    n = 900
    th = np.linspace(0, 2 * math.pi, n)
    rr = R * (1.0 + 0.015 * np.sin(th * 5 + phase * 6.283))
    w = (0.55 + 0.45 * np.sin(th * 2 - phase * 6.283)) * amp
    F.line_add(buf, (cx + rr * np.cos(th)) * s,
               (cy + rr * np.sin(th) * tilt) * s,
               w.astype(np.float32), col)


# --------------------------------------------------------------------------
# lanes
# --------------------------------------------------------------------------
def star_lane(buf, s, P, col, phase, rng, nfib=9, spread=17.0, amp=0.55,
              trail=3, pulse=3, pulse_amp=7.0, env="tight",
              w0=1.0, w1=1.0):
    """A lane drawn as a bundle of star trails.

    Each strand is emitted `trail` times along its own path with decreasing
    weight, which is what produces the long-exposure streak. The bundle also
    tapers at both ends so it has no blunt cap.
    """
    n = 620
    t = np.linspace(0.0, 1.0, n)
    base = F.bez(P, t)
    d = F.bez_d(P, t)
    ln = np.hypot(d[:, 0], d[:, 1])
    ln[ln < 1e-9] = 1.0
    nx, ny = -d[:, 1] / ln, d[:, 0] / ln

    # envelope: gather -> spread -> gather
    if env == "tight":
        envf = 0.35 + 0.65 * np.sin(np.pi * t) ** 0.8
    else:
        envf = np.ones(n)

    # taper to exactly zero at both ends
    tap = np.clip(t / 0.06, 0, 1) ** 1.1 * np.clip((1 - t) / 0.08, 0, 1) ** 0.9

    for k in range(nfib):
        off = ((k + 0.5) / nfib - 0.5) * 2.0 * spread
        ox = base[:, 0] + nx * off * envf
        oy = base[:, 1] + ny * off * envf
        jitter = 0.7 + 0.3 * math.sin(phase * 6.283 + k * 2.1)

        for g in range(trail):
            # ghosts sit slightly behind along the path, fading
            shift = g * 0.006
            tt = np.clip(t - shift, 0, 1)
            gx = np.interp(tt, t, ox)
            gy = np.interp(tt, t, oy)
            w = amp * tap * jitter * (0.62 ** g)
            if w.max() < 1e-4:
                continue
            F.line_add(buf, gx * s, gy * s, w.astype(np.float32), col)

    # travelling bright segments
    for i in range(int(pulse)):
        head = (phase + i / max(1.0, float(pulse))) % 1.0
        span = 0.055
        rel = (t - (head - span)) / span
        prof = np.where((rel >= 0) & (rel <= 1),
                        np.sin(np.pi * np.clip(rel, 0, 1)) ** 0.8, 0.0) * tap
        if prof.max() > 1e-3:
            F.line_add(buf, base[:, 0] * s, base[:, 1] * s,
                       (prof * pulse_amp).astype(np.float32), col)


def sink_lane(buf, s, P, col, phase, rng, turns=1.15, amp=0.55):
    """A lane that spirals in and disappears.

    Used for rejects: the semantic is disposal, so the path should visibly wind
    into the core rather than arriving at a fixed point.
    """
    xs, ys, u, rim = LJ.lane_into_vortex(
        P, CX, CY, NG_R, arms=0, sub_turns=turns, samples=520)
    tap = np.clip(u / 0.06, 0, 1) * np.clip((1 - u) / 0.10, 0, 1) ** 0.8
    into = np.clip((u - rim) / max(1e-6, 1 - rim), 0, 1)

    n = len(xs)
    d = np.gradient(np.column_stack([xs, ys]), axis=0)
    ln = np.hypot(d[:, 0], d[:, 1])
    ln[ln < 1e-9] = 1.0
    nx, ny = -d[:, 1] / ln, d[:, 0] / ln

    for k in range(6):
        off = ((k + 0.5) / 6 - 0.5) * 2.0 * 12.0 * (1.0 - 0.5 * into)
        w = amp * tap * (1.0 + 0.8 * into)
        F.line_add(buf, (xs + nx * off) * s, (ys + ny * off) * s,
                   w.astype(np.float32), col)


# --------------------------------------------------------------------------
# chrome
# --------------------------------------------------------------------------
def _font(size, bold=False):
    p = r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"
    try:
        return ImageFont.truetype(p, int(size))
    except Exception:
        return ImageFont.load_default()


def draw_chrome(img, scale=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    fb = _font(15 * scale, bold=True)
    fs = _font(12 * scale)

    def txt(xy, s, font, fill, anchor="la"):
        x, y = xy
        d.text((x + 1, y + 1), s, font=font, fill=(0, 0, 0, 170), anchor=anchor)
        d.text((x, y), s, font=font, fill=fill, anchor=anchor)

    txt((26 * scale, 22 * scale), "EDGE  ·  cosmic rendering test",
        _font(20 * scale, bold=True), (210, 232, 246))
    txt((26 * scale, 48 * scale),
        "nginx 是引力核心；上游是恒星站点；流量是长曝光星轨",
        fs, (120, 150, 170))

    # nginx label
    txt((CX * scale, (CY + NG_R * 1.62) * scale), "nginx  edge",
        fb, (255, 226, 176), anchor="ma")

    # upstream labels, centred beneath each station
    names = ["app-01", "app-02", "app-03", "app-04"]
    rps = ["4,180 rps", "3,300 rps", "1,914 rps", "1,600 rps"]
    for i, y in enumerate(BACK_YS):
        lx2 = (BOX_L + 112.0) * scale
        txt((lx2, (y - 9.0) * scale), names[i], fb,
            tuple(int(c * 235) for c in BACK_COLS[i]))
        txt((lx2, (y + 10.0) * scale), rps[i], fs, (130, 156, 176))

    # traffic legend
    lx, ly = 26 * scale, (H - 118) * scale
    items = [
        (C_TRUNK, "ingress  12,400 rps"),
        (C_CACHE, "cache hit  2,480"),
        (C_RETRY, "retry to upstream"),
        (C_DENY, "reject / deny  286"),
    ]
    for i, (c, s) in enumerate(items):
        yy = ly + i * 22 * scale
        d.line([(lx, yy + 7 * scale), (lx + 26 * scale, yy + 7 * scale)],
               fill=tuple(int(v * 255) for v in c) + (230,),
               width=max(1, int(2 * scale)))
        txt((lx + 36 * scale, yy), s, fs, (150, 176, 194))
    return img


# --------------------------------------------------------------------------
def render(phase=0.0, out_w=1600, seed=11):
    s = 2.0
    Wp, Hp = int(W * s), int(H * s)
    buf = np.zeros((Hp, Wp, 3), np.float32)
    rng = np.random.default_rng(seed)

    # ---- 1. the void, lightly populated ---------------------------------
    starfield(buf, s, seed=seed, count=42000, intensity=2.2)

    # ---- 2. upstream stations (drawn before nginx so the core sits on top)
    back_ports = []
    for i, y in enumerate(BACK_YS):
        col = BACK_COLS[i]
        rx = BOX_L + 58.0
        core_glow(buf, s, rx, y, 40.0, col, phase + i * 0.17,
                  intensity=0.55, halo=1.1, seed=i * 13 + 3)
        orbit_ring(buf, s, rx, y, 56.0, col, phase + i * 0.11, amp=0.30)
        back_ports.append((rx - 46.0, y))

    # ---- 3. nginx core ---------------------------------------------------
    core_glow(buf, s, CX, CY, NG_R, (1.00, 0.82, 0.52), phase,
              intensity=0.30, seed=7, halo=0.8)
    # Core arms removed on purpose. Any static spiral drawn inside the glow
    # degenerates into a visible ring of grit around the nucleus, because the
    # sparks follow one clean curve. The inbound lanes already supply the
    # rotation cue, and they do it by motion rather than by decoration.
    # no orbit ring on the core: a perfect circle among organic shapes reads
    # as a diagram overlay rather than as part of the scene

    # ---- 4. ingress trunks: four client streams converging --------------
    # inbound: streams fall toward the core and wind up with the spin.
    # Each aims at its own azimuth on the rim, fanned across the left half,
    # instead of all converging on one point (which crossed into an X).
    group_src = [(30.0, 120.0), (30.0, 320.0), (30.0, 580.0), (30.0, 800.0)]
    entry_deg = [208.0, 176.0, 152.0, 128.0]
    for gi, (sx, sy) in enumerate(group_src):
        ea = math.radians(entry_deg[gi])
        tx = CX + math.cos(ea) * NG_R * 1.05
        ty = CY + math.sin(ea) * NG_R * 1.05
        P = [(sx, sy),
             (TRUNK_X0, sy + (CY - sy) * 0.22),
             (TRUNK_X0 + 240.0, sy + (ty - sy) * 0.38),
             (tx, ty)]
        xs, ys, u, rim = FD.accrete_lane(P, CX, CY, NG_R, sub_turns=1.35)
        FD.draw_flow(buf, s, xs, ys, u, C_TRUNK, phase + gi * 0.13, rng,
                     particles=2400, spread=14.0, amp=0.88, comet=2,
                     comet_amp=6.5, rim_u=max(rim, 0.02))

    # ---- 5. fan-out to upstreams ----------------------------------------
    for i, (px, py) in enumerate(back_ports):
        col = BACK_COLS[i]
        # P now runs outward from the rim; eject_lane builds the inner spiral
        P = [(CX + NG_R * 1.02, CY + (py - CY) * 0.10),
             (CX + NG_R + 140.0, CY + (py - CY) * 0.60),
             (BOX_L - 160.0, py - (py - CY) * 0.10),
             (px, py)]
        xs, ys, u, rim = FD.eject_lane(P, CX, CY, NG_R, sub_turns=1.05)
        FD.draw_flow(buf, s, xs, ys, u, col, phase + 0.3 + i * 0.09, rng,
                     particles=2600, spread=15.0, amp=0.90, comet=3,
                     comet_amp=7.0, rim_u=rim)

    # ---- 6. cache filaments: peel off the trunk and rejoin --------------
    for k in range(3):
        y0 = 250.0 + k * 200.0
        # cache hits peel off the inflow and ride around the core
        ca = math.radians([215.0, 180.0, 145.0][k])
        cx2 = CX + math.cos(ca) * NG_R * 1.05
        cy2 = CY + math.sin(ca) * NG_R * 1.05
        # start outside the frame: a lane that begins mid-canvas has a
        # visible stump no amount of tapering hides
        P = [(-120.0, y0 - 30.0),
             (CX - 330.0, y0 - 60.0),
             (cx2 - 110.0, cy2 - 46.0),
             (cx2, cy2)]
        xs, ys, u, rim = FD.accrete_lane(P, CX, CY, NG_R, sub_turns=1.55)
        FD.draw_flow(buf, s, xs, ys, u, C_CACHE, phase + 0.5 + k * 0.2, rng,
                     particles=1500, spread=9.0, amp=0.68, comet=2,
                     comet_amp=5.0, rim_u=max(rim, 0.02))

    # ---- 7. rejects: spiral in and vanish -------------------------------
    for k in range(2):
        y0 = 170.0 + k * 560.0
        P = [(-140.0, y0 + 40.0),
             (CX - 340.0, y0 - 10.0),
             (CX - 120.0, CY - 60.0),
             (CX, CY)]
        xs, ys, u, rim = FD.accrete_lane(P, CX, CY, NG_R, sub_turns=1.9)
        FD.draw_flow(buf, s, xs, ys, u, C_DENY, phase + 0.7 + k * 0.3, rng,
                     particles=1800, spread=11.0, amp=0.66, comet=2,
                     comet_amp=5.5, rim_u=max(rim, 0.02))

    # ---- 8. retry: a tight loop off app-03 ------------------------------
    P = [(CX + NG_R * 1.02, CY + 70.0),
         (CX + 250.0, CY + 130.0),
         (CX + 270.0, BACK_YS[2] - 130.0),
         (BOX_L + 20.0, BACK_YS[2] - 30.0)]
    xs, ys, u, rim = FD.eject_lane(P, CX, CY, NG_R, sub_turns=0.80)
    FD.draw_flow(buf, s, xs, ys, u, C_RETRY, phase + 0.9, rng,
                 particles=1300, spread=8.0, amp=0.72, comet=2,
                 comet_amp=5.5, rim_u=rim)

    # ---- 9. composite ----------------------------------------------------
    light = F.bloom(buf, s, scales=(1.5, 4.2, 12.0), weights=(0.46, 0.20, 0.08))
    bg = np.zeros_like(buf)
    bg[..., 0] = 0.006
    bg[..., 1] = 0.009
    bg[..., 2] = 0.016
    img = Image.fromarray(F.tonemap(light, gain=2.55, bg=bg), "RGB")

    # Always resize: the buffer is at supersampled size (W*s x H*s), so this
    # branch must run even when out_w == W, otherwise the image stays at 2x and
    # every label lands at half its intended coordinate.
    out_h = int(round(out_w * H / float(W)))
    img = img.resize((int(out_w), out_h), Image.LANCZOS)
    return draw_chrome(img, scale=out_w / float(W))


def main():
    for i, ph in enumerate((0.0, 0.35, 0.7)):
        im = render(ph)
        p = os.path.join(OUT, "nginx_cosmic_%d.png" % i)
        im.save(p)
        print("wrote", p)


if __name__ == "__main__":
    main()
