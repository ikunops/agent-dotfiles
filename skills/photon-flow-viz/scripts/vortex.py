# -*- coding: utf-8 -*-
"""
vortex.py — nodes as vortices, and lanes that get absorbed by them.

The problem this solves
-----------------------
In the first version a node was a disc and a lane was a bezier that stopped at
the disc's edge. Two coordinate systems, two visual languages: the lane arrives,
the node spins, and nothing connects them. The eye reads "a line pointing at a
circle", not "traffic entering a machine".

The fix is not to draw the node prettier. It is to make the *lane itself*
change form on approach: outside the radius it is a straight-ish bundle, and
inside it becomes a logarithmic spiral winding toward the core. Because the
spiral is generated with the same function that draws the node's arms, the
incoming traffic ends up riding the arms. The seam disappears because there
isn't one.

Two node styles, deliberately different in physics:

    nebula      a spiral galaxy. Arms of stars, bright core, rotation visible
                as the arms brighten in a travelling wave. Traffic spirals in
                along the arm and merges with it.

    blackhole   an event horizon. Dark disc, thin photon ring, accretion disk
                seen nearly edge-on with Doppler beaming (one side brighter).
                Traffic does not spiral in gently; it is stretched
                azimuthally and redshifted as it falls, so lanes smear into
                arcs before crossing the ring.

Both expose the same interface so a scene can mix them.
"""
from __future__ import annotations

import math

import numpy as np

import fibre as F


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------
def blobs(arr, x, y, r, amp, col, r_max=9.0):
    """Additive gaussian dots, vectorised.

    fibre.blob_add() takes scalars and builds a sprite per call; for the
    thousands of stars in a nebula arm that is far too slow. This splats them in
    one pass using a single precomputed kernel, binned by integer radius.

    x, y, r, amp are equal-length arrays. r is clamped to r_max so the kernel
    table stays small.
    """
    x = np.asarray(x, dtype=np.float64).ravel()
    y = np.asarray(y, dtype=np.float64).ravel()
    r = np.clip(np.asarray(r, dtype=np.float64).ravel(), 0.7, r_max)
    amp = np.asarray(amp, dtype=np.float64).ravel()
    if amp.size == 1:
        amp = np.full(x.shape, float(amp.reshape(())), dtype=np.float64)
    if r.size == 1:
        r = np.full(x.shape, float(r.reshape(())), dtype=np.float64)
    H, W = arr.shape[:2]
    c = np.asarray(col, dtype=np.float32)

    # integer radii present -> precompute one kernel per radius
    radii = np.unique(np.round(r).astype(np.int64))
    flat = arr.reshape(-1, 3)

    for rd in radii:
        sel = np.round(r).astype(np.int64) == rd
        if not sel.any():
            continue
        rr = int(rd)
        ax = np.arange(-rr, rr + 1, dtype=np.float32)
        k = np.exp(-(ax[:, None] ** 2 + ax[None, :] ** 2) / (rr * rr * 0.42))
        k = k.astype(np.float32)
        xs = np.round(x[sel]).astype(np.int64)
        ys = np.round(y[sel]).astype(np.int64)
        ws = amp[sel].astype(np.float32)
        for i in range(len(xs)):
            x0 = xs[i] - rr
            y0 = ys[i] - rr
            x1 = x0 + k.shape[1]
            y1 = y0 + k.shape[0]
            if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
                continue
            kx0 = max(0, -x0)
            ky0 = max(0, -y0)
            sx0 = max(0, x0)
            sy0 = max(0, y0)
            sx1 = min(W, x1)
            sy1 = min(H, y1)
            sub = k[ky0:ky0 + (sy1 - sy0), kx0:kx0 + (sx1 - sx0)] * ws[i]
            np.add.at(flat, (np.arange(sy0, sy1)[:, None] * W +
                             np.arange(sx0, sx1)[None, :]).ravel(),
                      (sub[:, :, None] * c[None, None, :]).reshape(-1, 3))


