# -*- coding: utf-8 -*-
"""
lane_to_arm.py — the lane does not "join" the arm, it gradually BECOMES it.

The remaining defect
--------------------
After fixing the geometric kink, the lanes still looked like pipes lying next to
a galaxy. The reason is not curvature. It is *identity*: for their whole outer
length they have a constant width, constant brightness and a hard silhouette,
and then somewhere near the disc they are supposed to be "inside" the arm.

Real accretion streams do not work like that. Material falling toward a galaxy
thins out and dims as it spreads -- you lose track of it long before it reaches
the disc, and when you next notice it, it is indistinguishable from the arm.

So the fix is to make the lane FADE OUT as it dissolves, with three coupled
changes along its length:

    width     starts as a bundle, fans out, then converges to the arm width
    opacity   peaks in the middle, goes to ~0 at the very end
    heat      rises into the disc, but the segment is dimmer there because it
              has spread out, not because it got absorbed

The lane therefore never has a visible terminus. It simply stops being
distinguishable from the arm, which is exactly what the eye needs.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F
import lane_join as LJ


def dissolve_profile(u, rim_u, spread_u=0.55):
    """Width, opacity and heat along a lane that dissolves into an arm.

    u        normalised distance, 0 = source, 1 = core
    rim_u    where the lane crosses into the disc
    """
    u = np.asarray(u, dtype=np.float64)

    # width: narrow at source, widest just before the disc, then the arm width
    w = 1.0 + 1.5 * np.clip((u - 0.15) / max(1e-6, rim_u - 0.15), 0.0, 1.0) ** 1.4
    after = np.clip((u - rim_u) / max(1e-6, 1.0 - rim_u), 0.0, 1.0)
    w = w * (1.0 - 0.55 * after)

    # opacity: full through the middle, collapsing at the very end so no
    # terminus is visible
    op = np.ones_like(u)
    head = np.clip(u / 0.10, 0.0, 1.0) ** 0.8             # fade in from source
    op *= head
    tail = 1.0 - np.clip((u - 0.965) / 0.035, 0.0, 1.0)   # die at the core
    op *= tail

    # heat: brighter as it approaches, but compensated for having spread out
    heat = 1.0 + 0.9 * np.clip(u / max(1e-6, rim_u), 0.0, 1.0)
    heat = heat / (1.0 + 0.35 * np.clip(after, 0.0, 1.0))

    return w, op, heat


def draw_dissolving_lane(buf, s, P, cx, cy, R, col, phase, rng,
                         strands=11, spread=15.0, amp=0.75, pulse=2,
                         pulse_len=0.05, pulse_amp=6.0,
                         arms=2, arm_phase=0.0, sub_turns=1.30,
                         alpha_mul=1.0, heat_mul=1.0):
    """A lane that stops being a line before it reaches the arm."""
    xs, ys, u, rim_u = LJ.lane_into_vortex(
        P, cx, cy, R, arms=arms, arm_phase=arm_phase, phase=phase,
        sub_turns=sub_turns)

    dx = np.gradient(xs)
    dy = np.gradient(ys)
    nrm = np.hypot(dx, dy)
    nrm[nrm < 1e-9] = 1.0
    nx, ny = -dy / nrm, dx / nrm

    wid, op, heat = dissolve_profile(u, rim_u)
    # the strands also converge, so the bundle reads as one thread near the arm
    conv = 1.0 / np.maximum(wid, 0.35)

    for k in range(strands):
        # per-strand phase so the bundle shimmers without pulsing as a mass
        jitter = 0.75 + 0.25 * math.sin(phase * 6.28 + k * 2.1)
        off = ((k + 0.5) / strands - 0.5) * 2.0 * spread * wid * conv
        w = amp * op * heat * jitter * alpha_mul
        F.line_add(buf, (xs + nx * off) * s, (ys + ny * off) * s,
                   w.astype(np.float32), col)

    # few, dim travelling highlights: bright comets would re-introduce the
    # "discrete object" read that we are trying to remove
    for i in range(int(pulse)):
        head = (phase + i / max(1.0, float(pulse))) % 1.0
        span = max(0.010, pulse_len)
        rel = (u - (head - span)) / span
        prof = np.where((rel >= 0.0) & (rel <= 1.0),
                        np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 1.4, 0.0)
        prof = prof * op * heat_mul
        if prof.max() > 1e-3:
            F.line_add(buf, xs * s, ys * s,
                       (prof * pulse_amp).astype(np.float32), col)
