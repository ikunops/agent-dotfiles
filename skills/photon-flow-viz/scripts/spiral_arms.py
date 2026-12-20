# -*- coding: utf-8 -*-
"""
spiral_arms.py — the scene IS the arms. There is no node.

The correction
--------------
Everything before this treated the picture as "a node, plus lanes arriving at
it". That framing is what produced the pipe-impacting-a-swirl look, and no
amount of joining work fixes it, because the two things are drawn from
different curves by construction.

In the reference, both of these are false:

  · there is no disc with a boundary -- the core is a bright smear that turns
    into arms, nothing marks where the "node" ends
  · there are no lanes separate from the arms -- each arriving stream *is* one
    arm; follow any line inward and it spirals to the core, follow it outward
    and it leaves the frame

So this module stops modelling junctions. It models ARMS, and an arm is just a
single continuous spiral curve whose brightness, width and colour vary along
its length:

    outside the frame  ->  entering the picture as a stream
    curving inward     ->  the pitch tightens, width grows
    near the core      ->  merges into the bright smear

`Arm` owns one such curve. A scene is a list of arms plus a core. Lanes are no
longer an input; they are what the outer end of an arm looks like.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F


# --------------------------------------------------------------------------
# one arm
# --------------------------------------------------------------------------
class Arm:
    """A single continuous stream-to-core curve.

    The curve is defined in polar form from the core outward, which is what
    makes it impossible for the inward and outward halves to disagree:

        r(t)  = r_start * (r_end/r_start)^t        radius, outward -> inward
        th(t) = th0 + pitch * 2*pi * ln(...)       logarithmic spiral

    with a free perpendicular offset so several arms can be packed side by side
    without intersecting.

    Parameters
    ----------
    th0        angle at which this arm leaves the core
    pitch      turns per e-fold of radius. Larger = tighter winding.
    r_start    radius at the outer end (can exceed the frame)
    r_end      radius at which it reaches the core
    width      half-width at the outer end; grows inward
    color_lit  colour at the outer end
    color_in   colour near the core (typically hotter)
    """

    def __init__(self, th0, pitch=0.55, r_start=780.0, r_end=14.0,
                 width=7.0, color_lit=(1.0, 0.86, 0.62),
                 color_in=(1.0, 0.74, 0.40),
                 phase_offset=0.0, taper_in=0.16, taper_out=0.10):
        self.th0 = float(th0)
        self.pitch = float(pitch)
        self.r_start = float(r_start)
        self.r_end = float(r_end)
        self.width = float(width)
        self.color_lit = np.array(color_lit, dtype=np.float64)
        self.color_in = np.array(color_in, dtype=np.float64)
        self.phase_offset = float(phase_offset)
        self.taper_in = float(taper_in)
        self.taper_out = float(taper_out)

    def points(self, n=1400, cx=0.0, cy=0.0, spin=0.0):
        """Sample the arm. spin advances the whole curve (global rotation)."""
        t = np.linspace(0.0, 1.0, n)
        rr = self.r_start * (self.r_end / self.r_start) ** t
        th = self.th0 + spin + self.pitch * 2.0 * math.pi * np.log(
            self.r_start / rr)
        return cx + rr * np.cos(th), cy + rr * np.sin(th), t, rr

    def brightness(self, t):
        """Smooth along-length profile: fade in at the rim of frame, hot at core.

        Two tapers, both to exact zero, so neither end of the arm has a
        visible cap -- the outer end is already off-frame or fading, the inner
        end is buried in the core glow.
        """
        a_in = np.clip(t / max(1e-6, self.taper_out), 0.0, 1.0) ** 1.5
        a_out = np.clip((1.0 - t) / max(1e-6, self.taper_in), 0.0, 1.0) ** 0.9
        return a_in * a_out

    def width_profile(self, t):
        """Arms thicken toward the core, like real density waves."""
        return self.width * (0.35 + 1.65 * (t ** 1.35))


# --------------------------------------------------------------------------
# drawing
# --------------------------------------------------------------------------
def draw_arm(buf, s, arm, phase, cx=0.0, cy=0.0,
             amp=0.55, n=1400, filaments=3, grain=0.0, rng=None):
    """Draw one arm as a soft ribbon with interior filaments.

    `filaments` are sub-streams running inside the ribbon at slightly different
    radii -- they are what give a real spiral its layered, fibrous look rather
    than a single painted stroke. Each is part of the same Arm, so they can
    never drift out of alignment with it.
    """
    rng = rng or np.random.default_rng(1)
    spin = phase * 2.0 * math.pi * 0.18 + arm.phase_offset

    xs, ys, t, rr = arm.points(n=n, cx=cx, cy=cy, spin=spin)
    bright = arm.brightness(t)
    wid = arm.width_profile(t)

    # local normal
    dx = np.gradient(xs)
    dy = np.gradient(ys)
    ln = np.hypot(dx, dy)
    ln[ln < 1e-9] = 1.0
    nx, ny = -dy / ln, dx / ln

    # colour runs from cool at the outside to hot at the core
    mix = np.clip(t, 0.0, 1.0)
    # line_add wants one colour per call, so split into a few bands
    nb = 6

    # ---- main ribbon: several offset passes make a feathered cross-section
    offsets = np.linspace(-1.0, 1.0, 5)
    weights = np.exp(-(offsets ** 2) * 2.2)
    weights /= weights.sum()

    for oi, ow in zip(offsets, weights):
        ox = xs + nx * wid * oi
        oy = ys + ny * wid * oi
        for b in range(nb):
            i0 = int(b * (n - 1) / nb)
            i1 = int((b + 1) * (n - 1) / nb) + 1
            if i1 - i0 < 3:
                continue
            c = arm.color_lit * (1 - mix[i0]) + arm.color_in * mix[i0]
            w = amp * ow * bright[i0:i1]
            if w.max() < 1e-4:
                continue
            F.line_add(buf, ox[i0:i1] * s, oy[i0:i1] * s,
                       w.astype(np.float32), c.astype(np.float32))

    # ---- filaments: thinner streams riding inside the ribbon ------------
    for k in range(filaments):
        # each filament sits at its own fraction of the half-width and winds a
        # touch differently, so they cross without ever aligning
        frac = (k + 1) / (filaments + 1) * 2.0 - 1.0
        wsc = 1.0 + 0.06 * k
        fx = xs + nx * wid * frac * 0.72
        fy = ys + ny * wid * frac * 0.72

        # slow brightness beats along the arm
        beat = 0.62 + 0.38 * np.sin(t * (11.0 + 5.0 * k) + phase * 6.28 + k * 2.0)
        fw = amp * 0.42 * wsc * bright * beat

        for b in range(nb):
            i0 = int(b * (n - 1) / nb)
            i1 = int((b + 1) * (n - 1) / nb) + 1
            if i1 - i0 < 3:
                continue
            c = arm.color_lit * (1 - mix[i0]) + arm.color_in * mix[i0]
            if fw[i0:i1].max() < 1e-4:
                continue
            F.line_add(buf, fx[i0:i1] * s, fy[i0:i1] * s,
                       fw[i0:i1].astype(np.float32), c.astype(np.float32))

    # ---- optional grain: fine sparks along the arm ----------------------
    if grain > 0:
        m = int(n * grain)
        idx = rng.integers(0, n, m)
        for i in idx:
            w = amp * 0.5 * bright[i] * (0.4 + 0.6 * rng.random())
            if w < 1e-4:
                continue
            c = arm.color_lit * (1 - mix[i]) + arm.color_in * mix[i]
            F.blob_add(buf, float(xs[i]) * s, float(ys[i]) * s,
                       (0.9 + 1.2 * rng.random()) * s, float(w),
                       tuple(float(v) for v in c))


def draw_core(buf, s, cx, cy, radius, phase,
              color=(1.0, 0.88, 0.66), intensity=1.0):
    """The centre: a bright smear, no boundary.

    No ring, no disc edge -- just additive falloff, because any hard edge is
    what made the earlier version read as a badge sitting on top of the arms.
    """
    Hh, Ww = buf.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    px = xx / s - cx
    py = yy / s - cy
    rr = np.hypot(px, py)

    pulse = 0.92 + 0.08 * math.sin(phase * 6.28)

    # three scales, no discontinuity anywhere
    f = (np.exp(-(rr / (radius * 0.10)) ** 2.2) * 1.9
         + np.exp(-(rr / (radius * 0.30)) ** 1.5) * 0.72
         + np.exp(-(rr / (radius * 0.72)) ** 1.1) * 0.26)
    f = f * pulse * intensity
    f[rr > radius * 1.9] = 0.0

    for c in range(3):
        buf[..., c] += (f * color[c]).astype(np.float32)
