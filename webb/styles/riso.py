"""Screen print: three spot inks, slightly misregistered, on textured paper.

The source is split into two fields taken from the subject's own colours:

- ``structure``: the detailed part (plume, arms, dust lanes). It prints as a flat ragged
  stencil in ink 1 with ink 2 overprinted as filaments plus a dot tint.
- ``body``: the smooth part (stellar disk, core glow). It prints in ink 3 as a dot tint
  that goes solid where it is densest.

Every length is in design px (1600-wide grid) and scaled by ``cv.k``. Textures are made on
the design grid and enlarged, so a 1600 and a 3840 render are the same print.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from PIL import ImageDraw

from ..canvas import Canvas, DESIGN_W, blur, from_pil, hexbgr, lerp, rgb255, text, to_pil_rgb
from ..subjects import Subject, destar, plate

# Channel mixes (weights on r, g, b). "pale" keeps only low-saturation light (starlight).
WARM = dict(r=1.0, b=-1.0)                 # dust and gas glowing red/orange
DUST = dict(r=1.0, b=-0.55)                # warm, but keeps yellow-white knots too
COOL = dict(b=1.0, pale=True)              # blue-white starlight
BLUE = dict(b=1.0, r=-0.55)                # strictly bluer than red
LUM = dict(r=0.3, g=0.5, b=0.2)
PALE = dict(r=0.3, g=0.5, b=0.2, pale=True)
PURPLE = dict(r=0.6, b=0.6, g=-1.2)

CREAM = "#EFE7D6"

# Per-subject tuning.
#   paper, inks (base, detail, body), dark (light inks on dark stock)
#   zoom, at         framing passed to plate()
#   structure, body  channel mixes
#   s_pct            percentiles that map the structure field to 0..1
#   s_ridge          high-pass sigma: keep only narrow features of the structure field
#   b_med, b_blur    median and blur (design px) that smooth the body field
#   b_range          body field levels (fraction of its 99.8th percentile) mapped to 0..1
#   base, fil, solid stencil thresholds: base ink, detail ink, solid body ink
#   tint             strength of the detail ink's dot tint
#   keep             what counts as subject: (structure level, body level) for the mask
#   knock            how much the body field erases the structure under it
#   min_frac         smallest region (fraction of the frame) kept as subject
#   speck            smallest stencil blob kept (design px area)
#   s_destar         median (design px) that removes stars from the structure field
#   fall             (rx, ry, r0, r1) fade-out ellipse around ``at`` in frame fractions
TUNE: dict[str, dict] = {
    "m82": dict(paper=CREAM, inks=("#F7B21A", "#F2506E", "#27408B"),
                structure=WARM, body=COOL),
    "phantom": dict(paper="#F1EADB", inks=("#7FD0E0", "#2B4BA0", "#FF5A36"),
                    zoom=0.92, at=(0.5, 0.5), structure=DUST, body=BLUE,
                    s_pct=(40, 99.6), b_range=(0.55, 1.0), b_med=31, b_blur=12, knock=1.0,
                    fall=(0.36, 0.52, 0.55, 1.0)),
    "arp107": dict(paper="#ECE8DD", inks=("#FFC940", "#E8452C", "#00838A"),
                   zoom=1.4, at=(0.5, 0.52), structure=WARM, body=PALE,
                   b_med=15, b_blur=5, min_frac=0.012),
    "twins": dict(paper="#F3E8DC", inks=("#FF8FA3", "#6A3FA0", "#F5B21E"),
                  zoom=0.95, structure=WARM, body=PALE, b_med=21, b_blur=6),
    "penguin": dict(paper=CREAM, inks=("#FF9A3C", "#C2334F", "#3F9FD8"),
                    zoom=1.0, at=(0.56, 0.5), structure=WARM, body=PALE,
                    b_med=21, b_blur=7, b_range=(0.42, 1.0), speck=500),
    "centaurus": dict(paper="#14182B", dark=True, inks=("#5C7FD0", "#EDE6D4", "#F04E98"),
                      zoom=1.1, structure=LUM, body=PURPLE, s_pct=(55, 99.7),
                      b_med=15, b_blur=6, b_range=(0.3, 1.0)),
    "sombrero": dict(paper="#1B1524", dark=True, inks=("#8A63D2", "#F3E9D2", "#F2B13A"),
                     zoom=1.12, structure=PURPLE, body=LUM, s_destar=11,
                     s_pct=(80, 99.8), fil=0.72, tint=0.3, b_med=15, b_blur=6, b_range=(0.3, 1.0)),
}

DEFAULTS = dict(dark=False, zoom=1.0, at=(0.5, 0.5), s_pct=(5, 99.8), s_ridge=0.0,
                b_med=31, b_blur=9.0, b_range=(0.2, 0.95), base=0.085, fil=0.56, solid=0.62,
                tint=0.42, keep=(0.10, 0.12), fall=None, knock=0.0, min_frac=0.004, speck=60,
                s_destar=3)


def tuning(key: str, table: dict[str, dict] = TUNE) -> dict:
    return {**DEFAULTS, **table.get(key, {})}


# ---------------------------------------------------------------- separation
def mix(im: np.ndarray, spec: dict) -> np.ndarray:
    """Weighted channel mix of a BGR image, clipped at 0."""
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    f = spec.get("r", 0) * r + spec.get("g", 0) * g + spec.get("b", 0) * b
    if spec.get("pale"):
        f = f * (1 - np.clip((r - b) / (r + 0.05) * 1.6, 0, 1))
    return np.clip(f, 0, 1)


def ridges(f: np.ndarray, s: float, gain: float) -> np.ndarray:
    """Field plus its local-contrast residual, so filaments stand out."""
    return np.clip(f + gain * (f - blur(f, s)), 0, 1)


def _pnorm(a: np.ndarray, lo: float, hi: float) -> np.ndarray:
    a0, a1 = np.percentile(a[::4, ::4], [lo, hi])
    return np.clip((a - a0) / (a1 - a0 + 1e-6), 0, 1)


def _open(a: np.ndarray, d: float) -> np.ndarray:
    d = max(3, int(round(d)) | 1)
    return cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))


def keep_big(alpha: np.ndarray, min_area: float) -> np.ndarray:
    """Drop connected blobs smaller than ``min_area`` px (stray stars, far galaxies)."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats((alpha > 0.5).astype(np.uint8), connectivity=8)
    ok = stats[:, cv2.CC_STAT_AREA] >= min_area
    ok[0] = False
    grown = cv2.dilate(ok[lab].astype(np.uint8), np.ones((3, 3), np.uint8))
    return alpha * grown


