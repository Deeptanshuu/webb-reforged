"""Shared drawing helpers: sizes, colour, noise, type.

Styles are written against a 1600-px-wide design grid. ``Canvas.k`` scales every length
(line widths, dot pitch, font sizes, margins) to the real output width.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DESIGN_W = 1600

_FONTS = {
    "futura": ("/System/Library/Fonts/Supplemental/Futura.ttc", 0),
    "futura-bold": ("/System/Library/Fonts/Supplemental/Futura.ttc", 2),
    "helv": ("/System/Library/Fonts/Helvetica.ttc", 0),
    "helv-bold": ("/System/Library/Fonts/Helvetica.ttc", 1),
    "mono": ("/System/Library/Fonts/Supplemental/Courier New.ttf", 0),
}


@dataclass(frozen=True)
class Canvas:
    w: int
    h: int

    @property
    def k(self) -> float:
        return self.w / DESIGN_W

    def px(self, v: float) -> int:
        return max(1, int(round(v * self.k)))

    def font(self, kind: str, size: float) -> ImageFont.FreeTypeFont:
        path, idx = _FONTS[kind]
        px = max(6, int(round(size * self.k)))
        try:
            return ImageFont.truetype(path, px, index=idx)
        except OSError:
            return ImageFont.load_default(px)

    @property
    def grid(self) -> tuple[np.ndarray, np.ndarray]:
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        return xx, yy


def hexrgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def hexbgr(h: str) -> np.ndarray:
    return hexrgb(h)[::-1].copy()


def rgb255(h: str) -> tuple[int, int, int]:
    return tuple(int(v * 255 + 0.5) for v in hexrgb(h))


def norm(a: np.ndarray, lo: float = 1.0, hi: float = 99.7) -> np.ndarray:
    a0, a1 = np.percentile(a, [lo, hi])
    return np.clip((a - a0) / (a1 - a0 + 1e-6), 0, 1).astype(np.float32)


def lerp(x, lo, hi):
    return np.clip((x - lo) / (hi - lo + 1e-9), 0, 1)


def smooth_noise(rng: np.random.Generator, w: int, h: int, scale: float) -> np.ndarray:
    """Unit-variance value noise with features about ``scale`` px across."""
    gw, gh = max(2, int(w / scale) + 2), max(2, int(h / scale) + 2)
    n = rng.standard_normal((gh, gw)).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    return n / (n.std() + 1e-6)


def blur(a: np.ndarray, sigma: float) -> np.ndarray:
    return cv2.GaussianBlur(a, (0, 0), sigma) if sigma > 0 else a


def text(draw: ImageDraw.ImageDraw, xy, s: str, font, fill, tracking: float = 0.0,
         anchor: str = "l") -> float:
    """Letter-spaced text. ``tracking`` is extra px between letters; y is the cap top.

    anchor "l" or "r". Returns the drawn width.
    """
    x, y = xy
    widths = [draw.textlength(ch, font=font) for ch in s]
    total = sum(widths) + tracking * max(0, len(s) - 1)
    if anchor == "r":
        x -= total
    top = font.getbbox("H")[1]
    for ch, wd in zip(s, widths):
        draw.text((x, y - top), ch, font=font, fill=fill)
        x += wd + tracking
    return total


def to_pil_rgb(img_bgr01: np.ndarray) -> Image.Image:
    a = (np.clip(img_bgr01, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB))


def from_pil(img: Image.Image) -> np.ndarray:
    """PIL RGB -> uint8 BGR."""
    return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def to_u8(img_bgr01: np.ndarray, dither: bool = True) -> np.ndarray:
    a = np.clip(img_bgr01, 0, 1) * 255
    if dither:
        a = a + np.random.default_rng(0).uniform(-0.5, 0.5, a.shape).astype(np.float32)
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def save(img_u8_bgr: np.ndarray, path: Path, quality: int = 94) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), img_u8_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