def log_spiral(cx, cy, r_in, r_out, theta0, wind, n=420, direction=1.0):
    """Points along a logarithmic spiral, from r_out down to r_in.

    Radius decays exponentially and the angle advances linearly, which is what
    gives the arm its characteristic tightening toward the core.
    """
    t = np.linspace(0.0, 1.0, n)
    rr = r_out * (r_in / max(r_out, 1e-6)) ** t
    th = theta0 + direction * wind * 2.0 * math.pi * t
    return cx + rr * np.cos(th), cy + rr * np.sin(th)


def blend_toward(points, target, t):
    """Pull a polyline toward a point by fraction t (0=unchanged, 1=at target)."""
    p = np.asarray(points, dtype=np.float64)
    tgt = np.asarray(target, dtype=np.float64)
    w = np.asarray(t, dtype=np.float64)
    if w.ndim == 1:
        w = w[:, None]
    return p * (1.0 - w) + tgt * w


# --------------------------------------------------------------------------
# lane -> vortex absorptio
# --------------------------------------------------------------------------
def absorbed_lane(P, cx, cy, R, phase=0.0, samples=520,
                  wind=0.62, tail_frac=0.38, r_end=6.0,
                  swirl=1.0, snap_arms=0, snap_phase=0.0, r_hand_frac=0.98):
    """Turn a bezier into a lane whose last stretch spirals into a vortex.

    P           control polygon (4 points) of the incoming lane
    cx, cy, R   the vortex centre and its visual radius
    tail_frac   how much of the lane (in arc length, from the far end) becomes
                spiral. 0.38 means the outer 62% stays a normal bundle and the
                inner 38% coils in.
    wind        how many extra turns the spiral adds. 0.62 is roughly a bit
                more than a half turn -- enough to read as "caught by the
                rotation" without looking like a corkscrew.
    swirl       multiplier on the winding, animated by the caller if desired.
    snap_arms   if > 0, the lane locks onto the nearest one of N nebula arms
                instead of using its own arrival angle. Without this the lane
                coils along a spiral the arms know nothing about, and the two
                curves cross each other instead of merging -- which is exactly
                what "the line and the node look like separate objects" means.
    r_hand_frac fraction of R at which the spiral begins; 0.98 puts the
                handover right at the rim so the lane visibly enters the arms.

    Returns (xs, ys, u) where u is the normalised distance along the whole
    lane (0 at the source, 1 at the core), so particles and tapers keep working.
    """
    t = np.linspace(0.0, 1.0, samples)
    base = F.bez(P, t)                       # (samples, 2)
    xs, ys = base[:, 0].copy(), base[:, 1].copy()

    u = np.linspace(0.0, 1.0, samples)
    start = 1.0 - tail_frac

    # where the straight part hands over to the spiral
    hi = int(start * (samples - 1))
    hand = base[hi]
    arrival = math.atan2(hand[1] - cy, hand[0] - cx)

    if snap_arms and snap_arms > 0:
        # pick the arm whose angle at this radius is closest to the arrival
        # angle, then overwrite theta0 with that arm's *true* angle there
        best, best_d = arrival, 1e9
        for a in range(int(snap_arms)):
            th_arm = 2.0 * math.pi * a / snap_arms + snap_phase * 0.9
            # arms wind as they descend; compare at the handover radius
            wind_a = 0.85
            th_here = th_arm + wind_a * 2.0 * math.pi
            for cand in (th_here, th_here - 2 * math.pi, th_here + 2 * math.pi,
                         th_here - 4 * math.pi, th_here + 4 * math.pi):
                d = abs(math.atan2(math.sin(cand - arrival),
                                   math.cos(cand - arrival)))
                if d < best_d:
                    best_d, best = d, cand
        theta0 = best
        # the lane now follows the arm's own winding rate so the curves coincide
        wind_eff = 0.85
    else:
        theta0 = arrival
        wind_eff = wind

    # choose the winding direction that keeps the lane going forward rather
    # than doubling back on itself
    d_in = base[-1] - base[-2] if len(base) > 1 else np.array([1.0, 0.0])
    tang = np.array([-math.sin(theta0), math.cos(theta0)])
    direction = 1.0 if float(np.dot(d_in, tang)) >= 0.0 else -1.0

    # radius at the handover point, then spiral inward from there
    r_hand = max(float(np.hypot(hand[0] - cx, hand[1] - cy)), R * r_hand_frac)

    for i in range(samples):
        if u[i] <= start:
            continue
        s = (u[i] - start) / tail_frac           # 0..1 inside the tail
        # ease so the lane leaves the bezier smoothly instead of snapping
        e = s * s * (3.0 - 2.0 * s)
        rr = r_hand * (r_end / r_hand) ** e
        th = theta0 + direction * (wind_eff * swirl) * 2.0 * math.pi * e
        # blend position so the first few steps continue the incoming curve
        sx = cx + rr * math.cos(th)
        sy = cy + rr * math.sin(th)
        w = min(1.0, s * 3.2)                    # fast blend-in, then pure spiral
        xs[i] = (1.0 - w) * base[i, 0] + w * sx
        ys[i] = (1.0 - w) * base[i, 1] + w * sy

    return xs, ys, u