@dataclass
class Layers:
    s: np.ndarray       # structure, fine, 0..1
    sbody: np.ndarray   # structure, smoothed
    b: np.ndarray       # body, smooth, 0..1
    fall: np.ndarray    # 0 inside the subject, 1 at the rim (zeros when no fall-off)


def layers(subject: Subject, cv: Canvas, originals: str, t: dict, *, coarse: float = 1.0) -> Layers:
    """Frame the subject and split it into structure and body fields, background removed.

    ``coarse`` > 1 smooths the structure field more (for wide dot screens).
    """
    k = cv.k
    im = plate(subject, cv.w, cv.h, zoom=t["zoom"], at=t["at"], originals=originals)

    s = mix(im, t["structure"])
    s = blur(destar(s, t["s_destar"] * coarse * k), 0.9 * coarse * k)
    if t["s_ridge"]:
        s = np.clip(s - blur(s, t["s_ridge"] * k), 0, 1)
    s = _pnorm(s, *t["s_pct"])

    b = blur(destar(mix(im, t["body"]), t["b_med"] * k), t["b_blur"] * k)
    b = b / (np.percentile(b[::4, ::4], 99.8) + 1e-6)
    b = lerp(b, *t["b_range"]).astype(np.float32)

    # subject mask: big connected regions of either field
    ks, kb = t["keep"]
    m = ((blur(s, 8 * k) > ks) | (b > kb)).astype(np.float32)
    m = keep_big(m, t["min_frac"] * cv.w * cv.h)
    d = cv.px(14) | 1
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))
    m = blur(m, 5 * k)
    s, b = s * m, b * m
    if t["knock"]:
        s = s * (1 - np.clip(t["knock"] * b * 1.5, 0, 1))

    fall = np.zeros((cv.h, cv.w), np.float32)
    if t["fall"]:
        rx, ry, r0, r1 = t["fall"]
        xx, yy = cv.grid
        rad = np.hypot((xx - t["at"][0] * cv.w) / (rx * cv.w), (yy - t["at"][1] * cv.h) / (ry * cv.h))
        fall = lerp(rad, r0, r1).astype(np.float32)
    return Layers(s, blur(s, 2.5 * k), b, fall)


