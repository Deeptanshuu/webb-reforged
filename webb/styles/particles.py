"""Particle field: short strokes that flow along the galaxy's own structure.

Particles are seeded where the galaxy is bright, coloured with a pure tint of the local
hue, and walked along the structure-tensor orientation of the image. Away from the galaxy
the density falls to nothing, leaving a quiet tinted ground.

The orientation, density and colour maps live on the 1600-px design grid. Strokes are
accumulated on a grid of ``_acc_scale`` px per design px (2x supersampled for small
outputs, 1x at 4K), one deposit per accumulator pixel walked.
"""
from __future__ import annotations

import cv2
import numpy as np

from ..canvas import DESIGN_W, Canvas, blur, hexbgr, to_u8
from ..subjects import Subject, destar, plate
from .field import DUSK, FROST, GILT, ORCHID, coolness, ramp

# Lengths are design px (1600 wide). n is the particle count at 1600 wide; it grows with
# output area. at is a fraction of the frame; reach is the half-size of the populated
# region as fractions of the frame WIDTH (x, y).
BASE = dict(
    seed=1, zoom=1.0, at=(0.5, 0.5), angle=None, median=7, clean=0,
    n=180_000, floor=0.06, dgamma=1.6, sat=2.0, expo=2.0,
    reach=(0.50, 0.34), fall=1.6,
    ramps=None, mix=0.0, cool_at=(0.62, 1.07),
    ground="#07050f", glow=0.20,
)

PART: dict[str, dict] = {
    "m82": dict(seed=3, zoom=0.9, n=170_000, floor=0.07, dgamma=1.6, sat=2.2,
                reach=(0.48, 0.32), ground="#05070f"),
    "phantom": dict(seed=4, zoom=1.0, n=200_000, floor=0.10, dgamma=2.1, sat=1.9,
                    reach=(0.47, 0.33), fall=1.6, ground="#08050c"),
    "arp107": dict(seed=5, zoom=1.7, at=(0.60, 0.50), n=150_000, floor=0.05, dgamma=1.3,
                   clean=25, reach=(0.46, 0.30), ground="#07040f"),
    "twins": dict(seed=6, zoom=1.1, n=190_000, floor=0.06, dgamma=1.5, clean=21,
                  reach=(0.50, 0.30), ground="#040a10"),
    "penguin": dict(seed=7, zoom=1.0, at=(0.56, 0.5), n=170_000, floor=0.08, dgamma=1.4,
                    clean=25, reach=(0.40, 0.36), ground="#04070f"),
    "centaurus": dict(seed=8, zoom=1.2, n=180_000, floor=0.05, dgamma=1.4,
                      ramps=(ORCHID, FROST), mix=0.7, cool_at=(1.0, 1.4),
                      reach=(0.50, 0.26), ground="#08040f"),
    "sombrero": dict(seed=9, zoom=1.25, at=(0.5, 0.52), n=160_000, floor=0.10, dgamma=1.3,
                     clean=45, ramps=(GILT, DUSK), mix=0.7, cool_at=(0.95, 1.22),
                     reach=(0.46, 0.20), ground="#09040c"),
}

FLUSH = 12_000_000      # deposits buffered before they are binned into the accumulator
COUNT_POWER = 2.0       # particle count grows with output area


def _acc_scale(cv: Canvas) -> float:
    """Accumulator px per design px: 2x supersampled up to 1920 wide, 1x output at 4K."""
    return min(2 * cv.w, max(cv.w, 3840)) / DESIGN_W