def draw_absorbed(buf, s, P, cx, cy, R, col, phase, rng,
                  strands=9, spread=16.0, amp=0.30, pulse=3,
                  pulse_len=0.06, pulse_amp=5.0, alpha_mul=1.0,
                  **abs_kw):
    """Draw a lane that spirals into a vortex, with travelling bright segments.

    The brightness ramps up as the lane enters the vortex: traffic gets denser
    and hotter before it is swallowed, which is what sells the "pulled in" read
    rather than a line simply ending.
    """
    xs, ys, u = absorbed_lane(P, cx, cy, R, phase=phase, **abs_kw)

    # bundle: offset copies perpendicular to the local direction
    dx = np.gradient(xs)
    dy = np.gradient(ys)
    nrm = np.hypot(dx, dy)
    nrm[nrm < 1e-9] = 1.0
    nx, ny = -dy / nrm, dx / nrm

    # strands converge as they approach the core
    conv = 1.0 - 0.72 * np.clip((u - 0.62) / 0.38, 0.0, 1.0)
    # heat: brighter near the vortex mouth
    heat = 1.0 + 1.7 * np.clip((u - 0.58) / 0.42, 0.0, 1.0)

    for k in range(strands):
        off = ((k + 0.5) / strands - 0.5) * 2.0 * spread * conv
        w = (0.55 + 0.45 * math.sin(phase * 6.28 + k * 1.7)) * amp
        F.line_add(buf, (xs + nx * off) * s, (ys + ny * off) * s,
                   (w * heat * alpha_mul).astype(np.float32), col)

    # travelling bright segments along the bundle
    for i in range(int(pulse)):
        head = (phase + i / max(1.0, float(pulse))) % 1.0
        span = max(0.012, pulse_len)
        rel = (u - (head - span)) / span
        prof = np.where((rel >= 0.0) & (rel <= 1.0),
                        np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 0.75, 0.0)
        prof = prof * heat
        if prof.max() > 1e-3:
            F.line_add(buf, xs * s, ys * s,
                       (prof * pulse_amp).astype(np.float32), col)