# ---------------------------------------------------------------- print model
class Tex:
    """Print textures drawn on the design grid and enlarged to the output size."""

    def __init__(self, cv: Canvas, seed: int):
        self.cv = cv
        self.rng = np.random.default_rng(seed)
        self.dw, self.dh = DESIGN_W, max(2, round(DESIGN_W * cv.h / cv.w))

    def _up(self, a: np.ndarray) -> np.ndarray:
        return cv2.resize(a, (self.cv.w, self.cv.h), interpolation=cv2.INTER_CUBIC)

    def noise(self, scale: float, amp: float) -> np.ndarray:
        n = self.rng.standard_normal((max(2, int(self.dh / scale)), max(2, int(self.dw / scale))))
        return self._up(n.astype(np.float32)) * amp

    def fibres(self, amp: float) -> np.ndarray:
        f = self.rng.standard_normal((self.dh, self.dw)).astype(np.float32)
        return self._up(cv2.GaussianBlur(f, (0, 0), sigmaX=9, sigmaY=0.6)) * amp * 6

    def pinholes(self, rate: float) -> np.ndarray:
        holes = (self.rng.random((self.dh, self.dw)) < rate).astype(np.float32)
        return np.clip(self._up(cv2.GaussianBlur(holes, (0, 0), 0.7)) * 2.2, 0, 1)

    def paper(self, colour: str, fibre: float = 0.012, tooth: float = 0.02) -> np.ndarray:
        base = np.ones((self.cv.h, self.cv.w, 3), np.float32) * hexbgr(colour)
        t = self.noise(1.0, tooth) + self.noise(3, tooth * 0.6) + self.noise(140, fibre) + self.fibres(fibre)
        return base * (1 + t[..., None])

    def band(self, field: np.ndarray, thr: float, rough: float = 0.03, soft: float = 0.012) -> np.ndarray:
        """Flat stencil: threshold a smooth field, with slightly ragged edges."""
        f = field + self.noise(2.2, rough * 0.5) + self.noise(7, rough)
        return np.clip((f - thr) / soft + 0.5, 0, 1)

    def inked(self, alpha: np.ndarray, density: float = 0.92, speck: float = 0.012,
              mottling: float = 0.10) -> np.ndarray:
        """Ink laydown: uneven density, pinholes, fine grain."""
        a = alpha * (density + self.noise(60, mottling * 0.5) + self.noise(1.0, mottling * 0.9))
        return np.clip(a * (1 - self.pinholes(speck)), 0, 1)


def halftone(field: np.ndarray, pitch: float, angle: float, gain: float = 0.74,
             soft: float = 0.9) -> np.ndarray:
    """Round-dot screen, ``pitch`` in output px. Dot area follows the field; returns coverage."""
    h, w = field.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.deg2rad(angle)
    c, s = np.float32(np.cos(t)), np.float32(np.sin(t))
    u = (xx * c + yy * s) / pitch
    v = (-xx * s + yy * c) / pitch
    uc, vc = np.round(u), np.round(v)
    d = np.hypot(u - uc, v - vc) * pitch
    val = cv2.remap(field.astype(np.float32), (uc * c - vc * s) * pitch, (uc * s + vc * c) * pitch,
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    rad = pitch * gain * np.sqrt(np.clip(val, 0, 1))
    return np.clip((rad - d) / soft + 0.5, 0, 1) * (rad > 0.07 * pitch)


def misregister(alpha: np.ndarray, dx: float, dy: float, rot: float = 0.0) -> np.ndarray:
    h, w = alpha.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, 1.0)
    M[0, 2] += dx
    M[1, 2] += dy
    return cv2.warpAffine(alpha, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)


def multiply_ink(c: np.ndarray, alpha: np.ndarray, ink: str) -> np.ndarray:
    return c * (1 - alpha[..., None] * (1 - hexbgr(ink)))


def opaque_ink(c: np.ndarray, alpha: np.ndarray, ink: str, sheen: np.ndarray | None = None) -> np.ndarray:
    col = np.ones_like(c) * hexbgr(ink)
    if sheen is not None:
        col = col * sheen[..., None]
    a = alpha[..., None]
    return c * (1 - a) + col * a


def _luma(h: str) -> float:
    r, g, b = rgb255(h)
    return 0.3 * r + 0.59 * g + 0.11 * b


