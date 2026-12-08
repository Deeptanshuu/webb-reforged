"""webb: command-line entry point."""
from __future__ import annotations

import argparse
import os
import platform
import random
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import __version__
from .styles import STYLES
from .subjects import SUBJECTS

RELEASE = "https://github.com/Deeptanshuu/webb-reforged/releases/download/v2.0"
UA = {"User-Agent": f"webb-reforged/{__version__}"}


def _pick(arg: list[str], table: dict, what: str) -> list[str]:
    if not arg or arg == ["all"]:
        return list(table)
    keys = [k for a in arg for k in a.split(",") if k]
    bad = [k for k in keys if k not in table]
    if bad:
        sys.exit(f"unknown {what}: {', '.join(bad)} (see `webb list`)")
    return keys


def _cache() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "webb-reforged"


def originals_dir(arg: str | None) -> Path:
    """--originals, then $WEBB_ORIGINALS, then ./originals if it exists, then the cache."""
    if arg:
        return Path(arg).expanduser()
    if os.environ.get("WEBB_ORIGINALS"):
        return Path(os.environ["WEBB_ORIGINALS"]).expanduser()
    if Path("originals").is_dir():
        return Path("originals")
    return _cache() / "originals"


def _download(url: str, dest: Path, label: str) -> None:
    """Stream url to dest with a one-line progress counter. Leaves nothing behind on failure."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    tty = sys.stderr.isatty()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, \
                open(part, "wb") as fh:
            total, got = int(r.headers.get("Content-Length") or 0), 0
            while chunk := r.read(1 << 20):
                fh.write(chunk)
                got += len(chunk)
                if tty:
                    pct = f"{100 * got // total:3d}%" if total else f"{got >> 20} MB"
                    print(f"\r  {label}  {pct}", end="", file=sys.stderr, flush=True)
        if tty:
            print(f"\r  {label}  {got >> 20} MB", file=sys.stderr)
        part.rename(dest)
    except BaseException:
        if tty:
            print(file=sys.stderr)
        part.unlink(missing_ok=True)
        raise


def _fetch(keys: list[str], out: Path) -> list[str]:
    """Download missing sources. Returns the keys that are still missing."""
    missing = []
    for key in keys:
        s = SUBJECTS[key]
        dest = out / s.file
        if dest.exists():
            continue
        if not s.url:
            print(f"no download for {key}: put the image at {dest}", file=sys.stderr)
            missing.append(key)
            continue
        print(f"fetch {key}  {s.url}", file=sys.stderr)
        try:
            _download(s.url, dest, key)
        except (urllib.error.URLError, OSError, TimeoutError) as err:
            print(f"  failed: {err}", file=sys.stderr)
            missing.append(key)
    return missing


def cmd_list(_):
    print("styles")
    for k, (_, name, desc) in STYLES.items():
        print(f"  {k:10s} {name:16s} {desc}")
    print("\ngalaxies")
    for s in SUBJECTS.values():
        print(f"  {s.key:10s} {s.name:26s} {s.distance}, {s.constellation}")


def cmd_fetch(a):
    out = originals_dir(a.originals)
    keys = _pick(a.subjects, SUBJECTS, "galaxy")
    missing = _fetch(keys, out)
    for key in keys:
        if key not in missing:
            print(f"have {out / SUBJECTS[key].file}")
    if missing:
        sys.exit(1)


def cmd_render(a):
    from .canvas import Canvas, save
    from .styles import renderer

    if a.width < 320:
        sys.exit("--width must be at least 320")
    out = originals_dir(a.originals)
    styles = _pick(a.style, STYLES, "style")
    subjects = _pick(a.subject, SUBJECTS, "galaxy")
    missing = _fetch(subjects, out)
    subjects = [k for k in subjects if k not in missing]
    cv = Canvas(a.width, a.width * 9 // 16)
    jobs = [(st, key) for st in styles for key in subjects]
    failed = [(st, key, "source image missing") for st in styles for key in missing]
    width = len(str(len(jobs)))
    t_all = time.time()
    for i, (st, key) in enumerate(jobs, 1):
        dest = Path(a.out) / st / f"{key}.jpg"
        t0 = time.time()
        try:
            save(renderer(st)(SUBJECTS[key], cv, str(out)), dest)
        except KeyboardInterrupt:
            sys.exit(f"\nstopped after {i - 1} of {len(jobs)}")
        except Exception as err:  # one bad render should not stop the other 41
            failed.append((st, key, f"{type(err).__name__}: {err}"))
            print(f"[{i:{width}d}/{len(jobs)}] {st}/{key}  failed: {err}", flush=True)
            continue
        print(f"[{i:{width}d}/{len(jobs)}] {dest}  {time.time() - t0:.1f}s", flush=True)
    done = len(jobs) - sum(1 for f in failed if f[2] != "source image missing")
    print(f"{done} rendered to {a.out}/ in {time.time() - t_all:.0f}s", file=sys.stderr)
    if failed:
        print(f"{len(failed)} failed:", file=sys.stderr)
        for st, key, why in failed:
            print(f"  {st}/{key}: {why}", file=sys.stderr)
        sys.exit(1)


def cmd_board(a):
    """Contact sheet: one row per style, one column per galaxy."""
    import cv2
    import numpy as np

    from .canvas import save

    styles = _pick(a.style, STYLES, "style")
    subjects = _pick(a.subject, SUBJECTS, "galaxy")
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


def _set_desktop(path: Path) -> str | None:
    """Set the desktop picture. Returns None on success, or why it could not."""
    system = platform.system()
    if system == "Darwin":
        script = f'tell application "System Events" to tell every desktop to set picture to POSIX file "{path}"'
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        return None if r.returncode == 0 else (r.stderr.strip() or "osascript failed")
    if system == "Windows":
        import ctypes
        ok = ctypes.windll.user32.SystemParametersInfoW(20, 0, str(path), 3)  # SPI_SETDESKWALLPAPER
        return None if ok else "SystemParametersInfoW failed"
    if shutil.which("gsettings"):
        uri = path.resolve().as_uri()
        for key in ("picture-uri", "picture-uri-dark"):
            subprocess.run(["gsettings", "set", "org.gnome.desktop.background", key, uri], capture_output=True)
        return None
    return f"no way to set the desktop on {system} here"


def cmd_wallpaper(a):
    keys = [k.lower() for k in a.pick]
    g = next((k for k in keys if k in SUBJECTS), None)
    s = next((k for k in keys if k in STYLES), None)
    bad = [k for k in keys if k not in SUBJECTS and k not in STYLES]
    if bad:
        sys.exit(f"unknown galaxy or style: {', '.join(bad)} (see `webb list`)")
    g = g or random.choice(list(SUBJECTS))
    s = s or random.choice(list(STYLES))
    name = f"webb-{g}-{s}-4k.jpg"
    dest = Path(a.dir).expanduser() / name
    if not dest.exists():
        print(f"fetch {SUBJECTS[g].name}, {STYLES[s][1].lower()}", file=sys.stderr)
        try:
            _download(f"{RELEASE}/{name}", dest, name)
        except (urllib.error.URLError, OSError, TimeoutError) as err:
            sys.exit(f"download failed: {err}")
    print(dest)
    if a.no_set:
        return
    why = _set_desktop(dest)
    if why:
        sys.exit(f"saved, but could not set the desktop: {why}")
    print(f"desktop set to {SUBJECTS[g].name}, {STYLES[s][1].lower()}", file=sys.stderr)


def _pictures() -> Path:
    pics = Path.home() / "Pictures"
    return (pics if pics.is_dir() else _cache()) / "Webb Reforged"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        prog="webb", description="Graphic wallpapers from James Webb galaxy images.",
        epilog="examples:\n  webb wallpaper                 random 4K wallpaper, set as your desktop\n"
               "  webb wallpaper phantom riso    a chosen one\n"
               "  webb render -s riso -g m82     draw it yourself at 4K",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(required=True, metavar="command")
    orig_help = "where source images live (default: ./originals if present, else ~/.cache/webb-reforged/originals)"

    s = sub.add_parser("wallpaper", help="download a finished 4K wallpaper and set it as your desktop")
    s.add_argument("pick", nargs="*", metavar="galaxy/style", help="any of the keys from `webb list`; the rest is random")
    s.add_argument("--dir", default=str(_pictures()), help="where to save it (default: %(default)s)")
    s.add_argument("--no-set", action="store_true", help="only download, leave the desktop alone")
    s.set_defaults(fn=cmd_wallpaper)

    s = sub.add_parser("list", help="show styles and galaxies")
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("fetch", help="download the source Webb images")
    s.add_argument("subjects", nargs="*", metavar="galaxy")
    s.add_argument("--originals", help=orig_help)
    s.set_defaults(fn=cmd_fetch)

    s = sub.add_parser("render", help="render wallpapers to OUT/<style>/<galaxy>.jpg (fetches sources if needed)")
    s.add_argument("-s", "--style", nargs="*", default=[], help="style keys (default: all)")
    s.add_argument("-g", "--subject", "--galaxy", nargs="*", default=[], help="galaxy keys (default: all)")
    s.add_argument("--width", type=int, default=3840, help="output width, 16:9 (default 3840)")
    s.add_argument("--out", default="out")
    s.add_argument("--originals", help=orig_help)
    s.set_defaults(fn=cmd_render)

    s = sub.add_parser("board", help="contact sheet of rendered wallpapers")
    s.add_argument("-s", "--style", nargs="*", default=[])
    s.add_argument("-g", "--subject", "--galaxy", nargs="*", default=[])
    s.add_argument("--out", default="out")
    s.add_argument("--tile", type=int, default=480)
    s.add_argument("--dest", default="out/board.jpg")
    s.set_defaults(fn=cmd_board)

    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
