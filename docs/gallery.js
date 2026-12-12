(() => {
  const $ = (id) => document.getElementById(id)
  const N = G.length, NS = S.length
  const src = (g, s) => `img/${S[s].key}/${G[g].key}.jpg`
  const no = (g, s) => String(g * NS + s + 1).padStart(2, '0')
  const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;')
  const dl = (g, s) => `${REL}/webb-${G[g].key}-${S[s].key}-4k.jpg`
  const lb = $('lb'), lbimg = $('lbimg')
  let g = 0, s = 0
  let lastGalaxy, lastStyle

  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  const running = new Map()
  function stop(element) {
    running.get(element)?.cancel()
    running.delete(element)
  }
  function play(element, frames, duration, delay = 0) {
    stop(element)
    if (reduced.matches || !element.animate) return
    const animation = element.animate(frames, {
      duration, delay, easing: 'cubic-bezier(.2,.75,.2,1)', fill: 'backwards',
    })
    running.set(element, animation)
    animation.onfinish = () => {
      if (running.get(element) === animation) running.delete(element)
    }
  }
  reduced.addEventListener('change', () => running.forEach((_, element) => stop(element)))

  function visible(rect) {
    return rect.width > 0 && rect.bottom > 0 && rect.top < innerHeight
  }

  // Keep the last print behind the new one until the image is ready.
  function showPrint(url, direction, first) {
    const hero = $('hero'), under = $('under')
    if (hero.getAttribute('src') === url && !first) return
    stop(hero)
    const previous = hero.currentSrc
    if (previous && !first) under.src = previous
    hero.onload = () => {
      if (pinned !== null || reduced.matches || !visible(hero.getBoundingClientRect())) return
      if (first || !previous) {
        play(hero, [{ opacity: 0, transform: 'scale(1.035)' }, { opacity: 1, transform: 'none' }], 740)
      } else {
        // A change of galaxy travels with the arrows. A change of style pulls
        // the new print across the same galaxy, like the comparison divider.
        const edge = direction > 0 ? '0 0 0 100%' : '0 100% 0 0'
        play(hero, [
          { clipPath: 'inset(' + edge + ')' },
          { clipPath: 'inset(0 0 0 0)' },
        ], 540)
      }
    }
    hero.src = url
  }

  // Measure before and after a layout switch. Animate only prints in view,
  // and stagger new arrivals instead of pulling them in from far off screen.
  function positions() {
    const rects = new Map()
    if (reduced.matches) return rects
    for (const tile of tiles) {
      const rect = tile.getBoundingClientRect()
      if (visible(rect)) rects.set(tile, rect)
    }
    return rects
  }
  function arrange(before) {
    let delay = 0
    const visibleTiles = [...positions()].sort(([, a], [, b]) => a.top - b.top || a.left - b.left)
    for (const [tile, rect] of visibleTiles) {
      const old = before.get(tile)
      const dx = old && old.left - rect.left, dy = old && old.top - rect.top
      const scale = old && old.width / rect.width
      if (old && scale < 1.6 && scale > .65 && Math.hypot(dx, dy) < rect.width) {
        play(tile, [
          { transform: `translate(${dx}px,${dy}px) scale(${scale})` },
          { transform: 'none' },
        ], 380)
      } else {
        play(tile, [
          { opacity: 0, clipPath: 'inset(0 0 22% 0)', transform: 'translateY(14px)' },
          { opacity: 1, clipPath: 'inset(0)', transform: 'none' },
        ], 420, delay)
        delay = Math.min(delay + 28, 168)
      }
    }
  }

  // Keep the left style fixed while switching prints on the right.
  let pinned = null
  $('leftName').innerHTML = S.map((style, i) => `<option value="${i}">${esc(style.name)}</option>`).join('')
  $('leftName').onchange = () => {
    pinned = +$('leftName').value
    compare()
  }
  function compare() {
    const active = pinned !== null
    $('compare').setAttribute('aria-pressed', active)
    $('compare').textContent = active ? 'Exit compare' : 'Compare'
    $('comparison').hidden = !active
    $('zoom').disabled = active
    if (!active) return
    stop($('hero'))
    $('pinned').src = src(g, pinned)
    $('leftName').value = pinned
    for (const option of $('leftName').options) option.disabled = +option.value === s
    $('rightName').textContent = S[s].name
    $('split').setAttribute('aria-label', 'Compare ' + S[pinned].name + ' with ' + S[s].name)
  }
  function updateSplit() {
    $('art').style.setProperty('--split', $('split').value + '%')
  }
  $('split').addEventListener('input', updateSplit)
  $('compare').onclick = () => {
    if (pinned === null) {
      pinned = (s + 1) % NS
      $('split').value = 50
      updateSplit()
    } else pinned = null
    compare()
    if (pinned !== null) {
      play($('comparison'), [{ clipPath: 'inset(0 50% 0 50%)' }, { clipPath: 'inset(0)' }], 340)
      $('split').focus({ preventScroll: true })
      if ($('art').getBoundingClientRect().top < 0) $('art').scrollIntoView({ block: 'center' })
    }
  }
  // Move the same buttons between a curated wall and a numbered index.
  const tiles = Array.from($('prints').children)
  const groups = Array.from($('byGalaxy').querySelectorAll('.sheets'))
  let filter = 'all'
  function catalogue(index) {
    const before = positions()
    tiles.forEach(stop)
    $('index').setAttribute('aria-pressed', index)
    $('wall').setAttribute('aria-pressed', !index)
    $('byGalaxy').hidden = !index
    $('prints').hidden = index
    $('prints').classList.toggle('filtered', filter !== 'all')
    $('byGalaxy').classList.toggle('filtered', filter !== 'all')
    const order = index || filter !== 'all'
      ? [...tiles].sort((a, b) => (+a.dataset.g - b.dataset.g) * NS + (+a.dataset.s - b.dataset.s))
      : tiles
    for (const tile of order) {
      tile.hidden = filter !== 'all' && tile.dataset.s !== filter
      const parent = index ? groups[tile.dataset.g] : $('prints')
      parent.append(tile)
    }
    arrange(before)
  }
  if (!reduced.matches && 'IntersectionObserver' in window) {
    const entrance = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        entrance.disconnect()
        arrange(new Map())
      }
    }, { rootMargin: '0px 0px -8% 0px' })
    entrance.observe($('prints'))
  }
  $('wall').onclick = () => catalogue(false)
  $('index').onclick = () => catalogue(true)
  $('filters').onclick = ev => {
    const button = ev.target.closest('[data-filter]')
    if (!button) return
    filter = button.dataset.filter
    for (const b of $('filters').children) b.setAttribute('aria-pressed', b === button)
    catalogue(!$('byGalaxy').hidden)
  }

  // The viewer sets the initial print. Local edits here leave the viewer in place.
  function proof() {
    const gi = +$('subject').value, si = +$('style').value, output = $('output').value
    const galaxy = G[gi], style = S[si], all = output === 'all', download = output === 'download'
    const width = all || download ? 3840 : Number(output)
    $('subject').disabled = $('style').disabled = all
    const sample = $('sample'), next = all ? 'img/board.jpg' : src(gi, si)
    if (sample.getAttribute('src') !== next) {
      sample.onload = () => {
        if (visible(sample.getBoundingClientRect())) {
          play(sample, [{ clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0)' }], 520)
        }
      }
      sample.src = next
    }
    $('sample').alt = all ? 'All 42 wallpapers' : galaxy.name + ', ' + style.name
    $('proofName').textContent = all ? 'All 42 prints' : no(gi, si) + ' / ' + galaxy.name + ' · ' + style.name
    $('size').textContent = width + ' × ' + width * 9 / 16
    if (all) {
      $('cmd').textContent = 'webb render'
      $('destination').textContent = 'Writes all 42 JPEGs to out/ by style.'
    } else if (download) {
      $('cmd').textContent = `webb wallpaper ${galaxy.key} ${style.key} --no-set`
      $('destination').textContent = 'Saves the finished JPEG without changing your desktop.'
    } else {
      $('cmd').textContent = `webb render -g ${galaxy.key} -s ${style.key} --width ${width}`
      $('destination').textContent = `Writes out/${style.key}/${galaxy.key}.jpg`
    }
  }
  $('render').addEventListener('change', proof)
  for (const button of document.querySelectorAll('[data-copy]')) {
    button.onclick = () => copy(button, $(button.dataset.copy).textContent)
  }

  function credit(i) {
    for (const button of $('galaxies').children) button.setAttribute('aria-pressed', +button.dataset.credit === i)
    Array.from($('byline').children).forEach((item, j) => {
      const reveal = item.hidden && i === j
      item.hidden = i !== j
      if (reveal) {
        const image = item.querySelector('img')
        if (visible(image.getBoundingClientRect())) {
          play(image, [{ opacity: 0, transform: 'scale(.975)' }, { opacity: 1, transform: 'none' }], 440)
          play(item.querySelector('h3'), [{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], 320)
        }
      }
    })
  }
  $('galaxies').onclick = ev => {
    const button = ev.target.closest('[data-credit]')
    if (button) credit(+button.dataset.credit)
  }
  $('copyCredit').onclick = () => {
    const item = $('byline').querySelector('article:not([hidden])')
    const name = item.querySelector('h3').textContent
    const author = item.querySelector('p').textContent
    copy($('copyCredit'), `${name} — Webb Reforged, adapted from ${author}. ${item.querySelector('a').href} · CC BY 4.0 https://creativecommons.org/licenses/by/4.0/`)
  }
  async function copy(b, value) {
    const label = b.textContent
    b.disabled = true
    try {
      await navigator.clipboard.writeText(value)
      b.textContent = 'Copied'
    } catch {
      window.prompt('Copy this text', value)
    } finally {
      setTimeout(() => { b.textContent = label; b.disabled = false }, 1400)
    }
  }
  $('share').onclick = () => copy($('share'), 'https://webb.deeptanshu.dev/#' + G[g].key + '/' + S[s].key)

  $('strip').innerHTML = S.map((x, i) => `<button type="button" data-s="${i}"><span class="tile"><img alt="" width="1280" height="720"></span><span class="cap"><span class="n"></span>${x.name}</span></button>`).join('')

  const show = (first) => {
    const x = G[g], y = S[s], u = src(g, s), hero = $('hero')
    const changedGalaxy = lastGalaxy !== g
    const direction = first || !changedGalaxy ? 0 : ((g - lastGalaxy + N) % N <= N / 2 ? 1 : -1)
    showPrint(u, direction, lastGalaxy === undefined)
    hero.alt = `${x.name}, ${y.name.toLowerCase()}`
    $('open').href = u
    $('dl').href = dl(g, s); $('lbdl').href = dl(g, s)
    $('num').textContent = `${no(g, s)} of ${N * NS}`
    if (lb.open) fill()
    $('galaxy').textContent = x.name
    $('title').textContent = y.name
    for (const [id, delta] of [['prev', -1], ['next', 1]]) {
      const b = $(id), i = (g + delta + N) % N
      b.dataset.g = i
      b.querySelector('span').textContent = G[i].name
      b.setAttribute('aria-label', (delta < 0 ? 'Previous' : 'Next') + ' galaxy, ' + G[i].name)
    }
    compare()
    $('subject').value = g
    $('style').value = s
    proof()
    credit(g)
    $('desc').textContent = y.desc
    const facts = [['Catalogue', x.cat], ['Distance', x.dist], ['Constellation', x.con], ['Right ascension', x.ra], ['Declination', x.dec], ['Instrument', x.inst]].filter((f) => f[1])
    $('facts').innerHTML = facts.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('')
    document.querySelectorAll('#strip button').forEach((b, i) => {
      b.setAttribute('aria-pressed', i === s); b.setAttribute('aria-label', `${x.name}, ${S[i].name.toLowerCase()}`)
      const im = b.querySelector('img'); im.src = src(g, i); b.querySelector('.n').textContent = no(g, i)
    })
    document.querySelectorAll('.pick').forEach((b) => b.classList.toggle('on', +b.dataset.g === g && +b.dataset.s === s))
    if (!reduced.matches && !lb.open && visible($('art').getBoundingClientRect())) {
      if (changedGalaxy) {
        play($('galaxy'), [
          { opacity: 0, transform: `translateX(${direction * 36}px)` },
          { opacity: 1, transform: 'none' },
        ], 430)
        Array.from($('strip').children).forEach((button, i) => {
          play(button, [
            { opacity: .15, transform: 'translateY(9px)' }, { opacity: 1, transform: 'none' },
          ], 330, (direction < 0 ? NS - i - 1 : i) * 34)
        })
      }
      if (lastStyle !== s) {
        play($('title'), [{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], 350)
      }
    }
    lastGalaxy = g
    lastStyle = s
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
  lbimg.addEventListener('click', () => lb.close())

  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return
    if (b.id === 'zoom' || b.id === 'full') return full()
    if (b.id === 'lbclose') return lb.close()
    if (b.dataset.g == null && b.dataset.s == null) return
    if (b.dataset.g != null) g = +b.dataset.g
    if (b.classList.contains('pick')) pinned = null
    if (b.dataset.s != null) {
      if (+b.dataset.s === pinned) pinned = s
      s = +b.dataset.s
    }
    show()
    if (b.classList.contains('pick')) {
      $('galaxy').focus({ preventScroll: true })
      $('top').scrollIntoView()
    }
  })
  document.addEventListener('keydown', (ev) => {
    if (ev.metaKey || ev.ctrlKey || ev.altKey || ev.target.closest('select, textarea, .sect')) return
    const k = ev.key
    if ((k === 'f' || k === 'F') && !lb.open) return full()
    if (k === 'Escape' && !lb.open && pinned !== null) {
      $('compare').click()
      $('compare').focus({ preventScroll: true })
      return
    }
    if (ev.target.matches('input')) return
    if (k === 'ArrowRight' || k === 'ArrowLeft') g = (g + (k === 'ArrowRight' ? 1 : N - 1)) % N
    else if ((lb.open || ev.target.closest('.shelf, #strip')) && (k === 'ArrowDown' || k === 'ArrowUp')) {
      const next = (s + (k === 'ArrowDown' ? 1 : NS - 1)) % NS
      if (next === pinned) pinned = s
      s = next
    } else return
    ev.preventDefault()
    show()
    if (ev.target.closest('#strip')) $('strip').children[s].focus({ preventScroll: true })
  })

  function readSelection() {
    const [galaxy, style] = location.hash.slice(1).split('/')
    const gi = G.findIndex(x => x.key === galaxy), si = S.findIndex(x => x.key === style)
    if (gi < 0 && si < 0) return false
    if (gi >= 0) g = gi
    if (si >= 0) s = si
    pinned = null
    show(true)
    return true
  }
  if (!readSelection()) show(true)
  addEventListener('hashchange', () => {
    if (readSelection()) $('top').scrollIntoView()
  })
})()
