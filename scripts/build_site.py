"""Build docs/index.html (the GitHub Pages site) from the style and galaxy tables.

    uv run python scripts/build_site.py

The look mixes two tastes kept in taste/: press (black page, bone ink, a sliding shelf of
condensed serif titles, typed lowercase mono labels, dotted rules) and teenage (2px black
seams, thin Inter, numbered tabs, pale tiles for the commands, one small green tag).
Colour lives only in the art and that one tag.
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

styles = [{"key": k, "name": n, "desc": d} for k, (_, n, d) in STYLES.items()]
subs = [{"key": s.key, "name": s.name, "cat": s.catalogue, "dist": s.distance, "con": s.constellation,
         "ra": s.ra, "dec": s.dec, "inst": s.instrument} for s in SUBJECTS.values()]
NS = len(styles)


def no(gi: int, si: int) -> str:
    return f"{gi * NS + si + 1:02d}"


rows = "\n".join(
    f'<article class="row" data-row="{gi}"><header><h3>{e(g["name"])}</h3>'
    f'<span class="lab">{e(g["con"].lower())}, {e(g["dist"])}</span></header>'
    f'<div class="grid">' + "".join(
        f'<button class="tile pick" type="button" data-g="{gi}" data-s="{si}" '
        f'aria-label="{e(g["name"])}, {e(st["name"].lower())}">'
        f'<img src="img/{st["key"]}/{g["key"]}.jpg" alt="" loading="lazy" width="1280" height="720">'
        f'<span class="n">{no(gi, si)}</span><span class="s">{e(st["name"].lower())}</span></button>'
        for si, st in enumerate(styles)) + "</div></article>"
    for gi, g in enumerate(subs))

STEPS = [
    ("install", "uv tool install git+https://github.com/Deeptanshuu/webb-reforged"),
    ("set one", "webb wallpaper phantom riso"),
    ("render all", "webb render"),
    ("any size", "webb render -s riso -g phantom --width 5120"),
]
steps = "\n".join(
    f'<div class="tile pale step"><span class="n">{i}</span><h3>{e(t)}</h3>'
    f'<code>{e(c)}</code><button class="lab copy" type="button" data-cmd="{e(c)}">copy [+]</button></div>'
    for i, (t, c) in enumerate(STEPS, 1))

credits = "\n".join(
    f'<div class="crow"><div class="cname">{e(s.name)}</div><div class="cbody">{e(s.credit)}'
    + (f' <a class="lab" href="https://esawebb.org/images/{s.esa_id}/">[{s.esa_id}]</a>' if s.esa_id else "")
    + "</div></div>" for s in SUBJECTS.values())

CSS = """
:root{--ground:#000;--ink:#f7f7ef;--ink-soft:rgb(247 247 239/.78);--ink-dim:rgb(247 247 239/.6);
--line:rgb(247 247 239/.52);--line-soft:rgb(247 247 239/.35);
--tile:#d3d4d7;--ink-tile:#272727;--mark:#006837;--seam:2px;--radius:8px;
--display:"Instrument Serif","Times New Roman",serif;--sans:"Inter","Helvetica Neue",Arial,sans-serif;
--mono:"Roboto Mono",ui-monospace,monospace;--ease:ease-in-out;--pad:16px}
*{box-sizing:border-box}
html{background:var(--ground);scroll-behavior:smooth}
body{margin:0;background:var(--ground);color:var(--ink);font:300 16px/1.5 var(--sans);-webkit-font-smoothing:antialiased;overflow-x:hidden}
a,button{color:inherit;font:inherit;letter-spacing:inherit}
a{text-decoration:none}
button{background:none;border:0;padding:0;cursor:pointer;text-align:inherit}
img{display:block}
:focus-visible{outline:1px solid var(--ink);outline-offset:3px}
.pale :focus-visible{outline-color:var(--ink-tile)}
.page{padding:0 var(--pad)}
.lab{font:400 12px/1.3 var(--mono);letter-spacing:-.01em;color:var(--ink-dim)}
a.lab,button.lab{transition:opacity .14s ease}
a.lab:hover,button.lab:hover{opacity:.6}

