"""Contour map: brightness contours with tinted bands and printed-map furniture.

The brightness field is always built on the 1600-px design grid, so the lines are the
same at every output size; only the drawing is scaled by ``cv.k``.
"""
from __future__ import annotations

import cv2
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image, ImageDraw

from ..canvas import DESIGN_W, Canvas, blur, from_pil, hexrgb, norm, rgb255, text
from ..subjects import Subject, destar, plate

# Per-subject tuning. Lengths are design px (1600-wide grid).
#   zoom, at     framing passed to plate()
#   warm         lift for red-over-blue areas (dust) on top of plain luminance
#   med, open    star removal: median size, then grey opening size (0 = skip; it eats thin arms)
#   peaks        removes bright blobs narrower than this but keeps thin connected arms (0 = skip)
#   arc          (radial px, degrees): extra blur along circles round the centre; joins the
#                dust filaments of a face-on spiral into arms
#   sigma        smoothing before contouring
#   lo, hi, gamma  percentile stretch and tone curve of the field
#   levels, first, last, major   number of contour levels, their range, every n-th drawn heavy
#   island       closed blobs smaller than this area (px^2) at the lowest level are dropped
DEFAULT = dict(zoom=1.0, at=(0.5, 0.5), warm=0.0, med=5, open=0, peaks=0, arc=None, sigma=4.0, lo=2.0, hi=99.9,
               gamma=0.6, levels=18, first=0.15, last=0.97, major=5, island=900,
               palette="paper_warm")

TUNE: dict[str, dict] = {
    "m82": dict(zoom=0.96, warm=1.2, open=21, sigma=4.0, hi=99.97, gamma=0.55, levels=25,
                island=500, palette="paper_warm"),
    "phantom": dict(zoom=0.95, warm=1.5, med=7, arc=(3, 5), sigma=4.0, lo=10, hi=99.9, gamma=0.9,
                    levels=8, first=0.2, last=0.92, major=3, island=2500, palette="night_blue"),
    "arp107": dict(zoom=1.5, at=(0.52, 0.5), warm=0.6, med=9, peaks=23, sigma=3.5, lo=40, hi=99.9,
                   gamma=0.5, levels=14, first=0.14, major=4, island=2500, palette="paper_cool"),
    "twins": dict(zoom=1.0, at=(0.47, 0.48), warm=0.5, med=7, peaks=9, sigma=5.0, lo=45, hi=99.9,
                  gamma=0.7, levels=11, first=0.14, major=3, island=3000, palette="night_ember"),
    "penguin": dict(zoom=1.0, warm=0.4, med=9, peaks=15, sigma=4.5, lo=30, hi=99.9, gamma=0.5,
                    levels=16, first=0.16, major=4, island=2500, palette="paper_rose"),
    "centaurus": dict(zoom=1.25, med=7, peaks=11, sigma=6.0, lo=35, hi=99.9, gamma=0.7,
                      levels=12, first=0.14, major=4, island=2500, palette="night_blue"),
    "sombrero": dict(zoom=1.45, med=9, peaks=45, sigma=3.0, lo=40, hi=99.95, gamma=0.5, levels=16,
                     first=0.14, major=4, island=1500, palette="paper_cool"),
}

