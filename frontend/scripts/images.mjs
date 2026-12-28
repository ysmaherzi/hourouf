/**
 * Draws every result of every run in every type that suits it, with the charts of the site.
 * node scripts/images.mjs <runs.json> <folder>      (see `make images`)
 */
import { existsSync } from 'node:fs'
import { mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { renderAsync } from '@resvg/resvg-js'
import * as echarts from 'echarts'
import { createServer } from 'vite'

const WIDTH = 1100
const HEADER = 78
const MARGIN = 24
const FONT = 'Arial, Geeza Pro, Arial Unicode MS, sans-serif'
// Reading every font of the system for each image is slow: on macOS these are enough.
const MAC = '/System/Library/Fonts/'
const FILES = ['Supplemental/Arial.ttf', 'Supplemental/Arial Bold.ttf', 'GeezaPro.ttc', 'Supplemental/Arial Unicode.ttf'].map((f) => MAC + f)
const FONTS = FILES.every(existsSync)
  ? { loadSystemFonts: false, fontFiles: FILES, defaultFontFamily: 'Arial' }
  : { loadSystemFonts: true, defaultFontFamily: 'Arial' }
const NOT_DRAWN = ['table', 'passages', 'links']

const [source, folder] = process.argv.slice(2)
if (!source || !folder) throw new Error('usage: images.mjs <runs.json> <folder>')
const target = resolve(folder)

const escape = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])

const vite = await createServer({
  server: { middlewareMode: true, hmr: false, ws: false },
  appType: 'custom',
  logLevel: 'error',
})
const { availableTypes, build, NAMES, titleOf } = await vite.ssrLoadModule('/src/charts/build.ts')
const { LIGHT } = await vite.ssrLoadModule('/src/charts/palette.ts')
const { describeParameters, formatDate, label } = await vite.ssrLoadModule('/src/lib/format.ts')

function draw({ option, height = 340 }, title, subtitle) {
  const chart = echarts.init(null, null, {
    renderer: 'svg',
    ssr: true,
    width: WIDTH - 2 * MARGIN,
    height: height + 20,
  })
  // A still image shows everything at once: neither zoom nor animation.
  chart.setOption({
    ...option,
    animation: false,
    dataZoom: [],
    textStyle: { ...option.textStyle, fontFamily: FONT },
  })
  const inside = chart
    .renderToSVGString()
    .replace('<svg ', `<svg x="${MARGIN}" y="${HEADER}" `)
  chart.dispose()
  const full = height + 20 + HEADER + 12
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${WIDTH}" height="${full}" font-family="${FONT}">
<rect width="100%" height="100%" fill="${LIGHT.surface}"/>
<text x="${MARGIN}" y="34" font-size="20" font-weight="600" fill="${LIGHT.text}">${escape(title)}</text>
<text x="${MARGIN}" y="57" font-size="12.5" fill="${LIGHT.secondary}">${escape(subtitle)}</text>
${inside}</svg>`
}

// Only this script writes in the folder: anything else stops it before deleting.
const known = /^(index\.html|images\.json|\.DS_Store|[a-z0-9_]+)$/
const present = await readdir(target).catch(() => [])
const foreign = present.filter((name) => !known.test(name))
if (foreign.length) throw new Error(`unexpected files in ${target}: ${foreign.join(', ')}`)

const runs = JSON.parse(await readFile(source, 'utf8'))
await rm(target, { recursive: true, force: true })
const sections = []
const index = [] // read by the site, through the API
let count = 0
for (const { slug, title, family, run } of runs) {
  const where = join(slug, `run-${run.id}`)
  await mkdir(join(target, where), { recursive: true })
  const parameters = describeParameters(run.parameters)
  const images = []
  for (const result of run.results) {
    for (const type of availableTypes(result, LIGHT)) {
      if (NOT_DRAWN.includes(type)) continue
      const heading = titleOf(result, type)
      const drawing = build(result, type, heading, LIGHT)
      const svg = draw(
        drawing,
        heading,
        `${NAMES[type]} · ${title} · exécution ${run.id}`,
      )
      const png = await renderAsync(svg, {
        fitTo: { mode: 'zoom', value: 1.5 },
        font: FONTS,
      })
      const file = join(where, `${result.name}-${type}.png`)
      await writeFile(join(target, file), png.asPng())
      images.push({ file, type, title: heading, caption: `${heading} — ${NAMES[type]}` })
      count++
    }
  }
  index.push({
    slug,
    title,
    run_id: run.id,
    finished_at: run.finished_at,
    parameters: run.parameters,
    images: images.map(({ file, type, title }) => ({ file, type, title })),
  })
  sections.push(`<section id="${slug}-${run.id}"><h2>${escape(title)}</h2>
<p>${escape(label(family))} · exécution ${run.id}, ${escape(formatDate(run.finished_at))}<br>${escape(parameters)}</p>
<div>${images.map((i) => `<a href="${i.file}"><img loading="lazy" src="${i.file}" alt="${escape(i.caption)}"><span>${escape(i.caption)}</span></a>`).join('\n')}</div></section>`)
}
const menu = runs
  .map(({ slug, title, run }) => `<li><a href="#${slug}-${run.id}">${escape(title)}</a> (${run.id})</li>`)
  .join('\n')
await writeFile(
  join(target, 'index.html'),
  `<!doctype html><html lang="fr"><meta charset="utf-8"><title>Hourouf : images des graphes</title>
<style>body{font:15px/1.5 system-ui,sans-serif;margin:2rem;color:#191919}section>p{color:#666}
section>div{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:1rem}
section a{color:inherit;text-decoration:none;border:1px solid #e6e6e6;border-radius:6px;padding:.5rem}
img{width:100%;height:220px;object-fit:contain;display:block}span{font-size:13px}</style>
<h1>${count} graphes, ${runs.length} exécutions</h1><ul>${menu}</ul>${sections.join('\n')}</html>`,
)
await writeFile(join(target, 'images.json'), `${JSON.stringify(index, null, 1)}\n`)
await vite.close()
console.log(`${count} images, ${runs.length} runs: ${target}`)