def orientation(lum: np.ndarray, fine: float = 7.0, coarse: float = 30.0) -> np.ndarray:
    """Direction ALONG structure as a double-angle map (h, w, 2) = (cos 2t, sin 2t).

    Structure tensor at two scales: the fine one where it is coherent, the coarse one
    (large-scale flow) where it is not. The double angle has no sign jump, so it can be
    interpolated; ``_trace`` halves it back into a heading per particle.
    """
    g = blur(lum, 2.5)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    acc = wgt = None
    for sig in (fine, coarse):
        jxx, jxy, jyy = (blur(m, sig) for m in (gx * gx, gx * gy, gy * gy))
        tr = jxx + jyy + 1e-12
        cur = ((jxx - jyy) / tr, 2 * jxy / tr)
        if acc is None:
            coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / tr
            acc, wgt = cur, np.clip(coh * 1.5, 0, 1) ** 1.5
        else:
            acc = (wgt * acc[0] + (1 - wgt) * cur[0], wgt * acc[1] + (1 - wgt) * cur[1])
    return np.stack([blur(acc[0], 3), blur(acc[1], 3)], axis=-1).astype(np.float32)


def bil(a: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Bilinear sample of a (h, w, c) map at float positions; returns (n, c)."""
    h, w, c = a.shape
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    ax, ay = (x - x0)[:, None], (y - y0)[:, None]
    i = y0 * w + x0
    f = a.reshape(-1, c)
    return (f[i] * (1 - ax) + f[i + 1] * ax) * (1 - ay) + (f[i + w] * (1 - ax) + f[i + w + 1] * ax) * ay


def _trace(vec, x, y, life, wgt, col, aw, ah, s, rng):
    """Walk every particle along ``vec`` and splat it into an (ah, aw, 3) float32 image.

    x, y are accumulator px; ``vec`` is on the design grid (s accumulator px per design
    px). Particles must be sorted by life, longest first, so the live ones are a prefix.
    Deposits are buffered across steps and binned with one bincount per channel per flush.
    """
    acc = np.zeros((ah * aw, 3), np.float32)
    n = len(x)
    px = np.zeros(n, np.float32)
    py = np.zeros(n, np.float32)
    px[:] = np.where(rng.random(n) < 0.5, -1.0, 1.0)      # random initial heading
    first = True
    buf_i, buf_w, buf_m, held = [], [], [], 0

    def flush():
        nonlocal held
        if not buf_i:
            return
        idx = np.concatenate(buf_i)
        for c in range(3):
            w = np.concatenate([bw * np.tile(col[:m, c], 4) for bw, m in zip(buf_w, buf_m)])
            acc[:, c] += np.bincount(idx, weights=w, minlength=acc.shape[0]).astype(np.float32)
        buf_i.clear(), buf_w.clear(), buf_m.clear()
        held = 0

    neg_life = -life
    for t in range(int(life[0])):
        m = int(np.searchsorted(neg_life, -t, side="left"))   # particles with life > t
        if m == 0:
            break
        xs, ys = x[:m], y[:m]
        d = bil(vec, xs / s, ys / s)
        th = 0.5 * np.arctan2(d[:, 1], d[:, 0]) + np.float32(np.pi / 2)
        dx, dy = np.cos(th), np.sin(th)
        if first:
            dx, dy = dx * px[:m], dy * px[:m]
            first = False
        else:                                             # keep heading: the field has no sign
            flip = np.where(dx * px[:m] + dy * py[:m] < 0, -1.0, 1.0).astype(np.float32)
            dx, dy = dx * flip, dy * flip
        taper = np.sin(np.pi * np.clip((t + 0.5) / life[:m], 0, 1)) ** 0.7
        x0, y0 = np.floor(xs).astype(np.int32), np.floor(ys).astype(np.int32)
        ok = (x0 >= 0) & (x0 < aw - 1) & (y0 >= 0) & (y0 < ah - 1)
        ax, ay = xs - x0, ys - y0
        ww = (wgt[:m] * taper * ok).astype(np.float32)
        base = np.where(ok, y0 * aw + x0, 0).astype(np.int32)
        buf_i.append(np.concatenate([base, base + 1, base + aw, base + aw + 1]))
        buf_w.append(np.concatenate([ww * (1 - ax) * (1 - ay), ww * ax * (1 - ay),
                                     ww * (1 - ax) * ay, ww * ax * ay]))
        buf_m.append(m)
        held += 4 * m
        if held >= FLUSH:
            flush()
        x[:m] += dx
        y[:m] += dy
        px[:m], py[:m] = dx, dy
    flush()
    return acc.reshape(ah, aw, 3)


def render(subject: Subject, cv: Canvas, originals: str) -> np.ndarray:
    p = {**BASE, **PART.get(subject.key, {})}
    rng = np.random.default_rng(p["seed"])
    W, H = DESIGN_W, max(2, round(DESIGN_W * cv.h / cv.w))
    XX, YY = Canvas(W, H).grid
    src = destar(plate(subject, W, H, zoom=p["zoom"], at=p["at"], originals=originals,
                       angle=subject.angle if p["angle"] is None else p["angle"]), p["median"])
    lum = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
    if p["clean"]:      # cap isolated blobs (field galaxies, stars) at their surroundings
        lum = np.minimum(lum, blur(destar(lum, p["clean"]), 3.0) * 1.3)
    vec = orientation(lum)

    # where particles land: bright structure, fading out away from the subject
    ex, ey = (XX / W - p["at"][0]) / p["reach"][0], (YY / H - p["at"][1]) * H / W / p["reach"][1]
    env = np.exp(-(ex * ex + ey * ey) ** p["fall"])
    lit = blur(lum, 1.5) / (np.percentile(lum, 99.9) + 1e-6)
    dens = np.clip(lit - p["floor"], 0, None) ** p["dgamma"] * env
    s = _acc_scale(cv)
    aw, ah = int(round(W * s)), int(round(H * s))
    n = max(1000, int(p["n"] * cv.k ** COUNT_POWER))
    cdf = np.cumsum(dens.ravel().astype(np.float64))
    idx = np.searchsorted(cdf / cdf[-1], rng.random(n))
    x = ((idx % W) + rng.random(n)).astype(np.float32)
    y = ((idx // W) + rng.random(n)).astype(np.float32)

    # colour: a pure tint of the local hue; brightness comes only from stroke density
    soft = np.clip(blur(src, 4.0), 1e-3, None)
    tint = (soft / soft.max(axis=2, keepdims=True)) ** p["sat"]
    if p["ramps"]:
        warm, cold = p["ramps"]
        v = np.clip(blur(lit, 6.0), 0, 1) ** 0.6
        cool = coolness(soft, *p["cool_at"])[..., None]
        designed = ramp(warm, 0.35 + 0.65 * v) * (1 - cool) + ramp(cold, 0.35 + 0.65 * v) * cool
        designed /= designed.max(axis=2, keepdims=True)
        tint = tint * (1 - p["mix"]) + designed * p["mix"]
    col = bil(tint, x, y).astype(np.float32)

    # three populations: dots, short dashes, a few long threads (lengths in design px)
    u = rng.random(n)
    life = np.where(u < 0.30, 0.5, np.where(u < 0.97, rng.integers(8, 30, n), rng.integers(40, 80, n)))
    wgt = rng.uniform(0.45, 1.0, n).astype(np.float32)
    wgt = np.where(life < 1, wgt * 5.0, np.where(life >= 40, wgt * 0.6, wgt)).astype(np.float32)
    life = np.maximum(1, np.round(life * s)).astype(np.float32)   # now in accumulator steps
    order = np.argsort(-life, kind="stable")
    x, y, life, wgt, col = x[order] * s, y[order] * s, life[order], wgt[order], col[order]

    acc = _trace(vec, x, y, life, wgt, col, aw, ah, s, rng)
    if (aw, ah) != (cv.w, cv.h):
        acc = cv2.resize(acc, (cv.w, cv.h), interpolation=cv2.INTER_AREA)
    acc /= np.percentile(acc.max(axis=2), 99.7) + 1e-9
    img = 1 - np.exp(-p["expo"] * acc)
    glow = blur(img, 22 * cv.k) * p["glow"]
    ox, oy = cv.grid
    vig = 1 - 0.55 * (((ox / cv.w - 0.5) / 0.75) ** 2 + ((oy / cv.h - 0.5) / 0.75) ** 2)
    ground = hexbgr(p["ground"]) * 2.2 * np.clip(vig, 0.2, 1)[..., None]
    return to_u8(1 - (1 - ground) * (1 - img) * (1 - glow))
