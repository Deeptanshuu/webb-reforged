"""webb: command-line entry point."""
from __future__ import annotations

import argparse
import sys
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

from . import __version__
from .canvas import Canvas, save
from .styles import STYLES, renderer
from .subjects import SUBJECTS


def _pick(arg: list[str], table: dict, what: str) -> list[str]:
    if not arg or arg == ["all"]:
        return list(table)
    keys = [k for a in arg for k in a.split(",") if k]
    bad = [k for k in keys if k not in table]
    if bad:
        sys.exit(f"unknown {what}: {', '.join(bad)} (see `webb list`)")
    return keys


def cmd_list(_):
    print("styles")
    for k, (_, name, desc) in STYLES.items():
        print(f"  {k:10s} {name:16s} {desc}")
    print("\nsubjects")
    for s in SUBJECTS.values():
        print(f"  {s.key:10s} {s.name:26s} {s.distance}, {s.constellation}")


def cmd_fetch(a):
    out = Path(a.originals)
    out.mkdir(parents=True, exist_ok=True)
    for key in _pick(a.subjects, SUBJECTS, "subject"):
        s = SUBJECTS[key]
        dest = out / s.file
        if dest.exists():
            print(f"have {dest}")
            continue
        if not s.url:
            print(f"skip {key}: no esawebb.org id, put the image at {dest} yourself")
            continue
        print(f"get  {s.url}")
        req = urllib.request.Request(s.url, headers={"User-Agent": f"webb-reforged/{__version__}"})
        with urllib.request.urlopen(req) as r, open(dest.with_suffix(".part"), "wb") as fh:
            while chunk := r.read(1 << 20):
                fh.write(chunk)
        dest.with_suffix(".part").rename(dest)


def cmd_render(a):
    cv = Canvas(a.width, a.width * 9 // 16)
    styles = _pick(a.style, STYLES, "style")
    subjects = _pick(a.subject, SUBJECTS, "subject")
    for st in styles:
        fn = renderer(st)
        for key in subjects:
            t0 = time.time()
            img = fn(SUBJECTS[key], cv, a.originals)
            dest = Path(a.out) / st / f"{key}.jpg"
            save(img, dest)
            print(f"{dest}  ({time.time() - t0:.1f}s)", flush=True)


def cmd_board(a):
    """Contact sheet: one row per style, one column per subject."""
    styles = _pick(a.style, STYLES, "style")
    subjects = _pick(a.subject, SUBJECTS, "subject")
    tw = a.tile
    th = tw * 9 // 16
    pad, head = max(4, tw // 60), max(18, tw // 12)
    rows = []
    for st in styles:
        tiles = []
        for key in subjects:
            im = cv2.imread(str(Path(a.out) / st / f"{key}.jpg"))
            tile = np.full((th, tw, 3), 30, np.uint8) if im is None else \
                cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
            tiles.append(np.pad(tile, ((0, 0), (pad, pad), (0, 0)), constant_values=17))
        row = np.hstack(tiles)
        label = np.full((head, row.shape[1], 3), 17, np.uint8)
        cv2.putText(label, STYLES[st][1], (pad, int(head * 0.75)), cv2.FONT_HERSHEY_DUPLEX,
                    head / 34, (235, 235, 235), 1, cv2.LINE_AA)
        rows += [label, row, np.full((pad, row.shape[1], 3), 17, np.uint8)]
    save(np.vstack(rows), Path(a.dest), quality=88)
    print(a.dest)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="webb", description="Graphic wallpapers from James Webb galaxy images.")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(required=True)

    s = sub.add_parser("list", help="show styles and subjects")
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("fetch", help="download source images from esawebb.org")
    s.add_argument("subjects", nargs="*")
    s.add_argument("--originals", default="originals")
    s.set_defaults(fn=cmd_fetch)

    s = sub.add_parser("render", help="render wallpapers to OUT/<style>/<subject>.jpg")
    s.add_argument("-s", "--style", nargs="*", default=[], help="style keys (default: all)")
    s.add_argument("-g", "--subject", nargs="*", default=[], help="subject keys (default: all)")
    s.add_argument("--width", type=int, default=3840, help="output width, 16:9 (default 3840)")
    s.add_argument("--out", default="out")
    s.add_argument("--originals", default="originals")
    s.set_defaults(fn=cmd_render)

    s = sub.add_parser("board", help="contact sheet of rendered wallpapers")
    s.add_argument("-s", "--style", nargs="*", default=[])
    s.add_argument("-g", "--subject", nargs="*", default=[])
    s.add_argument("--out", default="out")
    s.add_argument("--tile", type=int, default=480)
    s.add_argument("--dest", default="out/board.jpg")
    s.set_defaults(fn=cmd_board)

    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