def draw_infall(buf, s, P, cx, cy, R, col, phase, rng,
                strands=9, spread=16.0, amp=0.85, pulse=3,
                pulse_len=0.06, pulse_amp=9.0, alpha_mul=1.0,
                stretch=1.0, spin=1.0):
    """Draw a lane being pulled into an event horizon.

    Different physics from `draw_absorbed`: a nebula arm is a place traffic
    *joins*, so the lane should curve in and merge. An event horizon is where
    matter is *destroyed*, so the lane must visibly come apart on the way in:

      · it stretches azimuthally (the tail wraps faster than the head)
      · the bundle fans out and thins as it is spaghettified
      · brightness ramps up right before the ring, then dies at the horizon

    The lane never crosses R. It stops at the photon ring and the last stretch
    is allowed to smear tangentially along it, because that is what the light
    in the reference images does.
    """
    samples = 560
    t = np.linspace(0.0, 1.0, samples)
    base = F.bez(P, t)
    xs = base[:, 0].copy()
    ys = base[:, 1].copy()
    u = np.linspace(0.0, 1.0, samples)

    start = 0.52                                   # where the pull begins
    hand = base[int(start * (samples - 1))]
    arrival = math.atan2(hand[1] - cy, hand[0] - cx)
    r_hand = max(float(np.hypot(hand[0] - cx, hand[1] - cy)), R * 1.35)

    for i in range(samples):
        if u[i] <= start:
            continue
        sfrac = (u[i] - start) / (1.0 - start)      # 0..1 through the pull
        e = sfrac ** 1.7                            # accelerate inward
        # radius: comes in to the ring, never past it
        rr = r_hand * (R * 1.008 / r_hand) ** e
        # angle: wraps faster and faster (azimuthal stretching)
        th = arrival + spin * 1.35 * math.pi * (sfrac ** 2.1)
        sx = cx + rr * math.cos(th)
        sy = cy + rr * math.sin(th)
        w = min(1.0, sfrac * 2.6)
        xs[i] = (1.0 - w) * base[i, 0] + w * sx
        ys[i] = (1.0 - w) * base[i, 1] + w * sy

    # local normal for the fan
    dx = np.gradient(xs)
    dy = np.gradient(ys)
    nrm = np.hypot(dx, dy)
    nrm[nrm < 1e-9] = 1.0
    nx, ny = -dy / nrm, dx / nrm

    # fan out and thin: spaghettification
    pull = np.clip((u - start) / (1.0 - start), 0.0, 1.0)
    fan = 1.0 + 2.4 * pull
    thin = 1.0 - 0.65 * pull
    heat = 1.0 + 2.6 * pull * stretch
    # brightness collapses right at the ring
    last = np.clip((u - 0.985) / 0.015, 0.0, 1.0)
    heat = heat * (1.0 - 0.9 * last)

    for k in range(strands):
        off = ((k + 0.5) / strands - 0.5) * 2.0 * spread * fan
        w = (0.55 + 0.45 * math.sin(phase * 6.28 + k * 1.7)) * amp
        F.line_add(buf, (xs + nx * off) * s, (ys + ny * off) * s,
                   (w * thin * heat * alpha_mul).astype(np.float32), col)

    for i in range(int(pulse)):
        head = (phase + i / max(1.0, float(pulse))) % 1.0
        span = max(0.012, pulse_len)
        rel = (u - (head - span)) / span
        prof = np.where((rel >= 0.0) & (rel <= 1.0),
                        np.sin(np.pi * np.clip(rel, 0.0, 1.0)) ** 0.75, 0.0)
        if prof.max() > 1e-3:
            F.line_add(buf, xs * s, ys * s,
                       (prof * heat * pulse_amp).astype(np.float32), col)


