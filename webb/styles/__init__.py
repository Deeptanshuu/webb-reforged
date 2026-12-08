"""Style registry. Each module exposes ``render(subject, canvas, originals) -> uint8 BGR``."""
from __future__ import annotations

from importlib import import_module

# key -> (module, display name, one-line description)
STYLES: dict[str, tuple[str, str, str]] = {
    "contour": ("contour", "Contour map", "isophote lines and tinted bands, printed-map furniture"),
    "scanlines": ("scanlines", "Scanlines", "stacked ridgelines with hidden-line occlusion"),
    "riso": ("riso", "Screen print", "three spot inks, misregistered, on paper"),
    "halftone": ("halftone", "Halftone poster", "Swiss poster: dot screen, big type, info row"),
    "field": ("field", "Colour field", "domain-warped soft colour, OS-wallpaper calm"),
    "particles": ("particles", "Particle field", "strokes flowing along the galaxy's own structure"),
}


def renderer(key: str):
    mod = import_module(f".{STYLES[key][0]}", __name__)
    return mod.render
