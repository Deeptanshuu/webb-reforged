"""Scanlines: stacked ridgelines of brightness, nearer lines hiding the ones behind.

Each line is one row of the star-free brightness field, drawn back to front. A line is
coloured along its length by its own height, so flat sky stays dim and the galaxy lights up.
The field is built on the 1600-px design grid; only the drawing is scaled by ``cv.k``.
"""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image, ImageDraw

from ..canvas import Canvas, blur, from_pil, norm, rgb255, text
from ..subjects import Subject
from .contour import drop_islands, field, ramp, safe

# Per-subject tuning. Lengths are design px (1600-wide grid).
#   box          x0, x1, y0, y1 of the block of baselines
#   zoom, at     framing of the subject inside the box, passed to plate()
#   lines, amp   number of lines and height of the tallest peak
#   warm, med, open, peaks, arc   star removal and field options, see contour.field()
#   sx, sy       smoothing along and across the lines
#   soft         share of a wide blur mixed in, rounds off blown-out cores
#   lo, hi, gamma  percentile stretch (lo sets the flat floor) and tone curve
#   island       blobs smaller than this area (px^2) above the floor are flattened
DEFAULT = dict(box=(190, 1410, 250, 770), zoom=1.0, at=(0.5, 0.5), lines=72, amp=220, warm=0.0,
               med=5, open=0, peaks=0, arc=None, sx=2.0, sy=2.5, soft=0.25, lo=30.0, hi=100.0,
               gamma=1.4, island=1200, palette="ember")

TUNE: dict[str, dict] = {
    "m82": dict(zoom=0.97, lines=76, amp=250, open=17, lo=30, gamma=1.5, soft=0.28, island=0,
                palette="ember"),
    "phantom": dict(box=(190, 1410, 280, 760), zoom=0.62, lines=58, amp=170, warm=0.3, med=7,
                    arc=(3, 5), sx=5.0, sy=5.0, soft=0.2, lo=35, hi=99.95, gamma=1.0, island=0,
                    palette="ink"),
    "arp107": dict(box=(190, 1410, 270, 770), zoom=1.15, at=(0.52, 0.46), lines=70, amp=190,
                   warm=0.5, med=9, peaks=21, sx=3.0, sy=3.5, lo=60, hi=99.98, gamma=1.0, island=4000,
                   palette="ice"),
    "twins": dict(box=(190, 1410, 290, 770), zoom=0.95, lines=54, amp=210, warm=0.5, med=7,
                  peaks=9, sx=8.0, sy=7.0, lo=55, hi=99.95, gamma=1.4, palette="ink_blue"),
    "penguin": dict(box=(190, 1410, 250, 780), zoom=0.9, at=(0.56, 0.5), lines=74, amp=190,
                    warm=0.4, med=9, peaks=15, sx=2.5, sy=3.0, lo=45, hi=99.95, gamma=0.9,
                    palette="ember"),
    "centaurus": dict(box=(190, 1410, 300, 760), zoom=1.0, at=(0.5, 0.52), lines=62, amp=210, med=7,
                      peaks=11, sx=3.0, sy=3.5, lo=50, hi=99.95, gamma=1.1, palette="ice"),
    "sombrero": dict(box=(190, 1410, 300, 750), zoom=1.2, lines=60, amp=230, med=9, peaks=45,
                     sx=2.0, sy=2.5, lo=40, hi=99.98, gamma=0.75, soft=0.15, palette="ink"),
}

# bg: ground. ink/faint: caption. ramp: line colour by height, (position, hex) stops.
PALETTES: dict[str, dict] = {
    "ember": dict(bg="#0B0C0F", ink="#E9E4D8", faint="#7C7A75",
                  ramp=[(0, "#4A4B50"), (0.12, "#9A988F"), (0.4, "#EDE7DA"), (0.75, "#F4C98A"),
                        (1, "#F08A4B")]),
    "ice": dict(bg="#090C12", ink="#DDE6EE", faint="#6F7A88",
                ramp=[(0, "#3C4552"), (0.12, "#8793A3"), (0.4, "#E6EEF4"), (0.75, "#9ED6E6"),
                      (1, "#4FA9DA")]),
    "ink": dict(bg="#EFEAE0", ink="#1B1E26", faint="#77736B",
                ramp=[(0, "#A29D94"), (0.1, "#4A4C54"), (0.5, "#1B1E26"), (1, "#D2452B")]),
    "ink_blue": dict(bg="#ECEBE4", ink="#1A2233", faint="#727680",
                     ramp=[(0, "#A3A49E"), (0.1, "#4B5362"), (0.5, "#1A2233"), (1, "#2C5FC4")]),
}


