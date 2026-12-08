"""Colour field: the galaxy melted into soft, domain-warped colour over a calm tinted ground.

The smooth field is built on the 1600-px design grid and scaled up, so every blur, warp
and falloff is the same fraction of the picture at any output size. Only the grain and
the whisper of real filament detail are made at output resolution (their sizes use cv.k).
"""
from __future__ import annotations

import cv2
import numpy as np

from ..canvas import DESIGN_W, Canvas, blur, hexbgr, to_u8
from ..subjects import Subject, destar, plate

# Designed ramps (value -> colour) for subjects whose own palette is dull.
EMBER = [(0.0, "#290d29"), (0.35, "#991f2b"), (0.68, "#f26b2b"), (1.0, "#ffcc8c")]
ICE = [(0.0, "#171240"), (0.50, "#38579e"), (1.0, "#d1f5f2")]
ORCHID = [(0.0, "#1c0f3d"), (0.40, "#7a2a9c"), (0.72, "#e0559b"), (1.0, "#ffd9c7")]
FROST = [(0.0, "#121a47"), (0.50, "#4a6fc4"), (1.0, "#e6f1ff")]
GILT = [(0.0, "#2b1030"), (0.38, "#a8324f"), (0.70, "#f09a3e"), (1.0, "#fff0c9")]
DUSK = [(0.0, "#1a1245"), (0.50, "#6a4fc2"), (1.0, "#f0dcff")]
ROSE = [(0.0, "#2a0f3a"), (0.45, "#b02a6b"), (0.80, "#ff7a6b"), (1.0, "#ffe0cf")]

# Lengths are design px (1600 wide). at/core/hint_at are fractions of the frame; reach is
# the half-size of the lit region as fractions of the frame WIDTH (x, y).
BASE = dict(
    seed=1, zoom=1.0, at=(0.5, 0.5), angle=None, median=9, fade=0.03,
    blur=28, warp=110, wscale=520, swirl=0.0, core=None,
    lo=2, vgamma=0.9, sat=1.8, cream=0.6,
    ramps=None, mix=0.0,               # (warm, cool) ramps and how much they replace the hue
    cool_at=(0.62, 1.07),              # blue/red ratio that counts as warm .. cool
    reach=(0.42, 0.30), fall=1.4,      # where colour gives way to ground
    glow=(0.35, 0.07, "#fff1d6"),      # focal glow: amount, radius (of width), colour
    ground=("#1f1a54", "#2a1650"),
    hint=0.6, hint_at=(0.42, 0.34),
)

FIELD: dict[str, dict] = {
    "m82": dict(seed=11, zoom=1.4, angle=-32, blur=28, warp=130, vgamma=0.80, sat=2.0,
                reach=(0.50, 0.40), fall=1.6, glow=(0.20, 0.060, "#fff0d0"),
                ground=("#1f1a54", "#281550"), hint=1.1, hint_at=(0.40, 0.28)),
    "phantom": dict(seed=9, zoom=1.0, at=(0.56, 0.47), fade=0.0, blur=60, warp=80, swirl=1.6,
                    lo=0, vgamma=0.75, ramps=(EMBER, ICE), mix=1.0,
                    reach=(0.36, 0.28), fall=1.0, glow=(0.45, 0.055, "#d9fbf6"),
                    ground=("#0f1238", "#221034"), hint=0.5, hint_at=(0.66, 0.60)),
    "arp107": dict(seed=5, zoom=1.7, at=(0.60, 0.50), core=(0.65, 0.45), blur=34, warp=70,
                   sat=2.0, vgamma=0.75, reach=(0.46, 0.30), glow=(0.30, 0.045, "#ffe9f2"),
                   ground=("#170f36", "#0f1a3d"), hint=0.4, hint_at=(0.66, 0.40)),
    "twins": dict(seed=7, zoom=1.15, blur=28, warp=50, sat=1.9, vgamma=0.85,
                  ramps=(GILT, ROSE), mix=0.6, cool_at=(0.55, 0.68),
                  reach=(0.44, 0.27), glow=(0.0, 0.05, "#fff0d6"),
                  ground=("#0c1d33", "#1a1238"), hint=0.5, hint_at=(0.62, 0.42)),
    "penguin": dict(seed=3, zoom=1.0, at=(0.56, 0.5), blur=30, warp=80, sat=2.0, vgamma=0.8,
                    reach=(0.36, 0.34), glow=(0.0, 0.05, "#fff0d6"),
                    ground=("#0e1a42", "#1c1240"), hint=0.25, hint_at=(0.52, 0.36)),
    "centaurus": dict(seed=13, zoom=1.25, blur=32, warp=60, vgamma=0.85,
                      ramps=(ORCHID, FROST), mix=0.8, cool_at=(1.0, 1.4),
                      reach=(0.44, 0.24), glow=(0.35, 0.055, "#ffe3f3"),
                      ground=("#150d35", "#0d1736"), hint=0.5, hint_at=(0.36, 0.44)),
    "sombrero": dict(seed=17, zoom=1.2, at=(0.5, 0.52), blur=24, warp=45, vgamma=0.75,
                     ramps=(GILT, DUSK), mix=0.75, cool_at=(0.95, 1.22),
                     reach=(0.40, 0.20), glow=(0.40, 0.05, "#fff3d1"),
                     ground=("#1d0f33", "#101538"), hint=0.4, hint_at=(0.62, 0.52)),
}