# paper/ink: ground and furniture. tints: band colours faint -> bright. lines: None = one ink,
# else a ramp so each contour is coloured by its level (dark grounds).
PALETTES: dict[str, dict] = {
    "paper_warm": dict(paper="#F2EDE2", ink="#22304F", faint="#5B6680", tint_gamma=1.6, lines=None,
                       tints=["#F2EDE2", "#EFE3CF", "#EBCFAE", "#E6AE86", "#DD7F5B", "#C8452F"]),
    "paper_cool": dict(paper="#EEEEE6", ink="#1E3B40", faint="#5E7478", tint_gamma=1.3, lines=None,
                       tints=["#EEEEE6", "#DFE8DF", "#BFD8D0", "#8DBFC0", "#5797AE", "#2F6591"]),
    "paper_rose": dict(paper="#F3ECE4", ink="#3B2532", faint="#7A6570", tint_gamma=1.4, lines=None,
                       tints=["#F3ECE4", "#F1E0D2", "#EFCBB4", "#E9A98F", "#D97A74", "#A8475F"]),
    "night_blue": dict(paper="#0D1220", ink="#8A97AD", faint="#6C7A92", tint_gamma=1.0,
                       tints=["#0D1220", "#13203A", "#1B3154", "#27466F", "#356088", "#4A7DA0"],
                       lines=["#3A5F86", "#4F8FA0", "#9CC5B0", "#EBD9A8", "#F2A46B", "#EE6A4C"]),
    "night_ember": dict(paper="#14110F", ink="#A79A8A", faint="#7D7266", tint_gamma=1.0,
                        tints=["#14110F", "#1E1714", "#2C1D18", "#40241C", "#582B20", "#743324"],
                        lines=["#6B4A3C", "#A0603F", "#D98A4A", "#F0BE78", "#F6E3B8", "#FFF6E4"]),
}


# ---------------------------------------------------------------- shared with scanlines

def ramp(stops):
    """Colour ramp from hex stops (evenly spaced, or (pos, hex) pairs). f(v) -> RGB 0..1."""
    if isinstance(stops[0], str):
        stops = list(zip(np.linspace(0, 1, len(stops)), stops))
    pos = np.array([p for p, _ in stops], np.float32)
    cols = np.stack([hexrgb(c) for _, c in stops])

    def f(v):
        v = np.clip(np.asarray(v, np.float32), 0, 1)
        return np.stack([np.interp(v, pos, cols[:, i]) for i in range(3)], -1)
    return f


