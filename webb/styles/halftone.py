"""Halftone poster: two dot screens, big Helvetica label, info row under a rule.

Uses the same structure/body separation as the screen print (see ``riso.py``). The body
field prints on a 45 degree screen, the structure field on a finer 15 degree screen in the
accent ink. All lengths, the dot pitch included, are design px scaled by ``cv.k``.
"""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image, ImageDraw

from ..canvas import DESIGN_W, Canvas, blur, from_pil, hexbgr, lerp, rgb255, text, to_pil_rgb
from ..subjects import Subject
from . import riso
from .riso import LUM, PALE, PURPLE, halftone, layers, multiply_ink, opaque_ink

PAPER = "#ECE9E1"
BLACK = "#141414"

# Per-subject tuning.
#   paper, inks (body ink, structure ink), dark (light dots on a dark sheet)
#   label            colour of the big label and rule (default: body ink, or structure ink on dark)
#   zoom, at         framing: the galaxy sits right of centre, clear of the label
#   s_gamma, b_gamma tone curves of the two screens (lower = heavier dots)
#   s_floor          structure level below which nothing prints
# Any key of riso.TUNE (channel mixes, percentiles, thresholds, fall) can be overridden here;
# what is not listed is inherited from the screen-print tuning of the same subject.
TUNE: dict[str, dict] = {
    "m82": dict(paper=PAPER, inks=(BLACK, "#E23A1C"), zoom=1.0, at=(0.625, 0.445), b_gamma=1.3),
    "phantom": dict(paper="#1E36B4", dark=True, inks=("#FF6A3D", "#EFEBDD"),
                    zoom=0.9, at=(0.60, 0.43), fall=(0.40, 0.56, 0.60, 1.0), s_gamma=0.8),
    "arp107": dict(paper="#E9E6DC", inks=(BLACK, "#1F4FD8"), zoom=1.45, at=(0.60, 0.46)),
    "twins": dict(paper="#EDE8E0", inks=(BLACK, "#E0257A"), zoom=0.98, at=(0.52, 0.50),
                  b_med=41, b_blur=10, b_range=(0.45, 1.0)),
    "penguin": dict(paper=PAPER, inks=(BLACK, "#F26A1B"), zoom=0.9, at=(0.72, 0.50),
                    b_range=(0.5, 1.0)),
    "centaurus": dict(paper="#E8E6E1", inks=("#6A3FD0", BLACK), label=BLACK,
                      zoom=1.05, at=(0.52, 0.50), s_pct=(45, 99.7), s_gamma=0.9),
    "sombrero": dict(paper="#131313", dark=True, inks=("#F2C230", "#EEE9DC"),
                     zoom=1.5, at=(0.50, 0.52), s_gamma=0.6),
}

DEFAULTS = dict(dark=False, label=None, s_gamma=0.7, b_gamma=0.85, s_floor=0.10)

M = 56            # margin
RULE = 132        # rule sits this far above the bottom edge
BIG = 200         # label size
BIG_MAX = 0.44    # label never wider than this share of the frame


def tuning(key: str) -> dict:
    return {**riso.tuning(key), **DEFAULTS, **TUNE.get(key, {})}


def info(s: Subject) -> list[tuple[str, str]]:
    """Info row, from Subject fields only. Empty fields are left out."""
    rows = [("Object", s.name), ("Catalogue", s.catalogue), ("Constellation", s.constellation),
            ("Distance", s.distance), ("Right ascension", s.ra), ("Declination", s.dec),
            ("Instrument", s.instrument)]
    return [(a, b) for a, b in rows if b]


def _big_font(cv: Canvas, d: ImageDraw.ImageDraw, label: str):
    """Largest label font that fits ``BIG_MAX`` of the width. Returns (font, tracking)."""
    size = BIG
    while True:
        f = cv.font("helv-bold", size)
        tr = -0.035 * size * cv.k
        wd = sum(d.textlength(ch, font=f) for ch in label) + tr * (len(label) - 1)
        if wd <= BIG_MAX * cv.w or size <= 60:
            return f, tr
        size -= 4


