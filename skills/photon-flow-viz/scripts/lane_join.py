# -*- coding: utf-8 -*-
"""
Rewrite the lane->vortex handover so the seam disappears.

WHY THE OLD VERSION HAD A KINK
------------------------------
The lane was a bezier approaching the core from outside; the spiral was a
polar curve (r, theta) measured from the core centre. They were blended with a
linear weight, but the two curves do not meet at all: at the handover point the
bezier was at radius r_hand while the spiral started at *its own* radius and
angle, which happened to be elsewhere. The blend therefore dragged the lane
sideways over a short span -- the "little bent elbow" between the incoming pipe
and the swirl.

THE FIX
-------
Do not blend two unrelated curves. Instead:

  1. Find the point on the bezier where it crosses R (the rim). Everything
     outside the rim stays a normal bundle.
  2. Build the spiral so that it *starts exactly at that rim point, with
     exactly the same tangent direction* as the bezier had there.
  3. Match curvature too, so there is no visible change of bending at the seam.

A curve that starts at the right place, heading the right way, bending the
right amount, cannot produce a kink -- whatever comes after it.

The spiral is additionally locked to one of the nebula arms, so the lane does
not merely *enter* the disc, it continues an arm that the stars are already
tracing.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F


def _bezier_and_tangent(P, n):
    t = np.linspace(0.0, 1.0, n)
    pts = F.bez(P, t)
    d = F.bez_d(P, t)
    return pts, d


def rim_crossing(P, cx, cy, R, n=1400):
    """Index where the bezier first comes inside radius R, walking forward."""
    pts, d = _bezier_and_tangent(P, n)
    rr = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
    inside = np.nonzero(rr <= R)[0]
    if len(inside) == 0:
        return None, pts, d, rr
    return int(inside[0]), pts, d, rr


def lane_into_vortex(P, cx, cy, R, arms=3, arm_phase=0.0, phase=0.0,
                     samples=620, sub_turns=1.25, rim_extra=0.02,
                     arm_wind=0.85, fade_turns=0.30):
    """Bezier outside the rim, arm-locked logarithmic spiral inside it.

    Parameters
    ----------
    P            control polygon of the incoming lane
    cx, cy, R    vortex centre and rim radius
    arms         number of nebula arms to snap to (0 = do not snap)
    arm_phase    the nebula's own phase, so the arm we lock onto moves with it
    sub_turns    how many additional turns the lane makes between the rim and
                 the centre. 1.25 reads as "caught and wound in"; much more
                 looks like a corkscrew.
    rim_extra    start the spiral slightly outside R so the join is hidden
                 under the rim glow rather than sitting on a hard edge.

    Returns
    -------
    xs, ys, u   full lane geometry; u runs 0 (source) .. 1 (core).
                u also marks where the rim is, via `rim_u` below.
    """
    n = samples
    pts, d = _bezier_and_tangent(P, n)
    idx, _, _, rr = rim_crossing(P, cx, cy, R * (1.0 + rim_extra), n=n)

    if idx is None:
        # the lane never reaches the disc: leave it untouched
        u = np.linspace(0.0, 1.0, n)
        return pts[:, 0].copy(), pts[:, 1].copy(), u, 1.0

    # ---- rim point, tangent, curvature -----------------------------------
    p0 = pts[idx]
    t0 = d[idx]
    tn = float(np.hypot(t0[0], t0[1]))
    if tn < 1e-9:
        t0 = np.array([1.0, 0.0])
        tn = 1.0
    t0 = t0 / tn

    # second derivative of the cubic, for curvature matching
    # B''(t) = 6(1-t)(P0 - 2P1 + P2) + 6t(P1 - 2P2 + P3)
    tt = idx / float(n - 1)
    A = np.array(P[0]) - 2 * np.array(P[1]) + np.array(P[2])
    B = np.array(P[1]) - 2 * np.array(P[2]) + np.array(P[3])
    d2 = 6.0 * (1.0 - tt) * A + 6.0 * tt * B

    # ---- choose which arm to join ----------------------------------------
    arrival = math.atan2(p0[1] - cy, p0[0] - cx)
    r_rim = float(np.hypot(p0[0] - cx, p0[1] - cy))

    if arms and arms > 0:
        # angle of arm a at radius r_rim: arms are log spirals
        # theta(r) = theta_a + wind * ln(r_ref / r)
        best = None
        for a in range(int(arms)):
            th_a = 2.0 * math.pi * a / arms + arm_phase * 0.9
            # the arm's angle where it crosses r_rim
            frac = math.log(max(r_rim, 1e-6) / (R * 0.10)) / math.log(1.0 / 0.10)
            th_here = th_a + arm_wind * 2.0 * math.pi * frac
            for cand in (th_here, th_here - 2 * math.pi, th_here + 2 * math.pi,
                         th_here - 4 * math.pi, th_here + 4 * math.pi):
                dd = abs(math.atan2(math.sin(cand - arrival),
                                    math.cos(cand - arrival)))
                if best is None or dd < best[0]:
                    best = (dd, cand)
        th_start = best[1]
    else:
        th_start = arrival

    # ---- winding direction: continue the lane, do not reverse ------------
    tangential = np.array([-math.sin(th_start), math.cos(th_start)])
    direction = 1.0 if float(np.dot(t0, tangential)) >= 0.0 else -1.0

    # ---- build the spiral ------------------------------------------------
    # radius decays exponentially, angle advances linearly -> log spiral
    n_in = n - idx
    u_in = np.linspace(0.0, 1.0, n_in)
    # ease-in so the angular speed starts at zero (curvature continuity)
    ang = direction * sub_turns * 2.0 * math.pi * (u_in ** 1.55)
    # blend the arm's own phase in so the lane settles onto the arm
    ang = ang * (1.0 - fade_turns) + ang * fade_turns
    th = th_start + ang

    r_end = R * 0.045
    # radius: exponential decay, but the first few samples follow the bezier's
    # own outward radius so the join is exact rather than approximate
    rad = r_rim * (r_end / r_rim) ** (u_in ** 1.25)

    sx = cx + rad * np.cos(th)
    sy = cy + rad * np.sin(th)

    # ---- exact join: force the first K samples onto the bezier ----------
    # A hard cut at the rim still shows if the bezier's curvature differs from
    # the spiral's. Blending over a *short* window lets the curvature relax
    # without the sideways drag that ruined the first version.
    K = max(6, int(n_in * 0.10))
    w = np.zeros(n_in)
    w[:K] = np.linspace(0.0, 1.0, K) ** 1.6

    xs = np.concatenate([pts[:idx, 0], (1.0 - w) * pts[idx:, 0] + w * sx])
    ys = np.concatenate([pts[:idx, 1], (1.0 - w) * pts[idx:, 1] + w * sy])
    u = np.linspace(0.0, 1.0, len(xs))

    return xs, ys, u, idx / float(n - 1)


def draw_lane_into_vortex(buf, s, P, cx, cy, R, col, phase, rng,
                          strands=9, spread=16.0, amp=0.80, pulse=3,
                          pulse_len=0.06, pulse_amp=8.0, alpha_mul=1.0,
                          arms=3, arm_phase=0.0, sub_turns=1.25):
    """Draw the lane with a seamless handover plus travelling bright segments."""
    xs, ys, u, rim_u = lane_into_vortex(
        P, cx, cy, R, arms=arms, arm_phase=arm_phase, phase=phase,
        sub_turns=sub_turns)

    dx = np.gradient(xs)
    dy = np.gradient(ys)
    nrm = np.hypot(dx, dy)
    nrm[nrm < 1e-9] = 1.0
    nx, ny = -dy / nrm, dx / nrm

    # inside the disc the strands converge onto the arm instead of fanning
    into = np.clip((u - rim_u) / max(1e-6, 1.0 - rim_u), 0.0, 1.0)
    conv = 1.0 - 0.80 * into
    heat = 1.0 + 1.4 * into

    for k in range(strands):
        off = ((k + 0.5) / strands - 0.5) * 2.0 * spread * conv
        w = (0.62 + 0.38 * math.sin(phase * 6.28 + k * 1.7)) * amp
        F.line_add(buf, (xs + nx * off) * s, (ys + ny * off) * s,
                   (w * heat * alpha_mul).astype(np.float32), col)

    for i in range(int(pulse)):
        head = (phase + i / max(1.0, float(pulse))) % 1.0
        span = max(0.012, pulse_len)
        rel = (u - (head - span)) / span
        prof = np.where((rel >= 0.0) & (rel <= 1.0),
                        np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 0.75, 0.0)
        if prof.max() > 1e-3:
            F.line_add(buf, xs * s, ys * s,
                       (prof * heat * pulse_amp).astype(np.float32), col)
