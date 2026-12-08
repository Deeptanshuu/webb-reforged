"""The seven galaxies: verified facts, where each source file lives, and how to frame it.

Facts (distance, constellation, coordinates, instruments) come from each image's
esawebb.org page. Positions in ``stars`` and ``centre`` are fractions of the source
image (x of width, y of height); star radii are fractions of the source width.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

ESA_WEBB = "https://esawebb.org/media/archives/images/large/{id}.jpg"
# Sources that are not on esawebb.org are mirrored on the project's release.
MIRROR = "https://github.com/Deeptanshuu/webb-reforged/releases/download/v2.0/source-{file}"


@dataclass(frozen=True)
class Subject:
    key: str
    short: str                 # big label, e.g. "M82"
    name: str                  # "Cigar Galaxy"
    catalogue: str             # "NGC 3034" ("" if none worth printing)
    constellation: str
    distance: str              # "12 million light-years"
    ra: str
    dec: str
    instrument: str            # "NIRCam", "MIRI + NIRCam", or "JWST" when unknown
    file: str                  # filename inside the originals folder
    credit: str
    esa_id: str = ""           # esawebb.org id, for `webb fetch`
    mirrored: bool = False     # no esawebb.org id: fetch from the release mirror instead
    reduce: int = 1            # JPEG decode reduction for huge sources (1, 2, 4, 8)
    centre: tuple[float, float] = (0.5, 0.5)
    crop: float = 1.0          # 16:9 crop width as a fraction of source width (>1 pads)
    angle: float = 0.0         # degrees, counter-clockwise
    stars: tuple[tuple[float, float, float], ...] = field(default_factory=tuple)

    @property
    def url(self) -> str:
        if self.esa_id:
            return ESA_WEBB.format(id=self.esa_id)
        return MIRROR.format(file=self.file) if self.mirrored else ""


SUBJECTS: dict[str, Subject] = {s.key: s for s in [
    Subject("m82", "M82", "Cigar Galaxy", "NGC 3034", "Ursa Major", "12 million light-years",
            "09h 55m 54s", "+69° 40′ 51″", "NIRCam", "weic2612a.jpg",
            "NASA, ESA, CSA, A. Smercina (STScI), T. Williams (University of Manchester), A. Pagan (STScI)",
            esa_id="weic2612a", reduce=2, centre=(0.515, 0.498), crop=0.9,
            stars=((0.752, 0.615, 0.036), (0.339, 0.351, 0.013), (0.226, 0.745, 0.013),
                   (0.396, 0.210, 0.011), (0.889, 0.661, 0.013), (0.368, 0.804, 0.015))),
    Subject("phantom", "M74", "Phantom Galaxy", "NGC 628", "Pisces", "32 million light-years",
            "01h 36m 42s", "+15° 47′ 00″", "MIRI + NIRCam", "potm2410a.jpg",
            "ESA/Webb, NASA & CSA, A. Adamo (Stockholm University) and the FEAST JWST team",
            esa_id="potm2410a", centre=(0.497, 0.49), crop=0.546),
    Subject("arp107", "ARP 107", "Arp 107", "", "Leo Minor", "465 million light-years",
            "10h 52m 17s", "+30° 03′ 51″", "MIRI + NIRCam", "weic2423a.jpg",
            "NASA, ESA, CSA, STScI", esa_id="weic2423a", reduce=2, centre=(0.57, 0.46), crop=0.79,
            stars=((0.574, 0.36, 0.008),)),
    Subject("twins", "IC 2163", "IC 2163 & NGC 2207", "", "Canis Major", "120 million light-years",
            "06h 16m 25s", "−21° 22′ 29″", "JWST", "weic2426a.jpg",
            "NASA, ESA, CSA, STScI", esa_id="weic2426a", centre=(0.5, 0.5), crop=1.0,
            stars=((0.139, 0.114, 0.010), (0.853, 0.219, 0.013), (0.829, 0.781, 0.012),
                   (0.700, 0.064, 0.007), (0.820, 0.345, 0.006))),
    Subject("penguin", "ARP 142", "The Penguin and the Egg", "NGC 2936 & NGC 2937", "Hydra",
            "326 million light-years", "09h 37m 43s", "+02° 45′ 24″", "MIRI + NIRCam", "weic2420a.jpg",
            "NASA, ESA, CSA, STScI", esa_id="weic2420a", centre=(0.5, 0.545), crop=1.0,
            stars=((0.640, 0.094, 0.020), (0.713, 0.163, 0.034))),
    Subject("centaurus", "CEN A", "Centaurus A", "NGC 5128", "Centaurus", "11 million light-years",
            "13h 25m 27s", "−43° 01′ 30″", "MIRI", "weic2615a.jpg",
            "NASA, ESA, CSA, STScI, A. Pagan (STScI), J. DePasquale (STScI), M. García Marín (ESA/STScI)",
            esa_id="weic2615a", centre=(0.5, 0.42), crop=1.0),
    Subject("sombrero", "M104", "Sombrero Galaxy", "NGC 4594", "Virgo", "30 million light-years",
            "12h 39m 59s", "−11° 37′ 23″", "JWST", "sombrero_jwst.jpg",
            "NASA, ESA, CSA, STScI", mirrored=True, centre=(0.5, 0.5), crop=1.0,
            stars=((0.89, 0.915, 0.009),)),
]}


_FLAGS = {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2, 4: cv2.IMREAD_REDUCED_COLOR_4,
          8: cv2.IMREAD_REDUCED_COLOR_8}


@lru_cache(maxsize=2)
def source(key: str, originals: str = "originals") -> np.ndarray:
    """Decoded source as uint8 BGR, with the big spiked foreground stars painted out.

    Kept as uint8 (the M82 source is 9094x6130) and patched star by star, so loading
    stays well under a gigabyte.
    """
    s = SUBJECTS[key]
    path = Path(originals) / s.file
    im = cv2.imread(str(path), _FLAGS[s.reduce])
    if im is None:
        why = "could not be read (delete it and run" if path.exists() else "is missing (run"
        raise FileNotFoundError(f"{path} {why} `webb fetch {key}`)")
    h, w = im.shape[:2]
    for x, y, r in s.stars:
        R = int(r * w)
        cx, cy = int(x * w), int(y * h)
        x0, y0 = max(0, cx - 3 * R), max(0, cy - 3 * R)
        x1, y1 = min(w, cx + 3 * R), min(h, cy + 3 * R)
        box = im[y0:y1, x0:x1].astype(np.float32)
        bh, bw = box.shape[:2]
        f = max(1, R // 12)
        lo = cv2.resize(box, (max(3, bw // f), max(3, bh // f)), interpolation=cv2.INTER_AREA)
        lo8 = np.clip(lo, 0, 255).astype(np.uint8)
        for _ in range(2):
            lo8 = cv2.medianBlur(lo8, 9)
        fill = cv2.resize(cv2.GaussianBlur(lo8.astype(np.float32), (0, 0), 1.5), (bw, bh),
                          interpolation=cv2.INTER_CUBIC)
        mask = np.zeros((bh, bw), np.float32)
        cv2.circle(mask, (cx - x0, cy - y0), R, 1.0, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), max(2.0, 0.25 * R))[..., None]
        im[y0:y1, x0:x1] = np.clip(box * (1 - mask) + np.minimum(fill, box) * mask, 0, 255).astype(np.uint8)
    return im


def plate(s: Subject, w: int, h: int, *, zoom: float = 1.0, at: tuple[float, float] = (0.5, 0.5),
          centre: tuple[float, float] | None = None, angle: float | None = None,
          fade: float = 0.03, originals: str = "originals") -> np.ndarray:
    """Frame the subject into a w x h float32 BGR image.

    zoom > 1 crops tighter. ``at`` is where the subject's centre lands in the output (as
    fractions), so a style can push the galaxy aside to make room for type. Anything
    outside the source is black, and the source's own edges fade out over ``fade`` of the
    output width so no style draws a hard rectangle.
    """
    src = source(s.key, originals)
    sh, sw = src.shape[:2]
    cx, cy = centre or s.centre
    ang = s.angle if angle is None else angle
    crop_w = s.crop * sw / zoom
    k = w / crop_w                                   # output px per source px
    if k < 0.9:                                       # shrink first: cheaper and alias-free
        f = k * 1.15
        src = cv2.resize(src, (max(1, int(sw * f)), max(1, int(sh * f))), interpolation=cv2.INTER_AREA)
        k_src = src.shape[1] / sw
    else:
        k_src = 1.0
    src = src.astype(np.float32) / 255.0
    ks = k / k_src
    M = cv2.getRotationMatrix2D((cx * sw * k_src, cy * sh * k_src), ang, ks)
    M[0, 2] += at[0] * w - cx * sw * k_src
    M[1, 2] += at[1] * h - cy * sh * k_src
    out = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                         borderValue=(0, 0, 0))
    if fade > 0:
        ones = np.ones(src.shape[:2], np.float32)
        valid = cv2.warpAffine(ones, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
        if valid.min() < 0.999:
            r = max(1, int(fade * w))
            valid = cv2.erode(valid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
            valid = cv2.GaussianBlur(valid, (0, 0), r * 0.5)
            out *= valid[..., None]
    return out


def destar(img: np.ndarray, k: int) -> np.ndarray:
    """Median filter (odd k, in output px): removes point sources and background dots."""
    k = max(3, int(k) | 1)
    u8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    if k > 5 and u8.ndim == 3:                      # medianBlur >5 needs single channels
        u8 = cv2.merge([cv2.medianBlur(c, k) for c in cv2.split(u8)])
    else:
        u8 = cv2.medianBlur(u8, k)
    return u8.astype(np.float32) / 255.0