def _label_mask(cv: Canvas, label: str) -> np.ndarray:
    """Soft mask of the big label, a little fatter than the letters, to keep dots off it."""
    im = Image.new("L", (cv.w, cv.h), 0)
    d = ImageDraw.Draw(im)
    f, tr = _big_font(cv, d, label)
    text(d, (cv.px(M) - 0.045 * f.size, cv.px(M)), label, f, 255, tr)
    m = np.asarray(im, np.float32) / 255
    r = cv.px(9) | 1
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    return blur(m, 1.2 * cv.k)


def swiss_type(pil, cv: Canvas, s: Subject, fg: str, dim: tuple[int, int, int]) -> None:
    d = ImageDraw.Draw(pil)
    k = cv.k
    m = cv.px(M)
    col = rgb255(fg)
    f, tr = _big_font(cv, d, s.short)
    text(d, (m - 0.045 * f.size, m), s.short, f, col, tr)

    y = cv.h - cv.px(RULE)
    # On macOS, FreeType can fail measuring Helvetica below 8 px. Typeset
    # the small caption at design size, then scale just that strip to fit.
    if round(12 * k) < 8:
        strip = Image.new("RGB", (DESIGN_W, RULE), pil.getpixel((0, cv.h - 1)))
        _caption(ImageDraw.Draw(strip), Canvas(DESIGN_W, RULE), s, col, dim, 0)
        pil.paste(strip.resize((cv.w, cv.h - y), Image.Resampling.LANCZOS), (0, y))
    else:
        _caption(d, cv, s, col, dim, y)
    d.rectangle((m, y, cv.w - m, y + cv.px(2) - 1), fill=col)


def _caption(d, cv: Canvas, s: Subject, col, dim, y: int) -> None:
    k, m = cv.k, cv.px(M)
    fl, fv = cv.font("helv", 12), cv.font("helv-bold", 19)
    rows = info(s)
    widths = [max(d.textlength(a, font=fl), d.textlength(b, font=fv)) for a, b in rows]
    gap = (cv.w - 2 * m - sum(widths)) / max(1, len(rows) - 1)
    x = float(m)
    for (lab, val), wd in zip(rows, widths):
        text(d, (x, y + 20 * k), lab, fl, dim, 0.3 * k)
        text(d, (x, y + 44 * k), val, fv, col, -0.2 * k)
        x += wd + gap


def render(subject: Subject, cv: Canvas, originals: str) -> np.ndarray:
    t = tuning(subject.key)
    k = cv.k
    L = layers(subject, cv, originals, t, coarse=2.4)
    body_ink, struct_ink = t["inks"]

    live = np.ones((cv.h, cv.w), np.float32)
    live[cv.h - cv.px(RULE):] = 0                       # nothing prints below the rule
    live *= 1 - _label_mask(cv, subject.short)
    live *= 1 - L.fall

    s = lerp(L.s, t["s_floor"], 1.0) ** t["s_gamma"]
    b = L.b ** t["b_gamma"]
    kd = halftone(b * live, 6 * k, 45, gain=0.70)
    sd = halftone(s * live, 5 * k, 15, gain=0.66)

    c = np.ones((cv.h, cv.w, 3), np.float32) * hexbgr(t["paper"])
    if t["dark"]:
        c = opaque_ink(c, sd, struct_ink)
        c = opaque_ink(c, kd, body_ink)
        fg = t["label"] or struct_ink
    else:
        c = multiply_ink(c, sd, struct_ink)
        c = multiply_ink(c, kd, body_ink)
        fg = t["label"] or body_ink
    dim = tuple(int(v) for v in (0.55 * np.array(rgb255(fg)) + 0.45 * np.array(rgb255(t["paper"]))))

    pil = to_pil_rgb(c)
    swiss_type(pil, cv, subject, fg, dim)
    return from_pil(pil)