# --------------------------------------------------------------------------
# node style A: spiral nebula
# --------------------------------------------------------------------------
def nebula(buf, s, cx, cy, R, col, phase=0.0, rng=None,
           arms=3, stars=2600, tilt=1.0, core=1.0, intensity=1.0):
    """A spiral galaxy. Traffic rides these arms.

    The arms are drawn from the same log_spiral() the lanes use, so an absorbed
    lane continues an arm instead of meeting it.
    """
    rng = rng or np.random.default_rng(3)
    cx, cy = float(cx), float(cy)

    # --- diffuse halo -------------------------------------------------------
    for rr, amp in ((R * 1.55, 0.020), (R * 1.15, 0.028), (R * 0.85, 0.040)):
        n = max(60, int(rr * 1.2))
        th = rng.uniform(0, 2 * math.pi, n)
        rad = rr * (0.55 + 0.45 * rng.random(n) ** 0.6)
        blobs(buf, (cx + rad * np.cos(th)) * s,
              (cy + rad * np.sin(th) * tilt) * s,
                   r=(2.6 + 3.4 * rng.random(n)) * s,
                   amp=amp * intensity, col=col)

    # --- arms ---------------------------------------------------------------
    per_arm = max(120, stars // max(1, arms))
    for a in range(arms):
        th0 = 2 * math.pi * a / arms + phase * 0.9
        # stagger so arms sweep at slightly different rates -> rotation reads
        wind = 0.85 + 0.08 * math.sin(phase * 6.28 + a)
        xs, ys = log_spiral(cx, cy, R * 0.10, R * 1.02, th0, wind,
                            n=per_arm, direction=1.0)

        # scatter perpendicular to the arm, tightening toward the core
        t = np.linspace(0, 1, per_arm)
        jitter = (0.20 + 0.55 * (1.0 - t)) * R * 0.06
        jx = rng.normal(0, 1, per_arm) * jitter
        jy = rng.normal(0, 1, per_arm) * jitter * 0.8

        # brightness: bright knots along the arm, fading outward
        knot = 0.55 + 0.45 * np.sin(t * 26.0 + phase * 6.28 + a * 2.1) ** 2
        fade = (1.0 - t) ** 0.7
        amp = (0.055 * knot * fade + 0.010) * intensity
        size = (1.4 + 2.6 * (1.0 - t)) * s
        blobs(buf, (xs + jx) * s, y=(ys + jy * tilt) * s,
                   r=size, amp=amp, col=col)

    # --- core ---------------------------------------------------------------
    glow = 0.85 + 0.15 * math.sin(phase * 6.28)
    for cr, ca in ((R * 0.30, 0.30), (R * 0.17, 0.55), (R * 0.08, 0.95)):
        blobs(buf, cx * s, y=cy * s, r=cr * s,
                   amp=ca * core * glow * intensity, col=col)


# --------------------------------------------------------------------------
# node style B: black hole
# --------------------------------------------------------------------------
def blackhole(buf, s, cx, cy, R, col, phase=0.0, rng=None,
              tilt=0.30, ring=1.0, disk=1.0, intensity=1.0,
              disk_reach=1.0):
    """An event horizon: a true dark disc, a razor photon ring, a beamed disk.

    The single feature that makes a black hole read as a black hole is the
    DARKNESS inside the ring. Without it you have a glowing donut. So this
    carves the shadow explicitly: it records which pixels fall inside the
    horizon and multiplies them toward zero after everything else is drawn.

    `tilt` is the cosine of the inclination (1.0 = face on, 0.1 = edge on).
    The disk is drawn as radial streaks whose brightness follows a Doppler
    factor, so the approaching side is visibly hotter -- that asymmetry is the
    second thing the eye uses to identify the object.
    """
    rng = rng or np.random.default_rng(9)
    cx, cy = float(cx), float(cy)
    H, W = buf.shape[:2]

    # --- the shadow mask: everything within R is going to be eaten ---------
    yy, xx = np.mgrid[0:H, 0:W]
    d2 = ((xx - cx * s) ** 2 + (yy - cy * s) ** 2)
    shadow = d2 <= (R * s) ** 2

    # --- outer infall haze (drawn first, gets eaten by the mask) ----------
    n2 = 1400
    th2 = rng.uniform(0, 2 * math.pi, n2)
    rad2 = R * (1.02 + 0.55 * rng.random(n2) ** 2.0)
    blobs(buf, (cx + rad2 * np.cos(th2)) * s,
          (cy + rad2 * np.sin(th2) * tilt) * s,
          r=(1.4 + 2.8 * rng.random(n2)) * s,
          amp=0.14 * intensity, col=col)

    # --- accretion disk: many thin radial streaks, Doppler beamed ---------
    if disk > 0:
        streaks = 2200
        for i in range(streaks):
            a = rng.uniform(0, 2 * math.pi)
            # radius spread: peaked just outside the horizon
            r0 = R * (1.00 + 0.62 * rng.random() ** 1.8)
            r1 = r0 * (1.03 + 0.22 * rng.random())
            steps = 10
            rr = np.linspace(r0, r1, steps)
            # Keplerian shear: inner edge rotates faster
            aa = a + np.linspace(0, 0.11 * (R / max(r0, 1e-3)) ** 0.5, steps) \
                + phase * 1.4 * (R / max(r0, 1e-3)) ** 1.5
            xs = cx + rr * np.cos(aa)
            ys = cy + rr * np.sin(aa) * tilt
            # Doppler beaming: the side rotating toward us is brighter
            dop = 0.30 + 1.55 * (0.5 + 0.5 * math.cos(a - phase * 6.28)) ** 1.6
            # brightening toward the inner edge
            inner = (R / r0) ** 1.4
            ampv = 0.42 * dop * inner * intensity
            F.line_add(buf, xs * s, ys * s,
                       np.full(steps, ampv, dtype=np.float32), col)

        # a second, brighter band hugging the horizon
        for i in range(700):
            a = rng.uniform(0, 2 * math.pi)
            r0 = R * (1.00 + 0.10 * rng.random())
            r1 = r0 * (1.05 + 0.10 * rng.random())
            steps = 6
            rr = np.linspace(r0, r1, steps)
            aa = a + np.linspace(0, 0.20, steps) + phase * 1.9
            dop = 0.35 + 1.9 * (0.5 + 0.5 * math.cos(a - phase * 6.28)) ** 1.4
            F.line_add(buf,
                       (cx + rr * np.cos(aa)) * s,
                       (cy + rr * np.sin(aa) * tilt) * s,
                       np.full(steps, 0.55 * dop * intensity, dtype=np.float32),
                       col)

    # --- outer disk body: the part that gives the object its mass --------
    # Without this the disk is a thin shell hugging the ring. Real images show
    # a broad, tilted torus of material extending well past the shadow.
    if disk > 0:
        bands = 2600
        aa2 = rng.uniform(0, 2 * math.pi, bands)
        rr2 = R * (1.03 + 1.25 * disk_reach * rng.random(bands) ** 1.25)
        for i in range(bands):
            a = aa2[i]
            r_ = rr2[i]
            seg = 7
            rs = np.linspace(r_, r_ * (1.02 + 0.10 * rng.random()), seg)
            ang = a + np.linspace(0, 0.16, seg) + phase * 1.1 * (R / max(r_, 1e-3)) ** 1.2
            dop = 0.22 + 1.30 * (0.5 + 0.5 * math.cos(a - phase * 6.28)) ** 1.5
            fall = (R / r_) ** 1.7
            ampv = 0.30 * dop * fall * intensity
            F.line_add(buf, (cx + rs * np.cos(ang)) * s,
                       (cy + rs * np.sin(ang) * tilt) * s,
                       np.full(seg, ampv, dtype=np.float32), col)

    # --- photon ring: razor thin, slightly uneven -------------------------
    n = 900
    th = np.linspace(0, 2 * math.pi, n)
    # the ring is lensed: slightly elliptical and brighter on the beamed side
    rr = R * (1.0 + 0.010 * np.sin(th * 7 + phase * 6.28))
    beamed = 0.55 + 0.95 * (0.5 + 0.5 * np.cos(th - phase * 6.28)) ** 1.3
    F.line_add(buf, (cx + rr * np.cos(th)) * s,
               (cy + rr * np.sin(th)) * s,
               (beamed * 2.6 * ring * intensity).astype(np.float32), col)

    # a second concentric fringe just outside -- the lensed far side
    rr2 = R * (1.028 + 0.004 * np.sin(th * 9 - phase * 6.28))
    F.line_add(buf, (cx + rr2 * np.cos(th)) * s,
               (cy + rr2 * np.sin(th)) * s,
               (1.10 * ring * intensity * np.ones(n)).astype(np.float32), col)

    # --- carve the shadow -------------------------------------------------
    # Everything drawn above is allowed to cross the horizon; the horizon then
    # multiplies it away. Doing it last is what keeps the dark disc perfectly
    # clean instead of mottled with leftover streaks.
    buf[shadow] *= 0.03

    # a whisper of light bleeding over the event horizon edge
    edge = (d2 > (R * s) ** 2) & (d2 <= (R * 1.012 * s) ** 2)
    buf[edge] *= 1.6


# --------------------------------------------------------------------------
# unified entry point
# --------------------------------------------------------------------------
def node(buf, s, cx, cy, R, col, style="nebula", phase=0.0, rng=None, **kw):
    if style == "nebula":
        nebula(buf, s, cx, cy, R, col, phase=phase, rng=rng, **kw)
    elif style == "blackhole":
        blackhole(buf, s, cx, cy, R, col, phase=phase, rng=rng, **kw)
    else:
        raise ValueError("unknown node style: %r" % (style,))