def smoothstep(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(stops, v: np.ndarray) -> np.ndarray:
    """Sample a list of (position, hex) stops by value. Returns BGR, same leading shape as v."""
    xs = [s[0] for s in stops]
    cols = np.array([hexbgr(s[1]) for s in stops])
    return np.stack([np.interp(v, xs, cols[:, c]) for c in range(3)], axis=-1).astype(np.float32)


def coolness(bgr: np.ndarray, lo: float = 0.62, hi: float = 1.07) -> np.ndarray:
    """0 where the source is warm, 1 where it is cool, from its blue/red ratio (lo..hi)."""
    return smoothstep((bgr[..., 0] / np.maximum(bgr[..., 2], 1e-4) - lo) / (hi - lo))


def _noise(rng, w, h, sigma):
    """Unit-variance noise smoothed with a Gaussian of ``sigma`` px."""
    s = max(1, int(sigma / 4))
    n = rng.standard_normal((h // s + 8, w // s + 8)).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), sigma / s)
    n = cv2.resize(n, (w + 8 * s, h + 8 * s), interpolation=cv2.INTER_CUBIC)[4 * s:4 * s + h, 4 * s:4 * s + w]
    return n / (n.std() + 1e-6)


def _remap(a, mx, my, interp=cv2.INTER_CUBIC):
    return cv2.remap(a, mx.astype(np.float32), my.astype(np.float32), interp, borderMode=cv2.BORDER_REFLECT)


def render(subject: Subject, cv: Canvas, originals: str) -> np.ndarray:
    p = {**BASE, **FIELD.get(subject.key, {})}
    rng = np.random.default_rng(p["seed"])
    W, H = DESIGN_W, max(2, round(DESIGN_W * cv.h / cv.w))
    XX, YY = Canvas(W, H).grid
    frame = dict(zoom=p["zoom"], at=p["at"], originals=originals, fade=p["fade"],
                 angle=subject.angle if p["angle"] is None else p["angle"])
    base = blur(destar(plate(subject, W, H, **frame), p["median"]), p["blur"])

    # where each output pixel samples the plate: swirl about the core, then a domain warp
    kx, ky = (p["core"] or p["at"])[0] * W, (p["core"] or p["at"])[1] * H
    fx, fy = XX, YY
    if p["swirl"]:
        dx, dy = fx - kx, fy - ky
        ang = p["swirl"] * np.exp(-np.hypot(dx, dy) / 420.0)
        fx, fy = kx + dx * np.cos(ang) - dy * np.sin(ang), ky + dx * np.sin(ang) + dy * np.cos(ang)
    a = p["warp"]
    d1x, d1y = _noise(rng, W, H, p["wscale"]), _noise(rng, W, H, p["wscale"])
    d2x = _remap(_noise(rng, W, H, p["wscale"] * 0.5), XX + a * d1x, YY + a * d1y, cv2.INTER_LINEAR)
    d2y = _remap(_noise(rng, W, H, p["wscale"] * 0.5), XX + a * d1x, YY + a * d1y, cv2.INTER_LINEAR)
    wx, wy = a * (d1x + 0.35 * d2x), a * (d1y + 0.35 * d2y)
    ci, cj = int(np.clip(ky, 0, H - 1)), int(np.clip(kx, 0, W - 1))
    wx, wy = wx - wx[ci, cj], wy - wy[ci, cj]            # the core stays where `at` puts it
    sx, sy = fx + wx, fy + wy
    img = np.clip(blur(_remap(base, sx, sy), 5), 1e-4, None)

    # split value and hue; purify the hue and stretch the value
    v = img.max(axis=2)
    hue = (img / v[..., None]) ** p["sat"]
    lo, hi = np.percentile(v, p["lo"]), np.percentile(v, 99.9)
    v = np.clip((v - lo) / (hi - lo + 1e-6), 0, 1) ** p["vgamma"]
    cool = blur(coolness(img, *p["cool_at"]), 12)[..., None]
    v = smoothstep(v) * 0.35 + v * 0.65

    # calm ground: colour only lives near the subject (measured in warped plate coords,
    # so the falloff follows the same organic shapes as the colour)
    ex, ey = (sx - kx) / (p["reach"][0] * W), (sy - ky) / (p["reach"][1] * W)
    r2 = ex * ex + ey * ey
    v = v * np.exp(-r2 ** p["fall"])
    vv = v[..., None]

    col = hue * vv
    if p["ramps"]:
        warm, cold = p["ramps"]
        designed = ramp(warm, v) * (1 - cool) + ramp(cold, v) * cool
        col = col * (1 - p["mix"]) + designed * p["mix"] * np.minimum(1, vv * 6)
        hue = col / np.maximum(col.max(axis=2, keepdims=True), 1e-4)
    else:
        hot = np.clip((vv - 0.78) / 0.22, 0, 1) ** 2      # only the very top goes to cream
        col = col * (1 - p["cream"] * hot) + hexbgr("#fff0d1") * vv * p["cream"] * hot

    # tinted two-tone ground, never black or grey
    t = np.clip(0.5 + 0.45 * ((XX / W - 0.5) + (YY / H - 0.5)) + 0.25 * d1x, 0, 1)[..., None]
    ground = hexbgr(p["ground"][0]) * (1 - t) + hexbgr(p["ground"][1]) * t
    edge = 1 - 0.30 * smoothstep((np.hypot((XX / W - 0.5) / 0.72, (YY / H - 0.5) / 0.72) - 0.45) / 0.6)
    col = col + ground * edge[..., None] * (1 - vv) ** 1.6

    # focal glow at the core
    amt, rad, gcol = p["glow"]
    if amt:
        g = np.exp(-((sx - kx) ** 2 + (sy - ky) ** 2) / (rad * W) ** 2)[..., None]
        col = 1 - (1 - np.clip(col, 0, 1)) * (1 - hexbgr(gcol) * amt * g)

    # up to output size, then the things that need real pixels
    if (cv.w, cv.h) != (W, H):
        up = cv2.INTER_CUBIC if cv.w > W else cv2.INTER_AREA
        col, hue = (cv2.resize(m, (cv.w, cv.h), interpolation=up) for m in (col, hue))
    k = cv.k
    if p["hint"]:
        # a whisper of real filament structure in one region
        lum = cv2.cvtColor(plate(subject, cv.w, cv.h, **frame), cv2.COLOR_BGR2GRAY)
        lum = destar(lum, 5 * k)
        det = np.clip(blur(lum, 0.8 * k) - blur(lum, 5 * k), 0, None)
        s = cv.w / W
        mx = cv2.resize(fx + 0.6 * wx, (cv.w, cv.h), interpolation=cv2.INTER_LINEAR) * s
        my = cv2.resize(fy + 0.6 * wy, (cv.w, cv.h), interpolation=cv2.INTER_LINEAR) * s
        det = _remap(det, mx, my, cv2.INTER_LINEAR)
        ox, oy = cv.grid
        hx, hy = p["hint_at"]
        m = np.exp(-(((ox / cv.w - hx) / 0.22) ** 2 + ((oy / cv.h - hy) / 0.30) ** 2))
        lit = cv2.resize(v, (cv.w, cv.h), interpolation=cv2.INTER_LINEAR)
        col = col + p["hint"] * (det * m * np.minimum(1, lit * 2.5))[..., None] * (0.3 + hue)
    grain = rng.standard_normal((cv.h, cv.w)).astype(np.float32)
    if k > 1.3:                                           # keep grain the same visual size
        grain = blur(grain, 0.3 * k)
        grain /= grain.std() + 1e-6
    return to_u8(np.clip(col, 0, 1) * 0.985 + grain[..., None] * 0.011)
