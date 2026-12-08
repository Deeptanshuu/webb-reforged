<div align="center">

<img src="docs/img/banner.jpg" alt="Webb Reforged" width="100%">

<br>

**Graphic desktop wallpapers from James Webb Space Telescope galaxy images.**<br>
<sub>Six styles, seven galaxies, 4K. Plain NumPy, OpenCV, Pillow and Matplotlib. No AI.</sub>

<br>

[**Styles**](#styles) · [**How it works**](#how-it-works) · [**Quick start**](#quick-start) · [**Layout**](#project-layout) · [**Credits**](#credits)

</div>

---

Every wallpaper is drawn from real Webb data: the shapes are the galaxy's own light,
redrawn as a map, a line plot, a print or a painting. Run `webb render` and you get 42
images, one per style per galaxy, at 3840 x 2160 (any 16:9 width works).

<img src="docs/img/board.jpg" width="100%">

## Styles

| Style | Key | What it is |
|---|---|---|
| [Contour map](#contour-map) | `contour` | isophote lines and tinted bands, printed-map furniture |
| [Scanlines](#scanlines) | `scanlines` | stacked ridgelines with hidden-line occlusion |
| [Screen print](#screen-print) | `riso` | three spot inks, misregistered, on paper |
| [Halftone poster](#halftone-poster) | `halftone` | Swiss poster: dot screen, big type, info row |
| [Colour field](#colour-field) | `field` | domain-warped soft colour, OS-wallpaper calm |
| [Particle field](#particle-field) | `particles` | strokes flowing along the galaxy's own structure |

### Contour map

The galaxy's brightness, cleaned of stars and background dots, is drawn as a map: tinted bands between levels, thin lines with every third to fifth one heavier, and a neat-line frame with ticks, a title block and coordinates. Face-on spirals get a light smoothing along circles round the core so the arms join up.

<table>
<tr><td width="50%"><img src="docs/img/contour/m82.jpg"><br><sub>Cigar Galaxy</sub></td><td width="50%"><img src="docs/img/contour/phantom.jpg"><br><sub>Phantom Galaxy</sub></td></tr>
<tr><td width="50%"><img src="docs/img/contour/arp107.jpg"><br><sub>Arp 107</sub></td><td width="50%"><img src="docs/img/contour/twins.jpg"><br><sub>IC 2163 & NGC 2207</sub></td></tr>
<tr><td width="50%"><img src="docs/img/contour/penguin.jpg"><br><sub>The Penguin and the Egg</sub></td><td width="50%"><img src="docs/img/contour/centaurus.jpg"><br><sub>Centaurus A</sub></td></tr>
<tr><td width="50%"><img src="docs/img/contour/sombrero.jpg"><br><sub>Sombrero Galaxy</sub></td></tr>
</table>

### Scanlines

Between 54 and 76 horizontal lines, each lifted by the brightness under it and drawn back to front so nearer lines hide the ones behind. Lines brighten as they rise. Works best on edge-on galaxies.

<table>
<tr><td width="50%"><img src="docs/img/scanlines/m82.jpg"><br><sub>Cigar Galaxy</sub></td><td width="50%"><img src="docs/img/scanlines/phantom.jpg"><br><sub>Phantom Galaxy</sub></td></tr>
<tr><td width="50%"><img src="docs/img/scanlines/arp107.jpg"><br><sub>Arp 107</sub></td><td width="50%"><img src="docs/img/scanlines/twins.jpg"><br><sub>IC 2163 & NGC 2207</sub></td></tr>
<tr><td width="50%"><img src="docs/img/scanlines/penguin.jpg"><br><sub>The Penguin and the Egg</sub></td><td width="50%"><img src="docs/img/scanlines/centaurus.jpg"><br><sub>Centaurus A</sub></td></tr>
<tr><td width="50%"><img src="docs/img/scanlines/sombrero.jpg"><br><sub>Sombrero Galaxy</sub></td></tr>
</table>

### Screen print

The image is split into a structure layer (plume, arms, dust lanes) and a body layer (disk, core glow), each from the galaxy's own colours. They print as flat stencils and halftone tints in three spot inks, slightly out of register, with paper grain, uneven ink and pinholes.

<table>
<tr><td width="50%"><img src="docs/img/riso/m82.jpg"><br><sub>Cigar Galaxy</sub></td><td width="50%"><img src="docs/img/riso/phantom.jpg"><br><sub>Phantom Galaxy</sub></td></tr>
<tr><td width="50%"><img src="docs/img/riso/arp107.jpg"><br><sub>Arp 107</sub></td><td width="50%"><img src="docs/img/riso/twins.jpg"><br><sub>IC 2163 & NGC 2207</sub></td></tr>
<tr><td width="50%"><img src="docs/img/riso/penguin.jpg"><br><sub>The Penguin and the Egg</sub></td><td width="50%"><img src="docs/img/riso/centaurus.jpg"><br><sub>Centaurus A</sub></td></tr>
<tr><td width="50%"><img src="docs/img/riso/sombrero.jpg"><br><sub>Sombrero Galaxy</sub></td></tr>
</table>

### Halftone poster

A Swiss-style poster: two dot screens at different angles, the catalogue name set huge with dots knocked out under the letters, and a row of facts under a rule.

<table>
<tr><td width="50%"><img src="docs/img/halftone/m82.jpg"><br><sub>Cigar Galaxy</sub></td><td width="50%"><img src="docs/img/halftone/phantom.jpg"><br><sub>Phantom Galaxy</sub></td></tr>
<tr><td width="50%"><img src="docs/img/halftone/arp107.jpg"><br><sub>Arp 107</sub></td><td width="50%"><img src="docs/img/halftone/twins.jpg"><br><sub>IC 2163 & NGC 2207</sub></td></tr>
<tr><td width="50%"><img src="docs/img/halftone/penguin.jpg"><br><sub>The Penguin and the Egg</sub></td><td width="50%"><img src="docs/img/halftone/centaurus.jpg"><br><sub>Centaurus A</sub></td></tr>
<tr><td width="50%"><img src="docs/img/halftone/sombrero.jpg"><br><sub>Sombrero Galaxy</sub></td></tr>
</table>

### Colour field

The galaxy's light is blurred, swirled and domain-warped into soft colour, with a glow at the core and a calm tinted ground. Hues come from the source, mixed with designed ramps where the source is pale.

<table>
<tr><td width="50%"><img src="docs/img/field/m82.jpg"><br><sub>Cigar Galaxy</sub></td><td width="50%"><img src="docs/img/field/phantom.jpg"><br><sub>Phantom Galaxy</sub></td></tr>
<tr><td width="50%"><img src="docs/img/field/arp107.jpg"><br><sub>Arp 107</sub></td><td width="50%"><img src="docs/img/field/twins.jpg"><br><sub>IC 2163 & NGC 2207</sub></td></tr>
<tr><td width="50%"><img src="docs/img/field/penguin.jpg"><br><sub>The Penguin and the Egg</sub></td><td width="50%"><img src="docs/img/field/centaurus.jpg"><br><sub>Centaurus A</sub></td></tr>
<tr><td width="50%"><img src="docs/img/field/sombrero.jpg"><br><sub>Sombrero Galaxy</sub></td></tr>
</table>

### Particle field

About a million short strokes (at 4K) are dropped where the galaxy is bright and pushed along its own structure (a structure-tensor flow field), then accumulated like long-exposure light.

<table>
<tr><td width="50%"><img src="docs/img/particles/m82.jpg"><br><sub>Cigar Galaxy</sub></td><td width="50%"><img src="docs/img/particles/phantom.jpg"><br><sub>Phantom Galaxy</sub></td></tr>
<tr><td width="50%"><img src="docs/img/particles/arp107.jpg"><br><sub>Arp 107</sub></td><td width="50%"><img src="docs/img/particles/twins.jpg"><br><sub>IC 2163 & NGC 2207</sub></td></tr>
<tr><td width="50%"><img src="docs/img/particles/penguin.jpg"><br><sub>The Penguin and the Egg</sub></td><td width="50%"><img src="docs/img/particles/centaurus.jpg"><br><sub>Centaurus A</sub></td></tr>
<tr><td width="50%"><img src="docs/img/particles/sombrero.jpg"><br><sub>Sombrero Galaxy</sub></td></tr>
</table>

## How it works

```mermaid
flowchart LR
    A[Webb JPEG] --> B[plate: frame 16:9, paint out big stars, fade edges]
    B --> C1[contour]
    B --> C2[scanlines]
    B --> C3[riso]
    B --> C4[halftone]
    B --> C5[field]
    B --> C6[particles]
    C1 & C2 & C3 & C4 & C5 & C6 --> D[out/style/galaxy.jpg]
```

- **One core, six styles.** `webb/subjects.py` holds each galaxy's facts and framing.
  `plate()` crops it to 16:9, paints out the few big spiked foreground stars, and fades
  the source's own edges so no style draws a hard rectangle. Each style starts from that
  plate.
- **Designed on a 1600-px grid.** Every length (line width, dot pitch, font size,
  blur, stroke length) is multiplied by `Canvas.k = width / 1600`, so a 1600 render and
  a 3840 render are the same picture.
- **Per-galaxy tuning.** Each style module starts with a `TUNE` dict: framing, palette or
  ink set, how the image is split into layers, smoothing. Change a galaxy's look there.
- **Captions are facts, not decoration.** Names, catalogue numbers, distances,
  constellations, coordinates and instruments come from each image's esawebb.org page.

All 42 render in about 80 seconds on an M-series Mac.

## Quick start

Install the `webb` command (needs [uv](https://docs.astral.sh/uv/)):

```bash
uv tool install git+https://github.com/Deeptanshuu/webb-reforged
```

Just want one on your desktop? This downloads a finished 4K wallpaper from the
[release](https://github.com/Deeptanshuu/webb-reforged/releases/tag/v2.0) into
`~/Pictures/Webb Reforged/` and sets it (macOS, Windows, GNOME):

```bash
webb wallpaper                  # random galaxy, random style
webb wallpaper phantom riso     # a chosen one
webb wallpaper sombrero --no-set
```

Or draw them yourself. `render` downloads the source images it needs into
`~/.cache/webb-reforged/originals/` (or `./originals/` if that folder exists), then keeps
going past any wallpaper that fails and lists the failures at the end:

```bash
webb render                                      # all 42 -> out/<style>/<galaxy>.jpg, 4K
webb render -s riso halftone -g m82 phantom      # some styles, some galaxies
webb render --width 5120                         # 5K
webb board                                       # contact sheet -> out/board.jpg
webb list                                        # style and galaxy keys
```

Working on the code itself: clone the repo and use `uv run webb ...` instead.

Type uses macOS system fonts (Futura, Helvetica, Courier New) and falls back to Pillow's
default font elsewhere.

## Project layout

```
webb/
├── cli.py          webb list | fetch | render | board
├── subjects.py     the seven galaxies: facts, framing, star paint-out, plate()
├── canvas.py       design grid, colour, noise and type helpers
└── styles/
    ├── contour.py     contour map
    ├── scanlines.py   ridgelines
    ├── riso.py        screen print (halftone.py reuses its layer split and inks)
    ├── halftone.py    Swiss halftone poster
    ├── field.py       colour field
    └── particles.py   particle field (reuses field.py colour ramps)
scripts/build_site.py  builds docs/index.html, the site at webb.deeptanshu.dev
```

## Credits

All source imagery comes from the **NASA/ESA/CSA James Webb Space Telescope** via
[ESA/Webb](https://esawebb.org/copyright/) under **CC BY 4.0**. The wallpapers are artistic
reinterpretations, not scientific images.

| Galaxy | Source | Credit |
|---|---|---|
| Cigar Galaxy | [weic2612a](https://esawebb.org/images/weic2612a/) | NASA, ESA, CSA, A. Smercina (STScI), T. Williams (University of Manchester), A. Pagan (STScI) |
| Phantom Galaxy | [potm2410a](https://esawebb.org/images/potm2410a/) | ESA/Webb, NASA & CSA, A. Adamo (Stockholm University) and the FEAST JWST team |
| Arp 107 | [weic2423a](https://esawebb.org/images/weic2423a/) | NASA, ESA, CSA, STScI |
| IC 2163 & NGC 2207 | [weic2426a](https://esawebb.org/images/weic2426a/) | NASA, ESA, CSA, STScI |
| The Penguin and the Egg | [weic2420a](https://esawebb.org/images/weic2420a/) | NASA, ESA, CSA, STScI |
| Centaurus A | [weic2615a](https://esawebb.org/images/weic2615a/) | NASA, ESA, CSA, STScI, A. Pagan (STScI), J. DePasquale (STScI), M. García Marín (ESA/STScI) |
| Sombrero Galaxy | Webb image of M104 | NASA, ESA, CSA, STScI |

**Code:** [MIT](LICENSE). **Wallpapers:** CC BY 4.0, so please keep the credit line above if you
share them.
