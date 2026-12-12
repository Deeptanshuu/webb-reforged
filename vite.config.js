import { execFileSync } from 'node:child_process'
import { resolve, sep } from 'node:path'
import { defineConfig } from 'vite'

const docs = resolve('docs')
const generator = resolve('scripts/build_site.py')
const sources = resolve('webb')

export default defineConfig({
  root: docs,
  publicDir: false,
  server: {
    host: '127.0.0.1',
    fs: { allow: [docs] },
  },
  plugins: [{
    name: 'webb-gallery',
    configureServer(server) {
      server.watcher.add([generator, sources])
    },
    handleHotUpdate({ file, server }) {
      if (file === generator || (file.startsWith(sources + sep) && file.endsWith('.py'))) {
        // Vite picks up the generated index.html and reloads the page.
        execFileSync('uv', ['run', 'python', generator])
        return []
      }
      // Keep the classic script usable from file:// and GitHub Pages.
      if (file === resolve(docs, 'gallery.js')) {
        server.ws.send({ type: 'full-reload' })
        return []
      }
    },
  }],
})