# ---------------------------------------------------------------- furniture
def caption(s: Subject) -> tuple[str, str]:
    """Bold lead and the rest of the left caption line, from Subject fields only."""
    name = s.name.upper()
    if name.startswith(s.short.upper()):
        lead, rest = s.short.upper(), name[len(s.short):].strip()
    else:
        lead, rest = s.short.upper(), name
    parts = [p for p in (rest, s.catalogue.upper(), s.distance.upper()) if p]
    return lead, "    ".join(parts)


def furniture(pil, cv: Canvas, s: Subject, ink: str, swatches: tuple[str, ...]) -> None:
    d = ImageDraw.Draw(pil)
    k = cv.k
    f1, fb = cv.font("futura", 12), cv.font("futura-bold", 12)
    m = 44 * k
    col = rgb255(ink)
    lead, rest = caption(s)
    y = cv.h - m - 9 * k
    wb = text(d, (m, y), lead, fb, col, 2.6 * k)
    text(d, (m + wb + 22 * k, y), rest, f1, col, 2.6 * k)
    right = "    ".join([s.constellation.upper(), s.instrument.upper(), "THREE-COLOUR PRINT"])
    text(d, (cv.w - m, y), right, f1, col, 2.6 * k, anchor="r")
    for i, sw in enumerate(swatches):
        x = cv.w - m - 12 * k - i * 20 * k
        d.ellipse((x, m, x + 12 * k, m + 12 * k), fill=rgb255(sw))
    x0, y0, r, lw = m + 7 * k, m + 7 * k, 8 * k, cv.px(1)
    d.ellipse((x0 - r * 0.55, y0 - r * 0.55, x0 + r * 0.55, y0 + r * 0.55), outline=col, width=lw)
    d.line((x0 - r, y0, x0 + r, y0), fill=col, width=lw)
    d.line((x0, y0 - r, x0, y0 + r), fill=col, width=lw)


# ---------------------------------------------------------------- render
def render(subject: Subject, cv: Canvas, originals: str) -> np.ndarray:
    t = tuning(subject.key)
    k = cv.k
    L = layers(subject, cv, originals, t)
    tex = Tex(cv, 7)
    base_ink, detail_ink, body_ink = t["inks"]
    small = t["speck"] * k * k                                  # px area below which a blob is dropped

    body = L.sbody * (1 - L.fall)
    fil = ridges(L.s, 6 * k, 2.6) * (1 - L.fall)
    hot = tex.band(L.sbody, 0.80, soft=0.02)

    base = keep_big(tex.band(_open(body, 7 * k), t["base"], rough=0.02), small)
    d_tint = halftone(lerp(body, 0.10, 0.70) * t["tint"], 4.6 * k, 75)
    d_sol = keep_big(tex.band(fil, t["fil"], rough=0.015), small * 0.25)
    detail = np.maximum(d_sol, d_tint) * (1 - hot)
    b_tint = halftone(np.minimum(L.b * 1.1, 0.60), 5.2 * k, 15)
    b_sol = tex.band(L.b, t["solid"], rough=0.012)
    bod = np.maximum(b_tint, b_sol)

    bod = misregister(bod, 3.5 * k, -2.0 * k, 0.05)
    detail = misregister(detail, -2.5 * k, 2.5 * k, -0.06)
    if t["dark"]:
        sheen = 1 + tex.noise(300, 0.09) + tex.noise(1.0, 0.08)
        c = tex.paper(t["paper"], fibre=0.03, tooth=0.05) + tex.noise(1.0, 0.006)[..., None]
        c = opaque_ink(c, tex.inked(base, 0.94, 0.012, 0.12), base_ink, sheen)
        c = opaque_ink(c, tex.inked(bod, 0.95, 0.008, 0.08), body_ink, sheen)
        c = opaque_ink(c, tex.inked(detail, 0.96, 0.010, 0.10), detail_ink, sheen)
        type_ink = max(t["inks"], key=_luma)
    else:
        c = tex.paper(t["paper"])
        c = multiply_ink(c, tex.inked(base, 0.95, 0.004), base_ink)
        c = multiply_ink(c, tex.inked(bod, 0.90, 0.010), body_ink)
        c = multiply_ink(c, tex.inked(detail, 0.90, 0.012), detail_ink)
        type_ink = min(t["inks"], key=_luma)

    pil = to_pil_rgb(c)
    furniture(pil, cv, subject, type_ink, (base_ink, detail_ink, body_ink))
    return from_pil(pil)