/* bar: typed wordmark over one solid rule */
.bar{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:16px 0 9px;border-bottom:1px solid var(--ink)}
.mark{font:400 17px/1 var(--mono);letter-spacing:.02em}
.bar nav{display:flex;gap:20px}
.bar nav a{color:var(--ink-soft)}

/* shelf: galaxies as titles, the chosen one roman, the rest italic */
.shelf{margin:14px calc(-1*var(--pad)) 12px;overflow:hidden}
.track{display:flex;gap:54px;width:max-content;white-space:nowrap;font:400 52.6px/1.12 var(--display);letter-spacing:-.03em;transition:transform .5s var(--ease);will-change:transform}
.track button{font-style:italic;color:var(--ink-dim);transition:color .5s var(--ease)}
.track button[aria-current="true"]{font-style:normal;color:var(--ink)}
.track button:hover{color:var(--ink)}
.track button:focus-visible{outline-offset:-1px}
sup.note{font:400 12px/1 var(--mono);letter-spacing:-.01em;color:var(--ink-soft);vertical-align:30px;margin-left:8px}

/* sheet: the wallpaper as a tile, its facts typed beside it on the black page */
.tile{position:relative;border-radius:var(--radius);overflow:hidden;background:#0a0a0a}
.pale{background:linear-gradient(135deg,#dedee1 0%,var(--tile) 55%,#cfd0d3 100%);color:var(--ink-tile)}
.n{position:absolute;top:0;right:18px;padding:12px 6px 4px;border-radius:0 0 3px 3px;background:var(--ground);color:var(--ink);font:100 19px/22px var(--sans);font-variant-numeric:tabular-nums}
.sheet{display:grid;grid-template-columns:73fr 27fr;gap:24px}
.art{aspect-ratio:16/9}
.art img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
#hero{animation:fade 1.6s ease;cursor:zoom-in}
@keyframes fade{from{opacity:0}to{opacity:1}}
.zoom{z-index:1;position:absolute;right:0;bottom:0;padding:6px 10px 6px 12px;border-radius:3px 0 0 0;background:var(--ground);color:var(--ink)}
.spec{display:flex;flex-direction:column;min-width:0}
.spec .top{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:8px;border-bottom:1px solid var(--ink)}
.tag{padding:3px 7px 2px;border-radius:3px;background:var(--mark);color:#fff;font:100 15px/18px var(--sans);font-variant-numeric:tabular-nums}
.spec h2{margin:16px 0 0 -2px;font:400 52.6px/1 var(--display);letter-spacing:-.03em}
.spec .desc{margin:10px 0 0;max-width:32ch;font:300 15px/1.45 var(--sans);color:var(--ink-soft)}
dl{margin:20px 0 0;display:grid;grid-template-columns:auto 1fr;font:400 12px/1.3 var(--mono);letter-spacing:-.01em;border-bottom:1px dotted var(--line)}
dt,dd{margin:0;padding:8px 0 7px;border-top:1px dotted var(--line)}
dt{color:var(--ink-dim)}
dd{padding-left:16px;text-align:right}
.acts{margin-top:auto;padding-top:22px}
.acts>*{display:flex;width:100%;justify-content:space-between;align-items:baseline;gap:12px;padding:9px 0 8px;border-top:1px dotted var(--line);font:300 17px/1.3 var(--sans);transition:opacity .14s ease}
.acts>:first-child{border-top:1px solid var(--ink)}
.acts>*:hover{opacity:.6}
.acts i{font:400 12px/1 var(--mono);font-style:normal;color:var(--ink-dim)}
.acts+.lab{margin-top:10px}

/* full screen: the wallpaper alone on black, the 4K file swapped in once it arrives */
#lb{margin:0;padding:0;border:0;width:100vw;height:100dvh;max-width:none;max-height:none;background:var(--ground);color:var(--ink)}
#lb::backdrop{background:var(--ground)}
#lb:focus{outline:none}
#lb[open]{display:flex;flex-direction:column}
.lbbar{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:14px 16px 10px;color:var(--ink-soft)}
.lbbar span{display:flex;gap:20px}
#lbimg{flex:1;min-height:0;width:100%;padding:0 16px 16px;object-fit:contain;cursor:zoom-out}

/* strip: the same galaxy in all six styles, numbered */
.strip{display:grid;grid-template-columns:repeat(6,1fr);gap:var(--seam);margin-top:var(--seam)}
.strip button{display:block;min-width:0}
.strip .tile{display:block;aspect-ratio:16/9}
.strip img,.pick img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:opacity .14s ease}
.strip .n,.pick .n{right:10px;padding:7px 5px 3px;font-size:13px;line-height:16px}
.strip .cap{display:block;padding:7px 0 0 2px;font:100 13px/15px var(--sans);color:var(--ink-soft)}
.strip button[aria-pressed="true"] .cap{font-weight:300;color:var(--ink)}
.strip button:not([aria-pressed="true"]) img{opacity:.72}
.strip button:hover img{opacity:1}

/* sections: rule, typed label, one large serif word, a short paragraph */
.sect{margin-top:140px;padding-top:9px;border-top:1px solid var(--line-soft);scroll-margin-top:12px}
.sect h2{margin:22px 0 0 -4px;font:400 clamp(72px,10vw,144px)/1 var(--display);letter-spacing:-.03em}
.sect>p{margin:20px 0 0;max-width:520px;color:var(--ink-soft)}

/* catalogue: per galaxy a serif title, then six numbered tiles */
.row{margin-top:44px;padding-top:12px;border-top:1px dotted var(--line)}
.row header{display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin-bottom:12px}
.row h3{margin:0;font:italic 400 44px/1.1 var(--display);letter-spacing:-.03em;color:var(--ink-dim);transition:color .5s var(--ease)}
.row.on h3{font-style:normal;color:var(--ink)}
.grid{display:grid;grid-template-columns:repeat(6,1fr);gap:var(--seam)}
.pick{display:block;aspect-ratio:16/9;transition:transform .2s ease-in}
.pick:active{transform:scale(.985)}
.pick:hover img{opacity:.85}
.pick .s{position:absolute;left:0;bottom:0;padding:4px 8px 5px 10px;border-radius:0 3px 0 0;background:var(--ground);font:100 13px/15px var(--sans)}
.pick.on .n{background:var(--mark);color:#fff}

/* render: four pale numbered tiles */
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--seam);margin-top:44px}
.step{min-height:220px;padding:20px 22px;display:flex;flex-direction:column}
.step .n{background:none;color:var(--ink-tile);padding:18px 0 0;right:22px}
.step h3{margin:0 40px 0 0;font:100 27px/31px var(--sans)}
.step code{display:block;margin-top:auto;font:400 13px/1.5 var(--mono);letter-spacing:-.03em;overflow-wrap:anywhere}
.step .copy{margin-top:12px;align-self:flex-start;color:var(--ink-tile)}

/* credits: typed rows between dotted rules */
.crows{margin-top:44px;max-width:900px;border-top:1px dotted var(--line)}
.crow{display:grid;grid-template-columns:240px 1fr;gap:16px;padding:10px 4px;border-bottom:1px dotted var(--line);font-size:14px;line-height:1.45}
.cname{font:400 22px/1.1 var(--display);letter-spacing:-.01em}
.cbody{color:var(--ink-soft)}

.foot{display:flex;justify-content:space-between;align-items:flex-end;gap:24px;margin-top:140px;padding:20px 0 24px;border-top:1px dotted var(--line)}
.foot p{margin:0;font-size:14px;line-height:1.45;max-width:480px;color:var(--ink-soft)}
.foot p a{text-decoration:underline;text-underline-offset:2px}
.foot .lab{text-align:right}

@media (max-width:1100px){
.sheet{grid-template-columns:1fr}.spec{padding-bottom:22px}
.strip,.grid{grid-template-columns:repeat(3,1fr)}.strip{row-gap:10px}
.steps{grid-template-columns:repeat(2,1fr)}.sect{margin-top:100px}}
@media (max-width:640px){
.bar nav a:first-child{display:none}
.track{font-size:40px;gap:36px}sup.note{vertical-align:22px}
.spec h2{font-size:44px}.zoom{display:none}
.strip,.grid{grid-template-columns:repeat(2,1fr)}
.row header{flex-direction:column;gap:4px}.row h3{font-size:36px}
.steps{grid-template-columns:1fr}.step{min-height:170px}
.crow{grid-template-columns:1fr;gap:4px}
.foot{flex-direction:column;align-items:flex-start}.foot .lab{text-align:left}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}
*,*::before,*::after{transition:none!important;animation:none!important}}
"""

JS = """
(() => {
  const $ = (id) => document.getElementById(id)
  const N = G.length, NS = S.length
  const src = (g, s) => `img/${S[s].key}/${G[g].key}.jpg`
  const no = (g, s) => String(g * NS + s + 1).padStart(2, '0')
  const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;')
  const dl = (g, s) => `${REL}/webb-${G[g].key}-${S[s].key}-4k.jpg`
  const lb = $('lb'), lbimg = $('lbimg')
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
  let g = 0, s = 0

  // The shelf holds three copies of the titles so it never runs out at either end.
  $('track').innerHTML = [0, 1, 2].map((c) => G.map((x, i) => `<button type="button" data-g="${i}"${c === 1 ? '' : ' tabindex="-1" aria-hidden="true"'}>${esc(x.name)}<sup class="note">(${x.dist})</sup></button>`).join('')).join('')
  $('strip').innerHTML = S.map((x, i) => `<button type="button" data-s="${i}"><span class="tile"><img alt="" width="1280" height="720"><span class="n"></span></span><span class="cap">${x.name.toLowerCase()}</span></button>`).join('')

  const track = $('track')
  let at = N, back
  const place = (i) => {
    const el = track.children[i], w = track.parentElement.clientWidth
    track.style.transform = `translateX(${Math.round(w / 2 - el.offsetLeft - el.offsetWidth / 2)}px)`
  }
  const jump = (i) => { track.style.transition = 'none'; place(i); track.offsetWidth; track.style.transition = '' }
  const centre = (slide) => {
    clearTimeout(back)
    if (slide !== true) return jump(at = N + g)
    const from = at % N, d = ((g - from + N + 3) % N) - 3
    at = N + from; jump(at); at += d; place(at)
    back = setTimeout(() => jump(at = N + g), 520)
  }

  const show = (first) => {
    const x = G[g], y = S[s], u = src(g, s), hero = $('hero')
    if (!first) { $('under').src = hero.currentSrc || u; hero.style.animation = 'none'; hero.onload = () => { hero.offsetWidth; hero.style.animation = '' } }
    hero.src = u; hero.alt = `${x.name} drawn as a ${y.name.toLowerCase()}`
    $('open').href = u
    $('dl').href = dl(g, s); $('lbdl').href = dl(g, s)
    $('num').textContent = `${no(g, s)} of ${N * NS}`
    if (lb.open) fill()
    $('title').textContent = y.name.toLowerCase()
    $('desc').textContent = y.desc.charAt(0).toUpperCase() + y.desc.slice(1) + '.'
    const facts = [['galaxy', x.name], ['catalogue', x.cat], ['distance', x.dist], ['constellation', x.con], ['right ascension', x.ra], ['declination', x.dec], ['instrument', x.inst]].filter((f) => f[1])
    $('facts').innerHTML = facts.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('')
    document.querySelectorAll('#strip button').forEach((b, i) => {
      b.setAttribute('aria-pressed', i === s); b.setAttribute('aria-label', `${x.name}, ${S[i].name.toLowerCase()}`)
      const im = b.querySelector('img'); im.src = src(g, i); b.querySelector('.n').textContent = no(g, i)
    })
    document.querySelectorAll('#track [data-g]').forEach((b) => b.setAttribute('aria-current', +b.dataset.g === g))
    document.querySelectorAll('.pick').forEach((b) => b.classList.toggle('on', +b.dataset.g === g && +b.dataset.s === s))
    document.querySelectorAll('.row').forEach((r) => r.classList.toggle('on', +r.dataset.row === g))
    centre(!first)
    if (!first) history.replaceState(null, '', `#${x.key}/${y.key}`)
  }

  // Show the 1280 preview at once, then swap in the 4K file from the release when it has loaded.
  const fill = () => {
    const want = dl(g, s)
    $('lbname').textContent = `${no(g, s)}  ${G[g].name}, ${S[s].name.toLowerCase()}`
    lbimg.alt = $('hero').alt; lbimg.src = src(g, s); lbimg.dataset.want = want
    const im = new Image(); im.onload = () => { if (lbimg.dataset.want === want) lbimg.src = want }; im.src = want
  }
  const full = () => { fill(); lb.showModal(); lb.focus() }
  $('hero').addEventListener('click', full)
  lbimg.addEventListener('click', () => lb.close())

  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return
    if (b.id === 'zoom' || b.id === 'full') return full()
    if (b.id === 'lbclose') return lb.close()
    if (b.dataset.cmd) {
      const done = (t) => { b.textContent = t; setTimeout(() => (b.textContent = 'copy [+]'), 1400) }
      return navigator.clipboard ? navigator.clipboard.writeText(b.dataset.cmd).then(() => done('copied'), () => done('select it')) : done('select it')
    }
    if (b.dataset.g == null && b.dataset.s == null) return
    if (b.dataset.g != null) g = +b.dataset.g
    if (b.dataset.s != null) s = +b.dataset.s
    show()
    if (b.classList.contains('pick')) $('top').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' })
  })
  // Left and right walk the galaxies. Up and down turn the styles while the shelf or strip has focus.
  document.addEventListener('keydown', (ev) => {
    if (ev.metaKey || ev.ctrlKey || ev.altKey || ev.target.closest('input, textarea, .grid, .steps')) return
    const k = ev.key, inGroup = ev.target.closest('#track, #strip')
    if ((k === 'f' || k === 'F') && !lb.open) return full()
    if (k === 'ArrowRight' || k === 'ArrowLeft') g = (g + (k === 'ArrowRight' ? 1 : N - 1)) % N
    else if (inGroup && (k === 'ArrowDown' || k === 'ArrowUp')) s = (s + (k === 'ArrowDown' ? 1 : NS - 1)) % NS
    else return
    ev.preventDefault(); show()
    if (ev.target.closest('#track')) track.children[N + g].focus({ preventScroll: true })
    if (ev.target.closest('#strip')) $('strip').children[s].focus({ preventScroll: true })
  })

  const m = location.hash.slice(1).split('/'), g0 = G.findIndex((x) => x.key === m[0]), s0 = S.findIndex((x) => x.key === m[1])
  if (g0 >= 0) g = g0
  if (s0 >= 0) s = s0
  show(true)
  addEventListener('resize', () => centre())
  if (document.fonts) document.fonts.ready.then(() => centre())
})()
"""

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
<style>{CSS}</style>
</head>
<body>
<div class="page" id="top">
  <header class="bar">
    <a class="mark" href="./">webb reforged</a>
    <nav class="lab" aria-label="Page">
      <a href="#catalogue">[ all {len(subs) * NS} ]</a>
      <a href="#render">render [+]</a>
      <a href="{REPO}">github [+]</a>
    </nav>
  </header>

  <main>
    <div class="shelf"><div class="track" id="track" role="group" aria-label="Galaxy"></div></div>

    <section class="sheet" aria-label="Selected wallpaper">
      <figure class="tile art" style="margin:0">
        <img id="under" alt="" aria-hidden="true">
        <button class="zoom lab" type="button" id="zoom">full screen [+]</button>
        <img id="hero" src="img/{styles[0]["key"]}/{first["key"]}.jpg" alt="" width="1280" height="720">
      </figure>
      <div class="spec" aria-live="polite">
        <div class="top"><span class="lab">[ wallpaper ]</span><span class="tag" id="num">01 of {len(subs) * NS}</span></div>
        <h2 id="title">{e(styles[0]["name"].lower())}</h2>
        <p class="desc" id="desc"></p>
        <dl id="facts"></dl>
        <div class="acts">
          <a id="dl" href="{REL}/webb-{first["key"]}-{styles[0]["key"]}-4k.jpg">download 4k <i>3840 &times; 2160 jpg [+]</i></a>
          <button type="button" id="full">full screen <i>[f]</i></button>
          <a id="open" href="img/{styles[0]["key"]}/{first["key"]}.jpg">open preview <i>1280 px [+]</i></a>
        </div>
        <div class="lab">&larr; &rarr; galaxy</div>
      </div>
    </section>
    <div class="strip" id="strip" role="group" aria-label="The same galaxy in each style"></div>

    <section class="sect" id="catalogue">
      <div class="lab">[ {len(subs)} galaxies &times; {NS} styles ]</div>
      <h2>Catalogue</h2>
      <p>Seven galaxies imaged by the James Webb Space Telescope, each redrawn six ways as a desktop wallpaper. Every line, dot and stroke follows the galaxy&rsquo;s own light. Choose any tile to put it at the top.</p>
{rows}
    </section>

    <section class="sect" id="render">
      <div class="lab">[ the command-line tool ]</div>
      <h2>Render</h2>
      <p>One command puts a finished 4K wallpaper on your desktop. Or draw them yourself: <code class="lab">webb render</code> fetches the Webb images and draws all 42 at 4K, or any 16:9 size, in about 80 seconds on an M-series Mac. Each style keeps a tuning table per galaxy in <code class="lab">webb/styles/</code>.</p>
      <div class="steps">
{steps}
      </div>
    </section>

    <section class="sect" id="credits">
      <div class="lab">[ credits ]</div>
      <h2>Credits</h2>
      <p>Source images from the NASA, ESA and CSA James Webb Space Telescope, via ESA/Webb under CC BY 4.0. Names, distances and coordinates come from each image&rsquo;s ESA/Webb page. The wallpapers are artistic redrawings, not scientific images.</p>
      <div class="crows">
{credits}
      </div>
    </section>
  </main>

  <footer class="foot">
    <p>Code under the MIT licence. Wallpapers under CC BY 4.0: keep the credit line when you share them. Made by <a href="https://deeptanshu.tech">Deeptanshu</a>.</p>
    <div class="lab">webb reforged<br><a href="{REPO}">github.com/Deeptanshuu/webb-reforged</a></div>
  </footer>
</div>
<dialog id="lb" tabindex="-1" aria-label="Wallpaper in full screen">
  <div class="lbbar lab"><span id="lbname"></span><span><a id="lbdl" href="#">download 4k [+]</a><button type="button" id="lbclose">close [esc]</button></span></div>
  <img id="lbimg" alt="">
</dialog>
<script>
const REL={json.dumps(REL)};
const S={json.dumps(styles)};
const G={json.dumps(subs, ensure_ascii=False)};
{JS}</script>
</body>
</html>
"""

(ROOT / "docs" / "index.html").write_text(PAGE, encoding="utf-8")
print(ROOT / "docs" / "index.html")
