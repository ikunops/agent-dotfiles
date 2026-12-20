# -*- coding: utf-8 -*-
"""
accretion / ejection.

The idea
--------
A rotating galaxy has one rotation sense. Anything crossing its boundary should
obey it:

    inbound  (left)   matter falls in and winds UP with the spin
    outbound (right)  matter is flung out and UNWINDS against it

Before this, both sides did the same thing -- a bezier that stopped dead at the
rim, so lanes read as pipes plugged into a ball. The red boxes marked exactly
that: a straight run butting into a disc.

What changes
------------
  · a single SPIN constant governs the core's arms and every lane
  · inbound lanes spiral inward, tightening, and their winding rate matches the
    core arms so they look like they are being taken up by them
  · outbound lanes start inside the core and unwind outward -- the slingshot
  · both use the same curvature-matched handover as lane_join so there is no
    elbow where the spiral meets the bezier

Semantically this maps cleanly onto the topology: clients accrete into the edge,
the edge throws requests out to the upstreams.
"""
import math

import numpy as np

import fibre as F


SPIN = 1.0          # +1 = counter-clockwise. Everything derives from this.


# --------------------------------------------------------------------------
# core arms
# --------------------------------------------------------------------------
def core_arms(buf, s, cx, cy, R, col, phase, arms=3, turns=0.85,
              amp=0.22, seed=0, sparks=1500):
    """Faint spiral structure inside the core, drawn as sparks.

    This used to be three continuous polylines. Over the bright nucleus that
    read as circular wires lying across a lamp, which is why it showed up as the
    arcs in the middle of the picture. Sparks give the same "there is rotation
    in here" cue without ever forming a visible line.
    """
    rng = np.random.default_rng(seed + 17)
    n = sparks
    a_idx = rng.integers(0, arms, n)
    t = rng.random(n) ** 0.85

    th0 = 2 * math.pi * a_idx / arms + phase * 6.283 * SPIN * 0.5
    # keep the arms well inside the rim; out at 1.0R they collect into a
    # visible ring of grit around the nucleus
    rr = R * (0.10 + 0.65 * t)
    th = th0 + SPIN * turns * 2 * math.pi * (1.0 - t) ** 1.2

    # scatter across the arm so no clean curve forms
    ta = rng.normal(0, 1, n) * R * 0.05
    thj = rng.normal(0, 1, n) * 0.06
    xs = cx + rr * np.cos(th + thj) - ta * np.sin(th)
    ys = cy + rr * np.sin(th + thj) + ta * np.cos(th)

    w = (np.clip(t / 0.25, 0, 1) ** 1.2 * np.clip((1 - t) / 0.55, 0, 1) ** 1.3)
    w = w * (0.35 + 0.65 * rng.random(n)) * amp
    size = rng.uniform(0.8, 1.9, n)

    for i in range(n):
        if w[i] < 2e-4:
            continue
        F.blob_add(buf, float(xs[i] * s), float(ys[i] * s),
                   float(size[i] * s), float(w[i]), col)


# --------------------------------------------------------------------------
# inbound: winds up as it falls
# --------------------------------------------------------------------------
def accrete_lane(P, cx, cy, R, sub_turns=1.15, rim_extra=0.04,
                 samples=640, capture=2.4):
    """Bezier outside the rim, then a spiral that tightens inward.

    P runs from the source (outside) to the rim. Everything inside R follows a
    logarithmic spiral in the core's rotation sense, so the lane looks drawn
    into the arms rather than aimed at a point.
    """
    n = samples
    t = np.linspace(0.0, 1.0, n)
    base = F.bez(P, t)
    d = F.bez_d(P, t)

    rr = np.hypot(base[:, 0] - cx, base[:, 1] - cy)
    # begin bending well outside the rim: this is the "capture" radius
    inside = np.nonzero(rr <= R * capture)[0]
    if len(inside) == 0:
        u = np.linspace(0, 1, n)
        return base[:, 0].copy(), base[:, 1].copy(), u, 1.0

    idx = int(inside[0])
    p0 = base[idx]
    t0 = d[idx]
    tn = float(np.hypot(t0[0], t0[1]))
    t0 = t0 / tn if tn > 1e-9 else np.array([1.0, 0.0])

    th0 = math.atan2(p0[1] - cy, p0[0] - cx)
    r0 = float(np.hypot(p0[0] - cx, p0[1] - cy))

    # continue the arrival direction so the join has no elbow
    tangential = np.array([-math.sin(th0), math.cos(th0)]) * SPIN
    direction = 1.0 if float(np.dot(t0, tangential)) >= 0.0 else -1.0

    n_in = max(8, n - idx)
    u_in = np.linspace(0.0, 1.0, n_in)
    # angle accelerates inward: it is being wound up
    ang = direction * sub_turns * 2 * math.pi * (u_in ** 1.45)
    th = th0 + ang
    # stop well short of the centre: deeper than this and the lane is
    # drawing a bright arc across the middle of the glow
    rad = r0 * (R * 0.34 / r0) ** (u_in ** 1.20)

    sx = cx + rad * np.cos(th)
    sy = cy + rad * np.sin(th)

    # Ramp the blend across the whole capture zone instead of snapping over a
    # short window, so the deflection is spread out in plain sight.
    w = np.clip(u_in / 0.55, 0.0, 1.0) ** 1.35

    xs = np.concatenate([base[:idx, 0], (1 - w) * base[idx:, 0] + w * sx])
    ys = np.concatenate([base[:idx, 1], (1 - w) * base[idx:, 1] + w * sy])
    return xs, ys, np.linspace(0.0, 1.0, len(xs)), idx / float(n - 1)


