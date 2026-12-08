"""Build docs/index.html (the GitHub Pages site) from the style and galaxy tables.

    uv run python scripts/build_site.py

Look and feel follow the deeptanshu.tech taste: Instrument Serif titles, Geist text,
JetBrains Mono for commands, white-alpha ink on #09090a, hairlines, no pills or panels,
colour only in the art.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from webb.styles import STYLES
from webb.subjects import SUBJECTS

ROOT = Path(__file__).resolve().parents[1]
e = html.escape

styles = [{"key": k, "name": n, "desc": d} for k, (_, n, d) in STYLES.items()]
subs = [{"key": s.key, "name": s.name, "cat": s.catalogue, "dist": s.distance, "con": s.constellation,
         "ra": s.ra, "dec": s.dec, "inst": s.instrument} for s in SUBJECTS.values()]

style_tabs = "\n".join(
    f'<label><input type="radio" name="style" value="{s["key"]}"{" checked" if i == 0 else ""}>'
    f'<span>{e(s["name"])}</span></label>' for i, s in enumerate(styles))
galaxy_picks = "\n".join(
    f'<label><input type="radio" name="galaxy" value="{s["key"]}"{" checked" if i == 0 else ""}>'
    f'<img src="img/contour/{s["key"]}.jpg" alt="" loading="lazy" width="1280" height="720" data-k="{s["key"]}">'
    f'<span>{e(s["name"])}</span></label>' for i, s in enumerate(subs))
matrix_head = '<tr><th scope="col"><span class="sr">Style</span></th>' + "".join(
    f'<th scope="col">{e(s["name"])}</th>' for s in subs) + "</tr>"
matrix_rows = "\n".join(
    f'<tr><th scope="row">{e(st["name"])}</th>' + "".join(
        f'<td><button type="button" data-s="{st["key"]}" data-g="{s["key"]}" '
        f'aria-label="Show {e(s["name"])} as {e(st["name"].lower())}">'
        f'<img src="img/{st["key"]}/{s["key"]}.jpg" alt="" loading="lazy" width="1280" height="720"></button></td>'
        for s in subs) + "</tr>" for st in styles)
credit_rows = "\n".join(
    f'<div class="crow"><div class="cname">{e(s.name)}</div><div class="cbody">{e(s.credit)}'
    + (f' <a class="inline" href="https://esawebb.org/images/{s.esa_id}/">{s.esa_id}</a>' if s.esa_id else "")
    + "</div></div>" for s in SUBJECTS.values())

COMMANDS = [
    "git clone https://github.com/Deeptanshuu/webb-reforged",
    "uv sync && uv run webb fetch",
    "uv run webb render",
    "uv run webb render -s riso -g phantom --width 5120",
]
commands = "\n".join(
    f'<li><button class="command" type="button" data-cmd="{e(c)}"><span class="prompt">$</span>'
    f'<span class="cmd">{e(c)}</span><span class="hint">copy</span></button></li>' for c in COMMANDS)

CSS = """
:root{--ground:#09090a;--ink:#fafafa;--ink-92:rgba(255,255,255,.92);--ink-78:rgba(255,255,255,.78);
--ink-66:rgba(255,255,255,.66);--ink-62:rgba(255,255,255,.62);--ink-50:rgba(255,255,255,.5);
--line:rgba(255,255,255,.11);--hair:rgba(255,255,255,.08);--radius:4px;
--sans:"Geist",system-ui,sans-serif;--serif:"Instrument Serif",Georgia,serif;
--mono:"JetBrains Mono",ui-monospace,monospace;--ease:cubic-bezier(.22,1,.36,1);
--gut:38px;--wide:1240px}
*{box-sizing:border-box}
html{background:var(--ground);color:var(--ink);font:400 15px/25.5px var(--sans);-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
body{margin:0}
img{display:block;max-width:100%;height:auto}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.col{max-width:calc(var(--wide) + 2*var(--gut));margin:0 auto;padding:0 var(--gut)}
.wide{max-width:calc(var(--wide) + 2*var(--gut));margin:0 auto;padding:0 var(--gut)}
.inline{color:#fff;text-decoration:none;border-bottom:1px solid rgba(255,255,255,.28);transition:border-color .2s ease}
.inline:hover,.inline:focus-visible{border-bottom-color:rgba(255,255,255,.85)}
:focus-visible{outline:1px solid rgba(255,255,255,.5);outline-offset:4px}
/* header */
.bar{display:flex;align-items:center;flex-wrap:wrap;gap:8px 24px;height:auto;min-height:64px}
.brand{font:400 22px/24px var(--serif);letter-spacing:-.005em;color:var(--ink);text-decoration:none}
.nav{margin-left:auto;display:flex;align-items:center;gap:24px;font:500 14.5px/18px var(--sans)}
.nav a{position:relative;white-space:nowrap;color:var(--ink-62);text-decoration:none;padding-bottom:3px;transition:color .18s ease}
.nav a::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;background:rgba(255,255,255,.55);transform:scaleX(0);transform-origin:left;transition:transform .25s var(--ease)}
.nav a:hover,.nav a:focus-visible{color:#fff}
.nav a:hover::after,.nav a:focus-visible::after{transform:scaleX(1)}
/* intro */
h1{font:400 76px/74.5px var(--serif);letter-spacing:-.025em;margin:72px 0 0;max-width:13ch}
.intro{margin:22px 0 0;max-width:52ch;font-size:17px;line-height:29.75px;color:rgba(255,255,255,.76)}
/* viewer */
.stage{margin-top:56px;display:grid;grid-template-columns:minmax(0,1fr) 272px;gap:38px;align-items:start}
.view{position:relative;aspect-ratio:16/9;border-radius:var(--radius);overflow:hidden;background:#161616}
.view img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:opacity .4s var(--ease)}
.view img.out{opacity:0}
.side h2{font:400 34px/37.4px var(--serif);letter-spacing:-.005em;margin:0}
.side .sdesc{margin:10px 0 0;color:var(--ink-66)}
.facts{margin:22px 0 0;font-size:13px;line-height:19.5px;font-variant-numeric:tabular-nums}
.facts div{display:flex;justify-content:space-between;gap:16px;padding:9px 0;border-top:1px solid rgba(255,255,255,.06)}
.facts dt{color:var(--ink-50)} .facts dd{margin:0;color:var(--ink-92);text-align:right}
.side .open{margin:18px 0 0;font-size:13px;line-height:19.5px;color:var(--ink-50)}
/* pickers */
.label{display:flex;align-items:center;gap:10px;font-size:13px;line-height:19.5px;color:rgba(255,255,255,.46);margin:0 0 14px}
.label::after{content:"";flex:1;height:1px;background:var(--hair)}
fieldset{border:0;margin:0;padding:0;min-width:0}
legend{padding:0;width:100%}
.styles{margin-top:34px}
.tabs{display:flex;flex-wrap:wrap;gap:6px 22px}
.tabs label{position:relative;cursor:pointer}
.tabs input,.picks input{position:absolute;opacity:0;pointer-events:none}
.tabs span{display:block;padding:0 0 3px;border-bottom:1px solid transparent;font-size:15px;line-height:22.5px;color:rgba(255,255,255,.45);transition:color .15s ease,border-color .15s ease}
.tabs label:hover span{color:#fff}
.tabs input:checked+span{color:var(--ink-92);border-bottom-color:rgba(255,255,255,.5)}
.tabs input:focus-visible+span,.picks input:focus-visible~img{outline:1px solid rgba(255,255,255,.5);outline-offset:4px}
.galaxies{margin-top:30px}
.picks{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:14px}
.picks label{cursor:pointer}
.picks img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:2px;opacity:.5;transition:opacity .2s ease}
.picks label:hover img{opacity:.85}
.picks input:checked~img{opacity:1}
.picks span{display:inline-block;margin-top:8px;font-size:13px;line-height:18px;color:rgba(255,255,255,.46);transition:color .18s ease}
.picks span{background-image:linear-gradient(currentColor,currentColor);background-repeat:no-repeat;background-position:0 100%;background-size:0 1px;transition:background-size .4s var(--ease),color .18s ease}
.picks label:hover span{color:#fff}
.picks input:checked~span{color:var(--ink-92);background-size:100% 1px}
/* sections */
section.col,section.wide{margin:84px auto 0}
section h2{font:400 44px/46.2px var(--serif);letter-spacing:-.01em;margin:0}
section .lead{margin:16px 0 0;max-width:56ch;font-size:17px;line-height:29.75px;color:rgba(255,255,255,.76)}
.matrix{margin-top:34px;overflow-x:auto}
.matrix table{border-collapse:separate;border-spacing:8px;min-width:1080px;width:calc(100% + 16px);margin:-8px}
.matrix th{font-weight:400;text-align:left;font-size:13px;line-height:18px;color:rgba(255,255,255,.46);vertical-align:bottom;padding-bottom:2px}
.matrix th[scope=row]{width:124px;vertical-align:middle;color:var(--ink-78);font-size:13px}
.matrix button{display:block;width:100%;padding:0;border:0;background:#161616;border-radius:2px;overflow:hidden;cursor:pointer}
.matrix button img{width:100%;transition:opacity .2s ease}
.matrix button:hover img{opacity:.8}
.commands{list-style:none;margin:30px 0 0;padding:0;display:grid;gap:12px}
.command{display:inline-flex;align-items:baseline;gap:8px;padding:0;border:0;background:none;font:400 12px/18px var(--mono);letter-spacing:.03em;color:rgba(255,255,255,.62);cursor:pointer;text-align:left;transition:color .15s ease}
.command:hover,.command:focus-visible{color:#fff}
.command:active{color:var(--ink-78)}
.command .prompt,.command .hint{color:rgba(255,255,255,.28)}
.command .hint{min-width:6ch}
.note{margin:26px 0 0;max-width:62ch;color:var(--ink-66)}
code{font:400 13px/1 var(--mono);color:var(--ink-78)}
.crows{margin-top:30px;max-width:880px;border-top:1px solid var(--hair)}
.crow{display:grid;grid-template-columns:200px 1fr;gap:14px;padding:12px 0;border-bottom:1px solid rgba(255,255,255,.06);font-size:13px;line-height:19.5px}
.cname{color:var(--ink-92)} .cbody{color:rgba(255,255,255,.55)}
footer.col{margin:84px auto 48px;font-size:13px;line-height:19.5px;color:var(--ink-50)}
@media (max-width:1040px){.stage{grid-template-columns:1fr}.picks{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media (max-width:600px){:root{--gut:20px}h1{font-size:52px;line-height:52px}section h2{font-size:32px;line-height:33.6px}
.intro,section .lead{font-size:15px;line-height:26.25px}.picks{grid-template-columns:repeat(2,minmax(0,1fr))}
.crow{grid-template-columns:1fr;gap:2px}.nav{margin-left:0}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = """
const $=s=>document.querySelector(s);
let cur={s:"contour",g:"m82"},front=$("#a"),back=$("#b");
const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
function facts(g){
  const rows=[["Distance",g.dist],["Constellation",g.con],["Right ascension",g.ra],["Declination",g.dec],["Instrument",g.inst]];
  if(g.cat) rows.unshift(["Catalogue",g.cat]);
  return rows.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
}
function show(s,g){
  cur={s,g};
  const st=S.find(x=>x.key===s), ga=G.find(x=>x.key===g), src=`img/${s}/${g}.jpg`;
  $("#g-name").textContent=ga.name; $("#facts").innerHTML=facts(ga);
  $("#s-desc").textContent=`${st.name}: ${st.desc}.`; $("#open").href=src;
  document.querySelectorAll(".picks img").forEach(i=>i.src=`img/${s}/${i.dataset.k}.jpg`);
  document.querySelector(`input[name=style][value=${s}]`).checked=true;
  document.querySelector(`input[name=galaxy][value=${g}]`).checked=true;
  if(front.getAttribute("src")===src) return;
  const alt=`${ga.name} as ${st.name.toLowerCase()}`;
  back.onload=()=>{back.classList.remove("out");front.classList.add("out");back.alt=alt;front.alt="";[front,back]=[back,front];};
  back.src=src;
}
document.querySelectorAll("input[name=style]").forEach(r=>r.addEventListener("change",()=>show(r.value,cur.g)));
document.querySelectorAll("input[name=galaxy]").forEach(r=>r.addEventListener("change",()=>show(cur.s,r.value)));
document.querySelectorAll(".matrix button").forEach(b=>b.addEventListener("click",()=>{
  show(b.dataset.s,b.dataset.g);$("#viewer").scrollIntoView({behavior:reduce?"auto":"smooth",block:"start"});}));
document.querySelectorAll(".command").forEach(b=>b.addEventListener("click",async()=>{
  const h=b.querySelector(".hint");
  try{await navigator.clipboard.writeText(b.dataset.cmd);h.textContent="copied";}catch{h.textContent="select it";}
  setTimeout(()=>h.textContent="copy",1600);}));
show("contour","m82");
"""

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
<meta name="theme-color" content="#09090a">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Instrument+Serif&family=JetBrains+Mono&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<header class="col bar">
  <a class="brand" href="./">Webb Reforged</a>
  <nav class="nav"><a href="#all">All 42</a><a href="#make">Make your own</a><a href="https://github.com/Deeptanshuu/webb-reforged">GitHub</a><a href="https://deeptanshu.tech">deeptanshu.tech</a></nav>
</header>
<main>
  <div class="col">
    <h1>Seven Webb galaxies, six ways to draw them.</h1>
    <p class="intro">Desktop wallpapers made from real James Webb Space Telescope images. Every line, dot and stroke follows the galaxy&rsquo;s own light. Pick a galaxy, then switch styles.</p>
  </div>

  <div class="wide" id="viewer">
    <div class="stage">
      <div class="view" aria-live="polite"><img id="a" src="img/contour/m82.jpg" alt="Cigar Galaxy as contour map" width="1280" height="720"><img id="b" class="out" alt=""></div>
      <aside class="side">
        <h2 id="g-name">Cigar Galaxy</h2>
        <p class="sdesc" id="s-desc"></p>
        <dl class="facts" id="facts"></dl>
        <p class="open"><a class="inline" id="open" href="img/contour/m82.jpg">Open this image</a>, 1280 px preview</p>
      </aside>
    </div>

    <fieldset class="styles"><legend class="label">Style</legend><div class="tabs">
{style_tabs}
    </div></fieldset>

    <fieldset class="galaxies"><legend class="label">Galaxy</legend><div class="picks">
{galaxy_picks}
    </div></fieldset>
  </div>

  <section class="wide" id="all">
    <h2>All 42</h2>
    <p class="lead">One row per style, one column per galaxy. Choose any image to load it above.</p>
    <div class="matrix"><table>
<thead>{matrix_head}</thead>
<tbody>
{matrix_rows}
</tbody></table></div>
  </section>

  <section class="col" id="make">
    <h2>Make your own</h2>
    <p class="lead">These previews are 1280 px wide. The command-line tool renders the full set at 4K, or any 16:9 size, in about 80 seconds on an M-series Mac.</p>
    <ul class="commands">
{commands}
    </ul>
    <p class="note">Each style keeps a tuning table per galaxy at the top of its file in <code>webb/styles/</code>: framing, palette or inks, and how the image is split into layers.</p>
  </section>

  <section class="col" id="credits">
    <h2>Credits</h2>
    <p class="lead">Source images from the NASA, ESA and CSA James Webb Space Telescope, via ESA/Webb under CC BY 4.0. Names, distances and coordinates come from each image&rsquo;s ESA/Webb page. The wallpapers are artistic reinterpretations, not scientific images.</p>
    <div class="crows">
{credit_rows}
    </div>
  </section>
</main>
<footer class="col">Code under the MIT licence. Wallpapers under CC BY 4.0: keep the credit line when you share them. Made by <a class="inline" href="https://deeptanshu.tech">Deeptanshu</a>.</footer>
<script>
const S={json.dumps(styles)};
const G={json.dumps(subs, ensure_ascii=False)};
{JS}</script>
</body>
</html>
"""

(ROOT / "docs" / "index.html").write_text(PAGE, encoding="utf-8")
print(ROOT / "docs" / "index.html")
