"""Build docs/index.html (the GitHub Pages site) from the style and galaxy tables.

    uv run python scripts/build_site.py

Edit the markup here and styles and behaviour in docs/gallery.css and docs/gallery.js.
Run bun run dev for auto-rebuilds and live CSS updates.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from webb.styles import STYLES
from webb.subjects import SUBJECTS

ROOT = Path(__file__).resolve().parents[1]
e = html.escape
REPO = "https://github.com/Deeptanshuu/webb-reforged"
REL = REPO + "/releases/download/v2.0"   # 4K files: webb-<galaxy>-<style>-4k.jpg

DESCRIPTIONS = {
    "contour": "Each line joins points of equal brightness, like elevations on a map.",
    "scanlines": "Each ridge follows one row of the image. The brighter the light, the higher the peak.",
    "riso": "Three inks overlap slightly out of register, leaving a fringe of colour at the edges.",
    "halftone": "Two layers of dots, one turned 45° and the other 15°, separate the fine detail from the glow.",
    "field": "Soft bands of colour curl around the bright core as the finer details blur away.",
    "particles": "Short strokes follow the filaments of the galaxy and gather where the light is strongest.",
}
styles = [{"key": k, "name": n, "desc": DESCRIPTIONS[k]} for k, (_, n, _) in STYLES.items()]
subs = [{"key": s.key, "name": s.name, "cat": s.catalogue, "dist": s.distance, "con": s.constellation,
         "ra": s.ra, "dec": s.dec, "inst": s.instrument} for s in SUBJECTS.values()]
NS = len(styles)


# A hanging order for the wall. Numbers are the permanent print numbers in the README.
WALL = [
    9, 2, 40, 35, 25,
    24, 1, 15, 38, 10,
    33, 22, 6, 14, 29, 37, 17, 27,
    3, 12, 31, 23, 16,
    26, 41, 7, 21, 34, 18, 8, 39,
    30, 4, 13, 36, 11,
    32, 28, 42, 5, 19, 20,
]
FEATURED = {9, 15, 37, 12, 21, 30}
assert sorted(WALL) == list(range(1, len(subs) * NS + 1))


def print_tile(number):
    gi, si = divmod(number - 1, NS)
    g, st = subs[gi], styles[si]
    label = f'{e(g["name"])}, {e(st["name"])}'
    size = " large" if number in FEATURED else ""
    return (
        f'<button class="pick{size}" type="button" data-g="{gi}" data-s="{si}" '
        f'aria-label="{label}" title="{label}">'
        f'<img src="img/{st["key"]}/{g["key"]}.jpg" alt="" loading="lazy" width="1280" height="720">'
        f'<span class="legend"><small>{number:02d}</small><span>{e(g["name"])}'
        f'<em>{e(st["name"])}</em></span></span></button>'
    )


prints = "\n".join(print_tile(n) for n in WALL)
index_rows = "\n".join(
    f'<article class="row"><h3>{e(g["name"])}<small>{e(g["con"])} · {e(g["dist"])}</small></h3>'
    f'<div class="sheets"></div></article>' for g in subs)

filters = "\n".join(
    f'<button type="button" data-filter="{i}" aria-pressed="false">{e(st["name"])}</button>'
    for i, st in enumerate(styles))
arrow = '<svg aria-hidden="true" class="arrow" viewBox="0 0 32 20"><path d="M1 10H30M21 1L30 10L21 19"/></svg>'


def options(items):
    return "".join(f'<option value="{i}">{e(item["name"])}</option>' for i, item in enumerate(items))


sources = []
for sub in SUBJECTS.values():
    url = f'https://esawebb.org/images/{sub.esa_id}/' if sub.esa_id else sub.url
    sources.append((sub, url))

credits = "\n".join(
    f'<button type="button" data-credit="{i}" aria-label="{e(sub.name)}" aria-pressed="false">'
    f'<img src="img/particles/{sub.key}.jpg" width="88" height="50" alt="" loading="lazy">'
    f'<span>{e(sub.name)}</span><small>{e(sub.short)}</small></button>'
    for i, (sub, _) in enumerate(sources))

attributions = "\n".join(
    f'<article hidden><img src="img/particles/{sub.key}.jpg" alt="" loading="lazy">'
    f'<h3>{e(sub.name)}</h3><p>{e(sub.credit)}</p>'
    f'<a href="{e(url)}">{e(sub.esa_id) or "M104 source image"} ↗</a></article>'
    for sub, url in sources)

first = subs[0]
PAGE = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Webb Reforged: seven Webb galaxies, six ways to draw them</title>
<meta name="description" content="Desktop wallpapers drawn from James Webb Space Telescope images of seven galaxies, in six graphic styles: contour map, scanlines, screen print, halftone poster, colour field and particle field.">
<meta property="og:title" content="Webb Reforged">
<meta property="og:description" content="Seven Webb galaxies, each redrawn six ways as desktop wallpapers.">
<meta property="og:image" content="https://webb.deeptanshu.dev/img/banner.jpg">
<meta property="og:url" content="https://webb.deeptanshu.dev/">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#000000">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@100;300;400&family=Roboto+Mono:wght@400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="gallery.css">
</head>
<body>
<div class="page" id="top">
  <header class="bar">
    <a class="mark" href="#top"><img src="favicon.svg" alt=""><span>Webb <em>Reforged</em></span></a>
    <nav aria-label="Page">
      <a href="#catalogue">Catalogue <sup>{len(subs) * NS}</sup></a>
      <a href="#render">Render</a>
      <a class="repo" href="{REPO}">GitHub &#8599;</a>
    </nav>
  </header>

  <main>
    <div class="shelf" role="group" aria-label="Choose a galaxy">
      <button id="prev">{arrow}<span class="neighbor"></span></button>
      <h1 id="galaxy" aria-live="polite" tabindex="-1">{e(first["name"])}</h1>
      <button id="next"><span class="neighbor"></span>{arrow}</button>
    </div>

    <section class="sheet" aria-label="Selected wallpaper">
      <div class="tile art" id="art">
        <img id="under" alt="" aria-hidden="true">
        <img id="hero" src="img/{styles[0]["key"]}/{first["key"]}.jpg" alt="" width="1280" height="720">
        <button id="zoom" aria-label="View wallpaper full screen"></button>
        <div id="comparison" hidden>
          <img id="pinned" alt="">
          <input id="split" type="range" min="0" max="100" value="50" aria-label="Compare styles">
          <div class="divider"></div>
          <select id="leftName" aria-label="Style on the left"></select>
          <span id="rightName"></span>
        </div>
      </div>
      <div class="spec">
        <div class="top"><span class="tag" id="num" aria-live="polite"></span><button id="share" class="lab">Copy link</button></div>
        <h2 id="title" aria-live="polite">{e(styles[0]["name"])}</h2>
        <p class="desc" id="desc"></p>
        <dl id="facts"></dl>
        <div class="acts">
          <a class="download" id="dl" href="{REL}/webb-{first["key"]}-{styles[0]["key"]}-4k.jpg">
            Download 4K <small>3840 × 2160 JPG ↓</small>
          </a>
          <div class="actions">
            <button id="compare" aria-pressed="false">Compare</button>
            <button id="full">Full screen</button>
            <a id="open" href="img/{styles[0]["key"]}/{first["key"]}.jpg">Preview ↗</a>
          </div>
        </div>
      </div>
      <div class="strip" id="strip" role="group" aria-label="Wallpaper styles"></div>
    </section>

    <section class="sect" id="catalogue">
      <header class="sectionhead">
        <h2>Catalogue</h2>
        <div class="modes" role="group" aria-label="Catalogue view">
          <button id="wall" aria-pressed="true"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M0 0h9v9H0zM11 0h5v9h-5zM0 11h5v5H0zM7 11h9v5H7z"/></svg>Wall</button>
          <button id="index" aria-pressed="false"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M0 1h16v2H0zM0 7h16v2H0zM0 13h16v2H0z"/></svg>Index</button>
        </div>
      </header>
      <div class="filters" id="filters" role="group" aria-label="Filter by style">
        <button type="button" data-filter="all" aria-pressed="true">All {len(subs) * NS}</button>
{filters}
      </div>
      <div id="prints">
{prints}
      </div>
      <div id="byGalaxy" hidden>
{index_rows}
      </div>
    </section>

    <section class="sect" id="render">
      <div class="workbench">
        <div class="settings">
          <h2>Render</h2>
          <p>Choose a print and copy the command to run in your terminal.</p>
          <div class="fields">
            <label>Galaxy<select id="subject">{options(subs)}</select></label>
            <label>Style<select id="style">{options(styles)}</select></label>
            <label>Output<select id="output">
              <option value="3840">4K · 3840 × 2160</option>
              <option value="5120">5K · 5120 × 2880</option>
              <option value="2560">QHD · 2560 × 1440</option>
              <option value="1920">HD · 1920 × 1080</option>
              <option value="download">Download 4K JPEG</option>
              <option value="all">Render all 42 at 4K</option>
            </select></label>
          </div>
          <div class="command"><code id="cmd"></code><button type="button" data-copy="cmd">Copy</button></div>
          <p id="destination" aria-live="polite"></p>
          <details id="install"><summary>Install the command-line tool</summary>
            <p>Run once with <a href="https://docs.astral.sh/uv/">uv</a> installed.</p>
            <div class="command"><code id="setup">uv tool install git+{REPO}</code><button type="button" data-copy="setup">Copy</button></div>
          </details>
        </div>
        <figure class="proof">
          <div class="paper"><img id="sample" alt="" loading="lazy" width="1280" height="720"></div>
          <figcaption><span id="proofName"></span><span id="size"></span></figcaption>
        </figure>
      </div>
    </section>

    <section class="sect" id="credits">
      <header class="sectionhead">
        <h2>Credits</h2>
        <p>Each print starts with a James Webb Space Telescope image. Pick a galaxy to copy its credit and <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0 licence</a>.</p>
      </header>
      <div class="sources">
        <div id="galaxies" role="group" aria-label="Image credits by galaxy">
{credits}
        </div>
        <div class="source">
          <div id="byline" aria-live="polite">
{attributions}
          </div>
          <button id="copyCredit">Copy credit</button>
        </div>
      </div>
    </section>
  </main>

  <footer class="foot">
    <p>Code under the MIT licence. Keep the credit line when sharing a wallpaper. Made by <a href="https://deeptanshu.tech">Deeptanshu</a>.</p>
    <div class="lab">webb reforged<br><a href="{REPO}">github.com/Deeptanshuu/webb-reforged</a></div>
  </footer>
</div>
<dialog id="lb" tabindex="-1" aria-label="Wallpaper in full screen">
  <div class="lbbar lab"><span id="lbname"></span><span><a id="lbdl" href="#">Download 4K</a><button type="button" id="lbclose">Close [esc]</button></span></div>
  <img id="lbimg" alt="">
</dialog>
<script>
const REL={json.dumps(REL)};
const S={json.dumps(styles)};
const G={json.dumps(subs, ensure_ascii=False)};
</script>
<script src="gallery.js"></script>
</body>
</html>
"""

(ROOT / "docs" / "index.html").write_text(PAGE, encoding="utf-8")
print(ROOT / "docs" / "index.html")
