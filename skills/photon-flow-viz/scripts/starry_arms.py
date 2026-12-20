# -*- coding: utf-8 -*-
"""
starry_arms.py — the galaxy as a long-exposure of a star field.

Why the previous version still looked synthetic
-----------------------------------------------
It was a *painted* spiral: uniform ribbon, uniform filaments, one hue ramping
from warm to warm. Real long-exposure astrophotography is nothing like that. It
is thousands of individual stars of different temperatures, of different
apparent size, clustered unevenly along dust lanes, with the whole thing
smeared by the sky's rotation.

Three specific corrections, each visible at a glance:

  COLOUR   Stars are not gold. They run from blue-white (hot young clusters in
           the arms) through white to amber and deep red (old population in the
           bulge). The palette has to be sampled per star, not interpolated
           along the arm.

  SIZE     Long exposure makes bright stars into fat discs with halos, not
           1px dots. Sizes should follow a heavy-tailed distribution: many
           faint small ones, a few that are conspicuously big.

  CLUMPING Real arms are not uniformly populated. Stars bunch into knots and
           leave gaps, and there is dust between them. That unevenness is what
           the eye reads as "photograph" instead of "render".

So this draws STARS, on top of a faint continuous underlay that keeps the arm
readable at small sizes. The underlay is deliberately dim -- it exists so the
arm silhouette survives downscaling, not to be seen.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F


# --------------------------------------------------------------------------
# stellar palette
# --------------------------------------------------------------------------
# (colour, relative weight). Weights are not uniform: the reference is dominated
# by warm white with blue accents, not an even spread across the spectrum.
STAR_COLOURS = np.array([
    [0.62, 0.76, 1.00],   # blue-white, hot young cluster
    [0.78, 0.88, 1.00],   # pale blue
    [1.00, 1.00, 1.00],   # white
    [1.00, 0.96, 0.86],   # warm white
    [1.00, 0.88, 0.66],   # gold
    [1.00, 0.78, 0.50],   # amber
    [1.00, 0.66, 0.44],   # orange
    [0.96, 0.56, 0.44],   # red-orange
], dtype=np.float64)

STAR_WEIGHTS = np.array([0.10, 0.12, 0.20, 0.24, 0.18, 0.09, 0.05, 0.02])
STAR_WEIGHTS = STAR_WEIGHTS / STAR_WEIGHTS.sum()


def sample_colours(rng, n):
    idx = rng.choice(len(STAR_COLOURS), size=n, p=STAR_WEIGHTS)
    return STAR_COLOURS[idx]


# --------------------------------------------------------------------------
# one arm
# --------------------------------------------------------------------------
class StarArm:
    """A spiral arm populated by stars.

    The geometric curve is the same logarithmic spiral as before -- that part
    was right. What changed is that the arm no longer has a single width or a
    single colour: those become distributions sampled per star.
    """

    def __init__(self, th0, pitch=0.55, r_start=820.0, r_end=16.0,
                 width=26.0, phase_offset=0.0,
                 stars=5200, warm_bias=0.0,
                 knot_count=7, knot_gain=0.85):
        self.th0 = float(th0)
        self.pitch = float(pitch)
        self.r_start = float(r_start)
        self.r_end = float(r_end)
        self.width = float(width)
        self.phase_offset = float(phase_offset)
        self.stars = int(stars)
        self.warm_bias = float(warm_bias)
        self.knot_count = int(knot_count)
        self.knot_gain = float(knot_gain)

    # ---------------------------------------------------------------- curve
    def point_at(self, t, cx, cy, spin):
        rr = self.r_start * (self.r_end / self.r_start) ** t
        th = self.th0 + spin + self.pitch * 2.0 * math.pi * np.log(
            self.r_start / rr)
        return cx + rr * np.cos(th), cy + rr * np.sin(th), rr

    def width_at(self, t):
        """Half-width grows inward, then flares slightly at the very core."""
        return self.width * (0.30 + 1.85 * t ** 1.30)

    def density_at(self, t):
        """Star density along the arm: clumpy, not smooth.

        Sum of a few incommensurate sinusoids, exponentiated so the gaps get
        deep and the knots get tight. This is the single most important factor
        for "does it look photographed".
        """
        k = self.knot_count
        f = (1.0
             + self.knot_gain * np.sin(t * k * 2.0 + self.phase_offset * 3.1)
             + 0.55 * self.knot_gain * np.sin(t * k * 4.7 + 1.9)
             + 0.30 * self.knot_gain * np.sin(t * k * 11.3 + 4.2))
        f = np.clip(f, 0.05, 2.6)
        # taper to exact zero at both ends so neither terminus is visible
        f *= np.clip(t / 0.05, 0, 1) ** 1.2
        f *= np.clip((1.0 - t) / 0.10, 0, 1) ** 0.8
        return f


# --------------------------------------------------------------------------
# drawing
# --------------------------------------------------------------------------
def draw_star_arm(buf, s, arm, phase, cx=0.0, cy=0.0, rng=None,
                  underlay=0.30, size_scale=1.0, brightness=1.0,
                  halo_frac=0.06):
    """Scatter stars along the arm, plus a dim continuous underlay.

    underlay   0 = pure stars (breaks up when downscaled), 1 = heavy paint.
               About 0.3 keeps the silhouette alive at small sizes while the
               texture still comes entirely from the stars.
    halo_frac  fraction of stars that get an oversized soft halo, mimicking
               the bloom of a bright star in a long exposure.
    """
    rng = rng or np.random.default_rng(7)
    spin = phase * 2.0 * math.pi * 0.16 + arm.phase_offset

    n = arm.stars

    # ---- sample along the arm, weighted by the clumpy density ------------
    # Cached on the arm: the star TABLE is a property of the galaxy, not of the
    # frame. Re-sampling per frame makes every star teleport each tick, which
    # reads as shimmer rather than rotation.
    if getattr(arm, "_star_table", None) is None or arm._star_table[0] != n:
        t = np.linspace(0.0, 1.0, 4000)
        dens = arm.density_at(t)
        p = dens / dens.sum()
        tt = np.sort(rng.choice(t, size=n, p=p))
        # freeze the remaining per-star randomness too
        mag = rng.random(n)
        jitter = rng.normal(0, 0.55, n)
        outlier = rng.random(n) < 0.06
        out_scale = rng.uniform(1.6, 3.2, n)
        amp_rand = 0.35 + 0.65 * rng.random(n)
        cols = sample_colours(rng, n)
        arm._star_table = (n, tt, mag, jitter, outlier, out_scale,
                           amp_rand, cols)
    n, tt, mag, jitter, outlier, out_scale, amp_rand, cols = arm._star_table

    # ---- perpendicular scatter: thicker at the core, thinner at the rim ---
    base_x, base_y, rr = arm.point_at(tt, cx, cy, spin)

    # local normal, computed analytically from the spiral tangent
    # tangent direction of (r cos th, r sin th) with th ~ ln(1/r)
    th = arm.th0 + spin + arm.pitch * 2.0 * math.pi * np.log(
        arm.r_start / np.maximum(rr, 1e-6))
    # dr/dt and dth/dt
    k = arm.pitch * 2.0 * math.pi
    drdt = rr * math.log(arm.r_end / arm.r_start)
    dthdt = -k
    dxdt = drdt * np.cos(th) - rr * np.sin(th) * dthdt
    dydt = drdt * np.sin(th) + rr * np.cos(th) * dthdt
    ln = np.hypot(dxdt, dydt)
    ln[ln < 1e-9] = 1.0
    nx, ny = -dydt / ln, dxdt / ln

    wid = arm.width_at(tt)
    # gaussian scatter, but with occasional outliers far off the arm
    off = jitter * wid
    off[outlier] *= out_scale[outlier]
    px = base_x + nx * off
    py = base_y + ny * off

    # ---- star sizes: heavy tail ------------------------------------------
    # most stars small, a few conspicuously large
    size = np.where(
        mag < 0.72, rng.uniform(1.5, 2.8, n),            # faint majority
        np.where(mag < 0.94, rng.uniform(2.8, 4.8, n),   # medium
                 rng.uniform(4.8, 8.5, n)))              # bright few
    size = size * size_scale * (0.85 + 0.35 * tt)        # fatter near the core

    # ---- brightness: brighter at the core, modulated by the density ------
    amp = (0.30 + 0.95 * tt ** 1.2) * brightness
    amp = amp * amp_rand

    # ---- colour: sampled per star, with a warm bias toward the core ------
    if arm.warm_bias != 0:
        # push toward the warm end for stars near the core (older population)
        warm = np.array([1.00, 0.82, 0.56])
        m = (np.clip(tt, 0, 1) * arm.warm_bias)[:, None]
        cols = cols * (1 - m) + warm * m

    # ---- draw -------------------------------------------------------------
    Hh, Ww = buf.shape[:2]

    # underlay first: a soft, dim ribbon so the arm reads when downscaled
    if underlay > 0:
        for o in np.linspace(-1.0, 1.0, 3):
            w = underlay * 0.10 * (0.6 + 0.4 * np.sin(o * 2.0))
            F.line_add(buf,
                       (base_x + nx * wid * o) * s,
                       (base_y + ny * wid * o) * s,
                       (amp * w).astype(np.float32),
                       (0.95, 0.86, 0.70))

    # stars, bucketed by colour so line_add/blob_add can take one colour each
    q = np.round(cols * 8).astype(int)
    key = q[:, 0] * 100 + q[:, 1] * 10 + q[:, 2]
    order = np.argsort(key)
    key_s = key[order]
    bounds = np.nonzero(np.diff(key_s))[0] + 1
    groups = np.split(order, bounds)

    for g in groups:
        if len(g) == 0:
            continue
        c = tuple(float(v) for v in cols[g[0]])
        gx = px[g] * s
        gy = py[g] * s
        gs = size[g] * s
        ga = amp[g]

        # core dot
        for xi, yi, ri, ai in zip(gx, gy, gs, ga):
            if ri < 1.0:
                # sub-pixel stars: bilinear splat is cheaper and looks the same
                F.line_add(buf, np.array([xi, xi + 0.6]),
                           np.array([yi, yi + 0.6]),
                           np.array([ai * 1.4, ai * 1.4], dtype=np.float32), c)
            else:
                F.blob_add(buf, float(xi), float(yi), float(ri),
                           float(ai * 0.62), c)

    # ---- a few oversized halos -------------------------------------------
    if halo_frac > 0:
        m = max(1, int(n * halo_frac))
        idx = rng.choice(n, size=m, replace=False)
        for i in idx:
            F.blob_add(buf, float(px[i] * s), float(py[i] * s),
                       float(size[i] * s * 3.4),
                       float(amp[i] * 0.16),
                       tuple(float(v) for v in cols[i]))


def draw_core(buf, s, cx, cy, radius, phase,
              intensity=1.0, rng=None):
    """The bulge: a dense warm swarm, not a smooth gradient.

    A smooth gaussian reads as a light source. A bulge reads as a *crowd* of
    unresolved stars, so it is built from many overlapping small blobs with a
    strong central concentration, plus a very soft glow underneath to bind them.
    """
    rng = rng or np.random.default_rng(11)
    Hh, Ww = buf.shape[:2]

    pulse = 0.94 + 0.06 * math.sin(phase * 6.28)

    # soft binding glow (so gaps between stars do not look like holes)
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    px = xx / s - cx
    py = yy / s - cy
    rr = np.hypot(px, py)
    glow = (np.exp(-(rr / (radius * 0.16)) ** 2.0) * 0.34
            + np.exp(-(rr / (radius * 0.42)) ** 1.4) * 0.15
            + np.exp(-(rr / (radius * 0.95)) ** 1.0) * 0.05)
    glow = glow * pulse * intensity
    glow[rr > radius * 1.8] = 0.0
    for c in range(3):
        buf[..., c] += (glow * np.array([1.00, 0.86, 0.62])[c]).astype(np.float32)

    # the swarm
    n = 5200
    # radius distribution: strongly concentrated, heavy tail outward
    u = rng.random(n)
    rad = radius * (u ** 2.6)
    ang = rng.uniform(0, 2 * math.pi, n)
    sx = cx + rad * np.cos(ang)
    sy = cy + rad * np.sin(ang)

    # warmer and larger toward the centre
    cols = sample_colours(rng, n)
    warm = np.array([1.00, 0.80, 0.54])
    m = (1.0 - np.clip(rad / radius, 0, 1))[:, None] ** 1.3
    cols = cols * (1 - m) + warm * m

    size = rng.uniform(0.8, 2.2, n) * (0.7 + 1.3 * (1 - rad / max(radius, 1e-6)))
    amp = (0.14 + 0.62 * (1 - rad / max(radius, 1e-6)) ** 1.5) * intensity
    amp = amp * (0.4 + 0.6 * rng.random(n))

    q = np.round(cols * 8).astype(int)
    key = q[:, 0] * 100 + q[:, 1] * 10 + q[:, 2]
    order = np.argsort(key)
    key_s = key[order]
    bounds = np.nonzero(np.diff(key_s))[0] + 1
    groups = np.split(order, bounds)

    for g in groups:
        if len(g) == 0:
            continue
        c = tuple(float(v) for v in cols[g[0]])
        for i in g:
            ri = size[i] * s
            if ri < 1.0:
                F.line_add(buf, np.array([sx[i] * s, sx[i] * s + 0.6]),
                           np.array([sy[i] * s, sy[i] * s + 0.6]),
                           np.array([amp[i] * 1.3, amp[i] * 1.3],
                                    dtype=np.float32), c)
            else:
                F.blob_add(buf, float(sx[i] * s), float(sy[i] * s),
                           float(ri), float(amp[i] * 1.1), c)
