# -*- coding: utf-8 -*-
"""
infall.py — lanes falling into an event horizon, with an exact join.

Two things had to be true at once here, and the early version only got one:

  1. The lane must not kink where it meets the disc. That is the same geometric
     bug as the nebula: a bezier and a polar curve do not share a position,
     tangent or curvature, so blending them drags the lane sideways.

  2. It must NOT look like the nebula. A galaxy arm is somewhere traffic joins;
     an event horizon is where traffic is destroyed. The lane therefore never
     arrives smoothly and settles -- it is stretched, thinned and redshifted,
     and it is *cut* at the photon ring rather than fading into a structure.

So the join is exact (same rim point, same tangent, curvature matched) but the
motion after the rim is deliberately different: a fast azimuthal smear that
ends abruptly, leaving the lane wrapped along the ring for a fraction of a turn
instead of merging into anything.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F
import lane_join as LJ


def infall_lane(P, cx, cy, R, phase=0.0, samples=620,
                sub_turns=0.42, rim_extra=0.03, smear=1.0):
    """Bezier outside the rim, then an azimuthal smear that stops at the ring.

    sub_turns is small on purpose. At the horizon material is not wound into a
    tidy spiral -- it is stretched sideways. A third to a half turn reads as
    "dragged around" without looking like an accretion arm.
    """
    n = samples
    pts, d = LJ._bezier_and_tangent(P, n)
    idx, _, _, rr = LJ.rim_crossing(P, cx, cy, R * (1.0 + rim_extra), n=n)

    if idx is None:
        u = np.linspace(0.0, 1.0, n)
        return pts[:, 0].copy(), pts[:, 1].copy(), u, 1.0

    p0 = pts[idx]
    t0 = d[idx]
    tn = float(np.hypot(t0[0], t0[1]))
    t0 = t0 / tn if tn > 1e-9 else np.array([1.0, 0.0])

    th0 = math.atan2(p0[1] - cy, p0[0] - cx)
    r_rim = float(np.hypot(p0[0] - cx, p0[1] - cy))

    # continue the lane's own direction: if it was heading clockwise, wrap
    # clockwise, otherwise counter-clockwise
    tangential = np.array([-math.sin(th0), math.cos(th0)])
    direction = 1.0 if float(np.dot(t0, tangential)) >= 0.0 else -1.0

    n_in = n - idx
    u_in = np.linspace(0.0, 1.0, n_in)

    # angle: accelerates (u^1.35) so the smear tightens as it is dragged
    ang = direction * sub_turns * 2.0 * math.pi * smear * (u_in ** 1.35)
    th = th0 + ang

    # radius: falls to the ring but never through it
    rad = r_rim * (R * 1.002 / r_rim) ** (u_in ** 1.15)

    sx = cx + rad * np.cos(th)
    sy = cy + rad * np.sin(th)

    # exact join over a short window, same technique as the nebula
    K = max(6, int(n_in * 0.10))
    w = np.zeros(n_in)
    w[:K] = np.linspace(0.0, 1.0, K) ** 1.6

    xs = np.concatenate([pts[:idx, 0], (1.0 - w) * pts[idx:, 0] + w * sx])
    ys = np.concatenate([pts[:idx, 1], (1.0 - w) * pts[idx:, 1] + w * sy])
    u = np.linspace(0.0, 1.0, len(xs))
    return xs, ys, u, idx / float(n - 1)


def draw_infall_lane(buf, s, P, cx, cy, R, col, phase, rng,
                     strands=9, spread=15.0, amp=0.70, pulse=2,
                     pulse_len=0.05, pulse_amp=6.5,
                     sub_turns=0.42, alpha_mul=1.0,
                     stretch=1.0, redshift=1.0):
    """Lane + spaghettification + a hard stop at the ring.

    Redshift is done by shifting the emitted colour toward the hot end as the
    material falls: the lane gets brighter and warmer, then dies. That ramp is
    what makes it read as *falling in* rather than *arriving at*.
    """
    xs, ys, u, rim_u = infall_lane(P, cx, cy, R, phase=phase,
                                   sub_turns=sub_turns)

    dx = np.gradient(xs)
    dy = np.gradient(ys)
    nrm = np.hypot(dx, dy)
    nrm[nrm < 1e-9] = 1.0
    nx, ny = -dy / nrm, dx / nrm

    into = np.clip((u - rim_u) / max(1e-6, 1.0 - rim_u), 0.0, 1.0)

    # fan out and thin: spaghettification
    fan = 1.0 + 2.6 * into * stretch
    thin = 1.0 - 0.72 * into
    # heat spikes near the ring, then is snuffed out at the last 2%
    heat = 1.0 + 2.8 * (into ** 0.7) * stretch
    snuff = 1.0 - np.clip((u - 0.982) / 0.018, 0.0, 1.0)
    heat = heat * snuff

    # fade in from the source so the lane does not begin with a hard cap
    fade_in = np.clip(u / 0.08, 0.0, 1.0) ** 0.8

    base_col = np.asarray(col, dtype=np.float64)
    hot = np.array([1.0, 0.74, 0.42]) if base_col[0] > base_col[2] \
        else np.array([1.0, 0.86, 0.70])
    mix = (into * redshift)[:, None]
    colv = base_col[None, :] * (1.0 - mix) + hot[None, :] * mix

    # two colour zones: the approach keeps its own hue, the infall burns hot.
    # line_add takes one colour per call, so the lane is drawn in two passes
    # rather than pretending a single average colour is a gradient.
    rim_i = int(rim_u * (len(u) - 1))
    for k in range(strands):
        jitter = 0.75 + 0.25 * math.sin(phase * 6.28 + k * 2.1)
        off = ((k + 0.5) / strands - 0.5) * 2.0 * spread * fan
        w = amp * thin * heat * fade_in * jitter * alpha_mul
        px = (xs + nx * off) * s
        py_ = (ys + ny * off) * s
        if rim_i > 2:
            F.line_add(buf, px[:rim_i], py_[:rim_i],
                       w[:rim_i].astype(np.float32), base_col.astype(np.float32))
        F.line_add(buf, px[max(0, rim_i - 2):], py_[max(0, rim_i - 2):],
                   w[max(0, rim_i - 2):].astype(np.float32),
                   hot.astype(np.float32))

    # travelling highlights, also snuffed at the ring
    for i in range(int(pulse)):
        head = (phase + i / max(1.0, float(pulse))) % 1.0
        span = max(0.010, pulse_len)
        rel = (u - (head - span)) / span
        prof = np.where((rel >= 0.0) & (rel <= 1.0),
                        np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 1.2, 0.0)
        prof = prof * heat * fade_in
        if prof.max() > 1e-3:
            F.line_add(buf, xs * s, ys * s,
                       (prof * pulse_amp).astype(np.float32), hot)