def _ridges(z: np.ndarray, cv: Canvas, box, n_lines: int, amp: float, pal, lw: float = 1.0,
            taper: float = 0.05, seg: int = 3) -> Image.Image:
    """Painter's-algorithm ridgelines, back (top) to front (bottom). Returns PIL RGB at cv size."""
    ss = 2
    s = cv.k * ss                                      # design px -> supersampled px
    W, H = cv.w * ss, cv.h * ss
    x0, x1, y0, y1 = box
    bg = rgb255(pal["bg"])[::-1]
    img = np.empty((H, W, 3), np.uint8)
    img[:] = bg
    samples = int(x1 - x0) + 1
    xs = np.linspace(x0, x1, samples, dtype=np.float32)
    t = (xs - x0) / (x1 - x0)
    edge = np.clip(np.minimum(t, 1 - t) / taper, 0, 1)
    edge = edge * edge * (3 - 2 * edge)
    zh, zw = z.shape
    rows = cv2.resize(z, (samples, zh), interpolation=cv2.INTER_LINEAR)
    lut = (ramp(pal["ramp"])(np.linspace(0, 1, 256))[:, ::-1] * 255 + 0.5).astype(np.uint8)
    bits = 4                                           # sub-pixel bits for cv2
    th = max(1, int(round(lw * s)))
    for i in range(n_lines):
        f = i / (n_lines - 1)
        by = y0 + (y1 - y0) * f
        h = rows[min(int(f * (zh - 1) + 0.5), zh - 1)] * edge
        pts = np.stack([xs * s, (by - amp * h) * s], 1)
        poly = np.vstack([pts, [[x1 * s, H + 10], [x0 * s, H + 10]]])
        cv2.fillPoly(img, [np.round(poly * (1 << bits)).astype(np.int32)], bg,
                     lineType=cv2.LINE_AA, shift=bits)
        ip = np.round(pts * (1 << bits)).astype(np.int32)
        for j in range(0, samples - 1, seg):
            e = min(j + seg, samples - 1)
            col = lut[int(float(h[j:e + 1].mean()) * 255 + 0.5)]
            cv2.polylines(img, [ip[j:e + 1]], False, tuple(int(c) for c in col), thickness=th,
                          lineType=cv2.LINE_AA, shift=bits)
    img = cv2.resize(img, (cv.w, cv.h), interpolation=cv2.INTER_AREA)
    return Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))


def _caption(img: Image.Image, cv: Canvas, s: Subject, pal, box, n_lines: int) -> Image.Image:
    """Short name and details under the block, left; line count and instrument, right."""
    d = ImageDraw.Draw(img)
    k = cv.k
    f_t, f_s = cv.font("futura", 13), cv.font("mono", 10)
    name = s.name.upper()
    left = [v.upper() for v in (("" if name == s.short.upper() else name), s.catalogue,
                                s.constellation) if v]
    inst = "JWST" if s.instrument.upper() == "JWST" else f"JWST {s.instrument.upper()}"
    right = f"{n_lines} LINES / {s.distance.upper()} / {inst}"
    y = cv.h - 62 * k
    text(d, (box[0] * k, y), s.short, f_t, rgb255(pal["ink"]), tracking=4.4 * k)
    text(d, (box[0] * k, y + 21 * k), safe(" / ".join(left), f_s), f_s, rgb255(pal["faint"]),
         tracking=0.8 * k)
    text(d, (box[1] * k, y + 21 * k), safe(right, f_s), f_s, rgb255(pal["faint"]),
         tracking=0.8 * k, anchor="r")
    return img


def render(subject: Subject, cv: Canvas, originals: str) -> np.ndarray:
    t = {**DEFAULT, **TUNE.get(subject.key, {})}
    pal = PALETTES[t["palette"]]
    x0, x1, y0, y1 = t["box"]
    zw, zh = int(x1 - x0), int(y1 - y0)
    z = field(subject, originals, zw, zh, **t)
    z = cv2.GaussianBlur(z, (0, 0), sigmaX=t["sx"], sigmaY=t["sy"])
    z = (1 - t["soft"]) * z + t["soft"] * blur(z, 14)
    z = norm(z, t["lo"], t["hi"]) ** t["gamma"]
    z = drop_islands(z, 0.04, t["island"], grow=15, floor=0.0)
    v = np.linspace(0, 1, zh, dtype=np.float32)
    v = np.clip(np.minimum(v, 1 - v) / 0.06, 0, 1)
    z = z * (v * v * (3 - 2 * v))[:, None]           # first and last lines stay flat
    img = _ridges(z, cv, t["box"], t["lines"], t["amp"], pal)
    img = _caption(img, cv, subject, pal, t["box"], t["lines"])
    return from_pil(img)
