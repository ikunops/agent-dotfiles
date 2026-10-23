# -*- coding: utf-8 -*-
"""
nebula_smooth.py — a nebula drawn as a CONTINUOUS luminous field, not confetti.

The failure it fixes
--------------------
The first version scattered ~900 discrete gaussian dots per arm. Dots have gaps.
From a distance the gaps read as grain, and grain reads as cheap: the reference
images look like glowing gas precisely because there is no visible sampling
unit -- brightness varies smoothly across the whole arm, you can never point at
"one of the pieces".

How the continuous look is built here
-------------------------------------
1. ARM SPINE. Each arm is a logarithmic spiral sampled densely. Along the spine
   a wide, soft ribbon is laid down with a *smooth* cross-section (a raised
   cosine, not a stack of dots). Width grows outward, so the arm looks like it
   is fed by the core.

2. DENSITY MODULATION. Brightness along the spine is a sum of low-frequency
   sinusoids with incommensurate periods. Because the periods do not share a
   factor, the pattern never visibly repeats, but it also never breaks into
   individual blobs the way per-particle noise would.

3. STRIATIONS. Two or three thinner filaments ride inside each ribbon at
   slightly different radii, which is what makes real spiral galaxies read as
   *structure* rather than a smear.

4. CORE. Radial gaussian with a logarithmic falloff plus a small hot nucleus.

5. DUST LANES. Dark wedges between arms, drawn as negative light (subtractive
   on the accumulator), so the arms separate without needing more contrast.

Everything is drawn into the same additive buffer, so the existing bloom +
tonemap pipeline applies unchanged.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F


def _arm_spine(cx, cy, r0, r1, theta0, wind, n, direction=1.0):
    """Logarithmic spiral from r1 (outside) to r0 (inside)."""
    t = np.linspace(0.0, 1.0, n)
    rr = r1 * (r0 / r1) ** t
    th = theta0 + direction * wind * 2.0 * math.pi * t
    return cx + rr * np.cos(th), cy + rr * np.sin(th), rr, th


def _ribbon(buf, s, xs, ys, half_width, amp, col):
    """Lay a soft ribbon along a polyline.

    For each sample we stamp a 1-D gaussian across the local normal. Doing it
    as overlapping narrow ribbons (rather than one wide one) keeps the edges
    feathered instead of hard, which is the whole point.
    """
    n = len(xs)
    dx = np.gradient(xs)
    dy = np.gradient(ys)
    nrm = np.hypot(dx, dy)
    nrm[nrm < 1e-9] = 1.0
    nx, ny = -dy / nrm, dx / nrm

    # stamp a few offset copies whose weights sum to a smooth profile
    offsets = np.linspace(-1.0, 1.0, 7)
    weights = np.exp(-(offsets ** 2) * 2.6)
    weights /= weights.sum()

    for o, w in zip(offsets, weights):
        F.line_add(buf, (xs + nx * half_width * o) * s,
                   (ys + ny * half_width * o) * s,
                   (amp * w).astype(np.float32), col)


def nebula_field(buf, s, cx, cy, R, col, phase=0.0, rng=None,
                 arms=2, intensity=1.0, tilt=1.0,
                 striations=3, dust=True, core=1.0):
    """Draw a continuous spiral-galaxy field.

    `arms` defaults to 2, not 3. Two dominant arms with weaker companions is
    what most grand-design spirals actually look like, and it reads better at
    small sizes than three equal ones.
    """
    rng = rng or np.random.default_rng(3)
    cx, cy = float(cx), float(cy)
    H, W = buf.shape[:2]

    yy, xx = np.mgrid[0:H, 0:W]
    px = xx / s - cx
    py = yy / s - cy
    rr = np.hypot(px, py)
    th = np.arctan2(py, px)

    # ------------------------------------------------------------------ 1. halo
    # a very wide, very dim disc so the arms sit in something
    halo = np.exp(-(rr / (R * 1.25)) ** 2.1) * 0.030 * intensity
    halo[rr > R * 2.4] = 0.0
    for c in range(3):
        buf[..., c] += (halo * col[c]).astype(np.float32)

    # ------------------------------------------------------------------ 2. arms
    n_arm = 900
    for a in range(arms):
        # secondary arms are thinner and dimmer
        wgt = 1.0 if a % 2 == 0 else 0.55
        th0 = 2 * math.pi * a / arms + phase * 0.85
        wind = 0.92

        xs, ys, rads, angs = _arm_spine(cx, cy, R * 0.055, R * 1.15,
                                        th0, wind, n_arm)
        t = np.linspace(0.0, 1.0, n_arm)

        # width grows outward: the arm opens up away from the core
        hw = (R * (0.020 + 0.150 * t ** 1.3)) * wgt
        # smooth, non-repeating density: three incommensurate sinusoids
        dens = (0.62
                + 0.20 * np.sin(t * 9.3 + phase * 6.28 + a * 1.9)
                + 0.12 * np.sin(t * 23.7 - phase * 6.28 * 0.6 + a * 3.1)
                + 0.06 * np.sin(t * 51.1 + phase * 6.28 * 0.3))
        # falloff: bright near the core, fading at the rim
        fall = (1.0 - t) ** 0.85 + 0.06
        amp = 0.30 * dens * fall * wgt * intensity

        _ribbon(buf, s, xs, ys, hw, amp * 0.42, col)

        # ---------------------------------------------------- 3. striations
        for k in range(striations):
            # each filament sits at a slightly different radius and winds a
            # touch differently, so they cross without ever aligning
            dw = (k - (striations - 1) / 2.0) * 0.055
            xs2, ys2, _, _ = _arm_spine(cx, cy, R * (0.060 + abs(dw) * 0.4),
                                        R * (1.10 - k * 0.03),
                                        th0 + dw * 2.0, wind + dw * 0.6, n_arm)
            hw2 = hw * (0.26 + 0.10 * k)
            dens2 = (0.55 + 0.45 * np.sin(t * 17.0 - phase * 6.28 + k * 2.3))
            amp2 = 0.16 * dens2 * fall * wgt * intensity
            _ribbon(buf, s, xs2, ys2, hw2, amp2, col)

    # ------------------------------------------------------------------ 4. core
    glow = 0.88 + 0.12 * math.sin(phase * 6.28)
    nucleus = np.exp(-(rr / (R * 0.055)) ** 2.4) * 1.35
    bulge = np.exp(-(rr / (R * 0.19)) ** 1.5) * 0.55
    inner = np.exp(-(rr / (R * 0.34)) ** 1.1) * 0.22
    core_field = (nucleus + bulge + inner) * core * glow * intensity
    core_field[rr > R * 1.1] = 0.0
    for c in range(3):
        buf[..., c] += (core_field * col[c]).astype(np.float32)

    # ------------------------------------------------------------------ 5. dust
    if dust:
        # dark lanes between the arms, in the spiral frame: subtractive
        wind = 0.92
        # unwrap the spiral coordinate
        rnorm = np.clip(rr / (R * 1.15), 1e-4, 1.0)
        psi = th - wind * 2.0 * math.pi * np.log(rnorm) / math.log(1.0 / 0.048)
        for a in range(arms):
            centre = 2 * math.pi * (a + 0.5) / arms + phase * 0.85
            dpsi = np.arctan2(np.sin(psi - centre), np.cos(psi - centre))
            wedge = np.exp(-(dpsi / 0.42) ** 2)
            band = wedge * np.exp(-((rr / (R * 0.55) - 0.85) ** 2) / 0.28)
            band *= (rr > R * 0.10) & (rr < R * 1.1)
            for c in range(3):
                buf[..., c] -= (band * 0.020 * col[c]).astype(np.float32)