# --------------------------------------------------------------------------
# outbound: unwinds as it is flung
# --------------------------------------------------------------------------
def eject_lane(P, cx, cy, R, sub_turns=1.05, samples=640, escape=2.2):
    """Spiral out of the core, then continue along P to the upstream.

    P runs from the rim outward. The inner stretch is generated here as a
    spiral in the SAME rotation sense but unwinding outward, which is what makes
    it read as being thrown rather than sucked.
    """
    n = samples
    t = np.linspace(0.0, 1.0, n)
    base = F.bez(P, t)

    # stay on the spiral until well past the rim, so the unwinding is visible
    rr = np.hypot(base[:, 0] - cx, base[:, 1] - cy)
    outside = np.nonzero(rr >= R * escape)[0]
    if len(outside) == 0:
        u = np.linspace(0, 1, n)
        return base[:, 0].copy(), base[:, 1].copy(), u, 0.0

    idx = int(outside[0])
    p0 = base[idx]
    th0 = math.atan2(p0[1] - cy, p0[0] - cx)
    r0 = float(np.hypot(p0[0] - cx, p0[1] - cy))

    n_in = max(8, idx + 1)
    u_in = np.linspace(0.0, 1.0, n_in)

    # radius grows from near the centre out past the rim
    rad = R * 0.05 * (r0 / (R * 0.05)) ** (u_in ** 1.25)
    # and the angle unwinds as it goes: at the centre it is ahead by sub_turns
    th = th0 - SPIN * sub_turns * 2 * math.pi * (1.0 - u_in) ** 1.35

    sx = cx + rad * np.cos(th)
    sy = cy + rad * np.sin(th)

    # blend out across the escape zone rather than snapping at the rim
    w = np.clip((1.0 - u_in) / 0.45, 0.0, 1.0) ** 1.25

    xs_in = (1 - w) * base[:n_in, 0] + w * sx
    ys_in = (1 - w) * base[:n_in, 1] + w * sy

    xs = np.concatenate([xs_in, base[n_in:, 0]])
    ys = np.concatenate([ys_in, base[n_in:, 1]])
    if len(xs) < 2:                      # degenerate lane, do not crash
        return base[:, 0].copy(), base[:, 1].copy(), np.linspace(0, 1, n), 0.0
    return xs, ys, np.linspace(0.0, 1.0, len(xs)), idx / float(n - 1)