def field(s: Subject, originals: str, w: int, h: int, *, zoom=1.0, at=(0.5, 0.5), warm=0.0,
          med=5, open=0, peaks=0, arc=None, **_) -> np.ndarray:
    """Star-free brightness of the framed subject, 0..1, w x h."""
    p = plate(s, w, h, zoom=zoom, at=at, originals=originals)
    lum = 0.25 * p[..., 0] + 0.45 * p[..., 1] + 0.30 * p[..., 2]
    lum = lum + warm * np.clip(p[..., 2] - p[..., 0], 0, 1)
    lum = lum / max(float(lum.max()), 1e-6)
    g = destar(lum, med)
    if open:
        k = int(open) | 1
        g = cv2.morphologyEx(g, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    if peaks:
        g = _flatten_peaks(g, int(peaks) | 1)
    if arc:
        g = _arc_blur(g, (at[0] * w, at[1] * h), *arc)
    return g


def _arc_blur(g: np.ndarray, centre, sigma_r: float, sigma_deg: float) -> np.ndarray:
    """Blur along circles around ``centre`` (in log-polar space), so spiral arms join into arcs."""
    h, w = g.shape
    cx, cy = centre
    nr, na, pad = 600, 1440, 240                       # log-radius bins, angle bins, wrap margin
    lmax = float(np.log(np.hypot(max(cx, w - cx), max(cy, h - cy))))
    r = np.exp(np.arange(nr, dtype=np.float32) * np.float32(lmax / (nr - 1)))[None, :]
    th = (np.arange(-pad, na + pad, dtype=np.float32) * np.float32(2 * np.pi / na))[:, None]
    pol = cv2.remap(g, np.float32(cx) + r * np.cos(th), np.float32(cy) + r * np.sin(th), cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_REPLICATE)   # rows = angle (wrapped), cols = log r
    pol = cv2.GaussianBlur(pol, (0, 0), sigmaX=sigma_r, sigmaY=sigma_deg * na / 360)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    col = np.log(np.maximum(np.hypot(dx, dy), 1.0)) / lmax * (nr - 1)
    row = np.mod(np.arctan2(dy, dx), 2 * np.pi) / (2 * np.pi) * na + pad
    return cv2.remap(pol, col.astype(np.float32), row.astype(np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)


def _flatten_peaks(g: np.ndarray, k: int) -> np.ndarray:
    """Opening by reconstruction: removes bright blobs narrower than k, keeps thin connected arms."""
    mask = (np.clip(g, 0, 1) * 255).astype(np.uint8)
    marker = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    k3 = np.ones((3, 3), np.uint8)
    for i in range(2000):
        nxt = cv2.min(cv2.dilate(marker, k3), mask)
        if i % 16 == 15 and not cv2.countNonZero(cv2.absdiff(nxt, marker)):
            break
        marker = nxt
    return marker.astype(np.float32) / 255


def drop_islands(z: np.ndarray, level: float, min_area: float, grow: int = 9,
                 floor: float | None = None) -> np.ndarray:
    """Flatten blobs above ``level`` whose area is under ``min_area`` (background galaxies).

    Flattened areas are capped at ``floor`` (default: just under ``level``).
    """
    if min_area <= 0:
        return z
    n, lab, stats, _ = cv2.connectedComponentsWithStats((z > level).astype(np.uint8), connectivity=8)
    keep = stats[:, cv2.CC_STAT_AREA] >= min_area
    keep[0] = False
    km = keep[lab].astype(np.uint8)
    km = cv2.dilate(km, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
    km = blur(km.astype(np.float32), grow / 3)
    return z * km + np.minimum(z, level * 0.7 if floor is None else floor) * (1 - km)


def caption(s: Subject) -> tuple[str, str, list[str]]:
    """Title, sub-line and coordinate lines, from Subject fields only."""
    name = s.name.upper()
    title = name if name.startswith(s.short.upper()) else f"{s.short}  {name}"
    sub = " / ".join(v.upper() for v in (s.catalogue, s.constellation, s.distance) if v)
    inst = "JWST" if s.instrument.upper() == "JWST" else f"JWST {s.instrument.upper()}"
    return title, sub, [f"RA {s.ra}", f"DEC {s.dec}", inst]


_SUBS = {"′": "'", "″": '"', "−": "-", "°": " "}


def safe(s: str, font) -> str:
    """Swap characters the font lacks for ASCII ones."""
    missing = bytes(font.getmask("￿"))
    return "".join(_SUBS[c] if c in _SUBS and bytes(font.getmask(c)) == missing else c for c in s)


# ---------------------------------------------------------------- drawing

def _lines(z, levels, cv: Canvas, pal, major):
    """Tinted bands and contour lines at output size. Returns PIL RGB."""
    ss = 2 if cv.w < 2400 else 1
    fig = Figure(figsize=(cv.w / 100, cv.h / 100), dpi=100 * ss)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    fig.patch.set_facecolor(pal["paper"])
    ax.set_xlim(0, cv.w)
    ax.set_ylim(cv.h, 0)
    xs = (np.arange(z.shape[1]) + 0.5) * cv.w / z.shape[1]
    ys = (np.arange(z.shape[0]) + 0.5) * cv.h / z.shape[0]
    n = len(levels)
    tint = ramp(pal["tints"])
    bands = [tuple(c) for c in tint(np.linspace(0, 1, n + 1) ** pal["tint_gamma"])]
    ax.contourf(xs, ys, z, levels=[-1, *levels, 2], colors=bands, antialiased=True)
    line = ramp(pal["lines"]) if pal["lines"] else None
    pt = 0.72 * cv.k                                  # one design px in points
    for i, lv in enumerate(levels):
        is_major = i % major == major - 1
        col = tuple(line(i / (n - 1))) if line else pal["ink"]
        ax.contour(xs, ys, z, levels=[lv], colors=[col],
                   linewidths=(1.5 if is_major else 0.6) * pt)
    fig.canvas.draw()
    img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy())
    return img.resize((cv.w, cv.h), Image.LANCZOS) if ss > 1 else img


def _furniture(img, cv: Canvas, s: Subject, pal, n_levels: int, margin: float = 44):
    """Neat line with ticks, title block bottom-left, coordinates bottom-right, key top-right."""
    d = ImageDraw.Draw(img)
    k = cv.k
    W, H = cv.w, cv.h
    ink, faint, pp = rgb255(pal["ink"]), rgb255(pal["faint"]), rgb255(pal["paper"])
    lw = cv.px(1)
    m = round(margin * k)
    f_t, f_s = cv.font("futura", 15), cv.font("mono", 10.5)
    title, sub, coords = caption(s)
    sub = safe(sub, f_s)
    coords = [safe(c, f_s) for c in coords]
    tr_t, tr_s = 4.8 * k, 0.85 * k
    pad = 26 * k

    def width(t, f, tr):
        return sum(d.textlength(c, font=f) for c in t) + tr * (len(t) - 1)

    for box in ([0, 0, W, m], [0, H - m, W, H], [0, 0, m, H], [W - m, 0, W, H]):
        d.rectangle(box, fill=pp)                      # the map stops at the neat line
    top = H - m - 92 * k
    lw_box = max(width(title, f_t, tr_t), width(sub, f_s, tr_s)) + 2 * pad
    rw_box = max(width(c, f_s, tr_s) for c in coords) + 2 * pad
    d.rectangle([m, top, m + lw_box, H - m], fill=pp, outline=ink, width=lw)
    d.rectangle([W - m - rw_box, top, W - m, H - m], fill=pp, outline=ink, width=lw)
    sw, sh, nk = 15 * k, 6 * k, 9                      # key swatches
    kw = sw * nk + 2 * pad
    d.rectangle([W - m - kw, m, W - m, m + 62 * k], fill=pp, outline=ink, width=lw)
    d.rectangle([m, m, W - m, H - m], outline=ink, width=lw)

    for horizontal in (True, False):                   # ticks, evenly divided along each side
        span = (W if horizontal else H) - 2 * m
        cnt = max(1, round(span / (64 * k)))
        for i in range(cnt + 1):
            p = m + span * i / cnt
            L = (9 if i % 4 == 0 else 5) * k
            if horizontal:
                d.line([p, m - L, p, m], fill=ink, width=lw)
                d.line([p, H - m, p, H - m + L], fill=ink, width=lw)
            else:
                d.line([m - L, p, m, p], fill=ink, width=lw)
                d.line([W - m, p, W - m + L, p], fill=ink, width=lw)

    bx, by = m + pad, H - m - 62 * k
    text(d, (bx, by), title, f_t, ink, tracking=tr_t)
    d.line([bx, by + 26 * k, bx + 46 * k, by + 26 * k], fill=ink, width=lw)
    text(d, (bx, by + 36 * k), sub, f_s, faint, tracking=tr_s)
    rx = W - m - pad
    for i, ln in enumerate(coords):
        text(d, (rx, H - m - 26 * k - 15 * k * (len(coords) - 1 - i)), ln, f_s, faint,
             tracking=tr_s, anchor="r")

    tint = ramp(pal["tints"])
    key = tint(np.linspace(1 / (n_levels + 1), 1, nk) ** pal["tint_gamma"])
    lx, ly = W - m - pad - sw * nk, m + 18 * k
    for i, c in enumerate(key):
        d.rectangle([lx + i * sw, ly, lx + (i + 1) * sw - 1, ly + sh],
                    fill=tuple(int(v * 255 + 0.5) for v in c))
    d.rectangle([lx, ly, lx + nk * sw - 1, ly + sh], outline=faint, width=max(1, lw // 2))
    text(d, (lx, ly + 16 * k), "FAINT", f_s, faint, tracking=tr_s)
    text(d, (rx, ly + 16 * k), "BRIGHT", f_s, faint, tracking=tr_s, anchor="r")
    return img


def render(subject: Subject, cv: Canvas, originals: str) -> np.ndarray:
    t = {**DEFAULT, **TUNE.get(subject.key, {})}
    pal = PALETTES[t["palette"]]
    zw, zh = DESIGN_W, round(DESIGN_W * cv.h / cv.w)
    z = field(subject, originals, zw, zh, **t)
    z = norm(blur(z, t["sigma"]), t["lo"], t["hi"]) ** t["gamma"]
    z = drop_islands(z, t["first"], t["island"])
    z = blur(z, 1.2)
    levels = np.linspace(t["first"], t["last"], t["levels"])
    img = _lines(z, levels, cv, pal, t["major"])
    img = _furniture(img, cv, subject, pal, t["levels"])
    return from_pil(img)
