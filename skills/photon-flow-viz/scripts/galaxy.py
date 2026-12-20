# -*- coding: utf-8 -*-
"""
galaxy.py — a galaxy built in three separate layers.

What was wrong before
---------------------
The previous version drew stars on black. That cannot look like a galaxy, no
matter how many stars there are, because a galaxy is mostly *gas*: the arms are
broad glowing clouds of ionised hydrogen, and the stars are pinpricks on top of
them. Everything else followed from that:

  BLURRY    Stars were the only structure, so the whole image was a scatter of
            soft blobs with nothing behind them. Without a gas field to give the
            arms a silhouette, the eye reads the result as out-of-focus.

  OVEREXPOSED CORE
            The core was drawn as a smooth additive gaussian. Additive light
            with no texture saturates to a flat white disc. Real cores are
            *textured* -- you can still see structure inside the brightness.

  NO COLOUR Referencing the wrong image, I used a gold/amber ramp throughout.
            The reference is the opposite: deep blue-cyan arms, a pink inner
            ring, and a small warm-white nucleus. The colour comes from
            RADIUS, not from star temperature scatter.

So this module composites, in order:

    1 gas    fbm-modulated broad glow, coloured by radius (blue -> pink -> white)
    2 dust   subtractive dark lanes in the spiral frame, for depth
    3 stars  small, sharp, high-contrast points; only a few are large
    4 core   textured warm nucleus that never becomes a flat disc

Measured target (the blue-cyan reference):
    mean ~119, R/G/B ~ 99/119/140, outer ~69/121/154, core ~241/237/228
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

import fibre as F


# --------------------------------------------------------------------------
# value noise / fbm
# --------------------------------------------------------------------------
def _upsample(small, W, H):
    im = Image.fromarray(np.asarray(small, dtype=np.float32), mode="F")
    return np.asarray(im.resize((W, H), Image.BICUBIC), dtype=np.float32)


def fbm(H, W, octaves=7, seed=0, persistence=0.58, base=3):
    """Fractal value noise in [0,1].

    Built by upsampling tiny random grids and summing octaves. Cheap, has no
    dependencies, and -- crucially for the "not blurry" complaint -- the higher
    octaves put structure back at pixel scale, which a single smooth gradient
    can never do.
    """
    rng = np.random.default_rng(seed)
    total = np.zeros((H, W), np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        h = max(2, base * 2 ** o)
        w = max(2, int(round(h * W / H)))
        g = rng.random((h, w)).astype(np.float32)
        total += _upsample(g, W, H) * amp
        norm += amp
        amp *= persistence
    total /= norm
    # normalise to 0..1 so callers can treat it as a density
    total -= total.min()
    r = total.max()
    if r > 1e-6:
        total /= r
    return total



# --------------------------------------------------------------------------
# disc projection
# --------------------------------------------------------------------------
def project(xx, yy, cx, cy, tilt_cos=1.0, tilt_deg=0.0):
    """Map screen pixels into disc coordinates of a TILTED disc.

    A face-on spiral is a perfect circle, which reads as a mathematical
    construction. Real galaxies are seen at an inclination, so the disc is an
    ellipse and the arms foreshorten toward one side. That single change does
    more for "looks like a photograph" than any amount of noise.

    tilt_cos  cosine of the inclination. 1.0 = face on, 0.35 = strongly tilted.
    tilt_deg  position angle of the major axis, in degrees.
    """
    a = math.radians(tilt_deg)
    dx = xx - cx
    dy = yy - cy
    xr = dx * math.cos(a) + dy * math.sin(a)
    yr = -dx * math.sin(a) + dy * math.cos(a)
    return xr, yr / max(1e-3, tilt_cos)


# --------------------------------------------------------------------------
# colour by radius
# --------------------------------------------------------------------------
# stops: (radius fraction, RGB). Warm at the centre, pink through the inner
# ring, then a long cool run to the rim -- matching the reference's channel
# means of roughly 99/119/140.
_COLOUR_STOPS = [
    (0.00, (1.00, 0.96, 0.88)),   # nucleus, warm white
    (0.12, (1.00, 0.88, 0.74)),   # gold
    (0.24, (1.00, 0.78, 0.72)),   # rose
    (0.36, (0.94, 0.76, 0.82)),   # pink
    (0.48, (0.66, 0.74, 0.94)),   # lavender
    (0.62, (0.42, 0.68, 0.92)),   # blue
    (0.78, (0.30, 0.60, 0.88)),   # cyan-blue
    (1.00, (0.20, 0.46, 0.74)),   # deep blue
]


def colour_at(t):
    """RGB at radius fraction t (0 = centre, 1 = rim)."""
    t = float(np.clip(t, 0.0, 1.0))
    for i in range(len(_COLOUR_STOPS) - 1):
        t0, c0 = _COLOUR_STOPS[i]
        t1, c1 = _COLOUR_STOPS[i + 1]
        if t <= t1:
            f = (t - t0) / max(1e-6, t1 - t0)
            f = f * f * (3 - 2 * f)
            return np.array([c0[k] * (1 - f) + c1[k] * f for k in range(3)],
                            dtype=np.float32)
    return np.array(_COLOUR_STOPS[-1][1], dtype=np.float32)


def colour_field(H, W, cx, cy, R, reach):
    """Per-pixel colour from radius, as an (H,W,3) array."""
    yy, xx = np.mgrid[0:H, 0:W]
    rr = np.hypot(xx - cx, yy - cy) / max(1e-6, R * reach)
    t = np.clip(rr, 0.0, 1.0)

    stops = np.array([s[0] for s in _COLOUR_STOPS], dtype=np.float32)
    cols = np.array([s[1] for s in _COLOUR_STOPS], dtype=np.float32)

    out = np.zeros((H, W, 3), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, stops, cols[:, c])
    return out


# --------------------------------------------------------------------------
# layer 1: gas
# --------------------------------------------------------------------------
def gas_layer(buf, s, cx, cy, R, phase, arms=2, reach=1.35,
              intensity=1.0, seed=0, tilt_cos=1.0, tilt_deg=0.0,
              core_off=(0.0, 0.0)):
    """Broad luminous clouds, fbm-modulated, coloured by radius."""
    H, W = buf.shape[:2]
    # three noise scales: broad cloud shapes, mid detail, and fine grain.
    # The fine grain is what stops the gas reading as a smooth gradient.
    n1 = fbm(H, W, octaves=6, seed=seed, persistence=0.52, base=3)
    n2 = fbm(H, W, octaves=6, seed=seed + 91, persistence=0.55, base=6)
    n3 = fbm(H, W, octaves=7, seed=seed + 173, persistence=0.66, base=14)

    yy, xx = np.mgrid[0:H, 0:W]
    # sample in the TILTED disc frame so the arms foreshorten correctly
    gx, gy = project(xx, yy, cx * s, cy * s, tilt_cos, tilt_deg)
    px = gx / s + core_off[0]
    py = gy / s + core_off[1]

    rr = np.hypot(px, py)
    th = np.arctan2(py, px)

    col = colour_field(H, W, cx * s, cy * s, R * s, reach)

    k = 0.85 * 2.0 * math.pi
    with np.errstate(divide="ignore", invalid="ignore"):
        logr = np.log(np.maximum(rr, 1e-3) / (R * 0.10))

    # two interleaved arms, each warped by the noise so the edges are ragged
    acc = np.zeros((H, W), np.float32)
    for a in range(arms):
        base_th = 2 * math.pi * a / arms + phase * 2 * math.pi * 0.10
        phi = th - k * logr
        warp = (n1 - 0.5) * 0.85           # ragged, not a clean gaussian band
        dphi = np.arctan2(np.sin(phi - base_th + warp),
                          np.cos(phi - base_th + warp))
        width = 0.55 + 0.55 * n2           # thickness varies along the arm
        bandmask = np.exp(-(dphi / width) ** 2).astype(np.float32)
        # break the band up: where the fine noise is low, the arm thins out.
        # This is what turns a painted ribbon into drifting gas.
        breakup = np.clip((n3 - 0.22) * 3.0, 0.0, 2.6)
        acc += bandmask * breakup

    # radial envelope: bright middle, soft rim, no hard edge
    env = (np.exp(-(rr / (R * reach * 0.62)) ** 1.35) * 0.42
           + np.exp(-(rr / (R * reach * 1.25)) ** 0.85) * 0.55)
    env = env.astype(np.float32)

    # the noise multiplies density, so gaps and knots are real
    # multiply the fine grain in hard, so knots and voids are pronounced
    grain = 0.42 + 1.25 * n3
    dens = acc * env * (0.28 + 0.92 * n1) * (0.55 + 0.65 * n2) * grain
    dens *= intensity

    # ambient bed: a very wide, very soft disc. Without this the corners go to
    # black and the whole picture reads as a cut-out rather than a photograph.
    bed = np.exp(-(rr / (R * reach * 1.45)) ** 0.70) * 0.42
    dens = dens + bed.astype(np.float32)

    for c in range(3):
        buf[..., c] += (dens * col[..., c]).astype(np.float32)

    return dens


# --------------------------------------------------------------------------
# layer 2: dust
# --------------------------------------------------------------------------
def dust_layer(buf, s, cx, cy, R, phase, strength=0.55, seed=0,
               tilt_cos=1.0, tilt_deg=0.0, core_off=(0.0, 0.0)):
    """Subtractive dark lanes threaded between the arms."""
    H, W = buf.shape[:2]
    n = fbm(H, W, octaves=6, seed=seed + 7, persistence=0.55, base=4)
    nf = fbm(H, W, octaves=6, seed=seed + 211, persistence=0.68, base=16)

    yy, xx = np.mgrid[0:H, 0:W]
    gx, gy = project(xx, yy, cx * s, cy * s, tilt_cos, tilt_deg)
    px = gx / s + core_off[0]
    py = gy / s + core_off[1]
    rr = np.hypot(px, py)
    th = np.arctan2(py, px)

    k = 0.85 * 2.0 * math.pi
    with np.errstate(divide="ignore", invalid="ignore"):
        logr = np.log(np.maximum(rr, 1e-3) / (R * 0.10))

    lane = np.zeros((H, W), np.float32)
    for a in range(2):
        # lane sits between arms (half a period offset)
        base_th = 2 * math.pi * (a + 0.5) / 2 + phase * 2 * math.pi * 0.10
        phi = th - k * logr
        warp = (n - 0.5) * 1.15
        dphi = np.arctan2(np.sin(phi - base_th + warp),
                          np.cos(phi - base_th + warp))
        lane += np.exp(-(dphi / (0.26 + 0.20 * n)) ** 2).astype(np.float32)

    # dust lives in the mid disc, not in the nucleus and not at the very rim
    band = np.exp(-((rr / (R * 0.62) - 0.78) ** 2) / 0.55)
    band *= (rr > R * 0.035) & (rr < R * 1.35)
    occ = (lane * band * strength * (0.4 + 0.6 * n) * (0.5 + 1.1 * nf)).astype(np.float32)

    # subtract, never below zero
    for c in range(3):
        buf[..., c] = np.maximum(buf[..., c] - occ * 0.20, 0.0)


# --------------------------------------------------------------------------
# layer 3: stars
# --------------------------------------------------------------------------
def star_layer(buf, s, cx, cy, R, phase, count=5200, seed=0,
               reach=1.30, sharp=True, tilt_cos=1.0, tilt_deg=0.0):
    """Small, sharp, high-contrast points.

    Sizes are deliberately tiny. The previous version used radii of 1.5-8.5
    logical px, which at 2x supersampling is 3-17 physical px of soft gaussian
    -- that is the "blurry" the user saw. Here 88% of stars are sub-2px and only
    a handful carry a halo.
    """
    rng = np.random.default_rng(seed)
    H, W = buf.shape[:2]

    # position: concentrated toward the disc, with a diffuse halo
    u = rng.random(count)
    rad = R * reach * (u ** 0.62)
    ang = rng.uniform(0, 2 * math.pi, count)
    # scatter in disc coordinates, then project back out to the screen
    ax = rad * np.cos(ang) * (0.75 + 0.35 * rng.random(count))
    ay = rad * np.sin(ang) * (0.75 + 0.35 * rng.random(count)) * tilt_cos
    aa = math.radians(tilt_deg)
    sx = cx + ax * math.cos(aa) - ay * math.sin(aa)
    sy = cy + ax * math.sin(aa) + ay * math.cos(aa)

    # temperature scatter, but biased cool away from the core
    t = np.clip(rad / (R * reach), 0, 1)
    warm = np.array([1.00, 0.90, 0.76])
    cool = np.array([0.72, 0.86, 1.00])
    mixf = np.clip(t * 1.25, 0, 1)[:, None]
    base = warm[None, :] * (1 - mixf) + cool[None, :] * mixf
    # sprinkle some pink/magenta stars
    pink = np.array([1.00, 0.66, 0.80])
    is_pink = rng.random(count) < 0.12
    base[is_pink] = pink

    mag = rng.random(count)
    if sharp:
        size = np.where(mag < 0.88, rng.uniform(0.35, 0.95, count),
                        np.where(mag < 0.985, rng.uniform(0.95, 1.9, count),
                                 rng.uniform(1.9, 3.4, count)))
    else:
        size = rng.uniform(0.6, 2.2, count)

    bright = (0.45 + 0.55 * rng.random(count)) * (0.55 + 0.75 * (1 - t))

    # bucket by colour so each draw call takes a single colour
    q = np.round(base * 10).astype(int)
    key = q[:, 0] * 1000 + q[:, 1] * 100 + q[:, 2]
    order = np.argsort(key)
    keys = key[order]
    bounds = np.nonzero(np.diff(keys))[0] + 1
    groups = np.split(order, bounds)

    for g in groups:
        if len(g) == 0:
            continue
        c = tuple(float(v) for v in base[g[0]])
        for i in g:
            ri = size[i] * s
            ai = bright[i]
            xi = sx[i] * s
            yi = sy[i] * s
            if ri < 1.05:
                # sub-pixel: splat as a tight bilinear point, which stays crisp
                k = float(ai * 1.5)
                F.line_add(buf, np.array([xi, xi + 0.5]),
                           np.array([yi, yi + 0.5]),
                           np.array([k, k], dtype=np.float32), c)
            else:
                F.blob_add(buf, float(xi), float(yi), float(ri),
                           float(ai * 0.85), c)

    # a few bright stars with halos -- sparse, so they read as highlights
    m = max(1, count // 90)
    idx = rng.choice(count, size=m, replace=False)
    for i in idx:
        c = tuple(float(v) for v in base[i])
        F.blob_add(buf, float(sx[i] * s), float(sy[i] * s),
                   float(size[i] * s * 2.6), float(bright[i] * 0.35), c)


# --------------------------------------------------------------------------
# layer 4: textured nucleus
# --------------------------------------------------------------------------
def nucleus_layer(buf, s, cx, cy, R, phase, intensity=1.0, seed=0,
                 tilt_cos=1.0, tilt_deg=0.0, core_off=(0.0, 0.0)):
    """Warm core, textured so it never saturates to a flat disc.

    The previous core was a smooth gaussian: additive light + no detail =
    a solid white blob. Here the brightness is multiplied by fbm, so structure
    survives even where the values are high.
    """
    H, W = buf.shape[:2]
    n = fbm(H, W, octaves=6, seed=seed + 31, persistence=0.62, base=6)

    yy, xx = np.mgrid[0:H, 0:W]
    gx, gy = project(xx, yy, cx * s, cy * s, tilt_cos, tilt_deg)
    px = gx / s + core_off[0]
    py = gy / s + core_off[1]
    rr = np.hypot(px, py)

    # two scales: tight nucleus + wider bulge, both with soft skirts
    core = (np.exp(-(rr / (R * 0.062)) ** 2.1) * 0.30
            + np.exp(-(rr / (R * 0.185)) ** 1.55) * 0.15
            + np.exp(-(rr / (R * 0.44)) ** 1.15) * 0.07)
    # texture: strong near the centre so the bright region stays readable
    tex = (0.62 + 0.85 * n)
    core = core * tex * intensity
    core[rr > R * 1.1] = 0.0

    warm = np.array([1.00, 0.94, 0.84], dtype=np.float32)
    for c in range(3):
        buf[..., c] += (core * warm[c]).astype(np.float32)