# --------------------------------------------------------------------------
# drawing
# --------------------------------------------------------------------------
def draw_flow(buf, s, xs, ys, u, col, phase, rng,
              particles=2200, spread=13.0, amp=0.55,
              comet=3, comet_amp=8.0, rim_u=0.5,
              streak=1.0, width_floor=0.30):
    """Draw a lane as drifting light dust.

    No fixed strand count, no fixed spacing: particles are scattered with a
    gaussian perpendicular offset and a random along-path position. The result
    has a direction but no visible lattice, which is what separates "flowing
    matter" from "ribbon cable".

    The short tangent-aligned segment on each particle provides the long
    exposure streak; its length scales with local speed so the flow visibly
    accelerates into the core.
    """
    n = len(xs)
    if n < 4:
        return

    d = np.gradient(np.column_stack([xs, ys]), axis=0)
    ln = np.hypot(d[:, 0], d[:, 1])
    ln[ln < 1e-9] = 1.0
    tx, ty = d[:, 0] / ln, d[:, 1] / ln
    nx, ny = -ty, tx

    # ---- scatter positions ----------------------------------------------
    idx = rng.integers(0, n, particles)
    uu = u[idx]

    # the stream is narrow at the source and opens up as it gets pulled in
    wid = spread * (width_floor + (1.0 - width_floor) * np.sin(np.pi * uu) ** 0.55)
    # a few percent sit far outside, which stops the edge looking ruled
    strays = rng.random(particles) < 0.035
    wid = np.where(strays, wid * rng.uniform(1.8, 3.4, particles), wid)

    off = rng.normal(0.0, 0.44, particles) * wid
    px = xs[idx] + nx[idx] * off
    py = ys[idx] + ny[idx] * off

    # ---- brightness ------------------------------------------------------
    tap = (np.clip(uu / 0.06, 0, 1) ** 1.1
           * np.clip((1.0 - uu) / 0.08, 0, 1) ** 0.9)
    near = np.exp(-((uu - rim_u) / 0.20) ** 2)
    heat = 1.0 + 1.1 * near
    # dust that has fallen inside the glow has already been absorbed
    absorbed = np.clip((rim_u + 0.08 - uu) / 0.16, 0.0, 1.0) ** 0.8

    base = amp * (0.20 + 0.80 * rng.random(particles) ** 0.8)
    b = base * tap * heat * absorbed

    # ---- size: mostly tiny, a few conspicuous ----------------------------
    sz = rng.uniform(0.75, 1.9, particles)
    big = rng.random(particles) < 0.05
    sz = np.where(big, sz * rng.uniform(2.0, 3.6, particles), sz)

    # ---- streak length grows with speed ---------------------------------
    speed = 1.0 + 2.2 * np.clip((uu - 0.35) / 0.65, 0.0, 1.0)
    tl = streak * sz * speed * 0.9

    # ---- draw ------------------------------------------------------------
    # faint continuous thread: without it the dust reads as disconnected
    # patches and the eye loses which client the stream belongs to.
    # NOTE: this runs along the PATH (length n), not along the particle list,
    # so its taper must be built from u, not from the per-particle tap.
    tap_path = (np.clip(u / 0.06, 0, 1) ** 1.1
                * np.clip((1.0 - u) / 0.08, 0, 1) ** 0.9)
    # a thread drawn over the core reads as a wire across a lamp, so it is
    # faded out from the rim inward and never reaches the bright middle
    fade_core = np.clip((rim_u + 0.10 - u) / 0.18, 0.0, 1.0)
    heat_path = 1.0 + 1.1 * np.exp(-((u - rim_u) / 0.20) ** 2)
    thread = amp * 0.055 * tap_path * heat_path * fade_core
    if thread.max() > 1e-4:
        F.line_add(buf, xs * s, ys * s, thread.astype(np.float32), col)

    for i in range(particles):
        bi = float(b[i])
        if bi < 2e-4:
            continue
        xi = float(px[i] * s)
        yi = float(py[i] * s)
        li = float(tl[i] * s)
        txi = float(tx[idx[i]])
        tyi = float(ty[idx[i]])

        if li < 1.4:
            F.blob_add(buf, xi, yi, float(sz[i] * s), bi, col)
        else:
            # a short tangent segment reads as motion blur, not as a wire
            F.line_add(buf,
                       np.array([xi - txi * li * 0.5, xi + txi * li * 0.5]),
                       np.array([yi - tyi * li * 0.5, yi + tyi * li * 0.5]),
                       np.array([bi, bi], dtype=np.float32), col)

    # ---- a handful of bright comets riding the flow ----------------------
    for i in range(int(comet)):
        head = (phase + i / max(1.0, float(comet))) % 1.0
        span = 0.045
        sel = np.nonzero((u >= head - span) & (u <= head))[0]
        if len(sel) == 0:
            continue
        # fade along the tail so the head is the bright end
        f = (u[sel] - (head - span)) / span
        w = (np.sin(np.pi * np.clip(f, 0, 1)) ** 0.9) * comet_amp
        F.line_add(buf, xs[sel] * s, ys[sel] * s, w.astype(np.float32), col)


