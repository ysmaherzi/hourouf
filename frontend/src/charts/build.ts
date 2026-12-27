/** Any result, drawn as any of the types that suit it. Used by the site and by the images. */
import type { Chart, ChartType, Options, Result } from '@/api/client'
import type { Drawing } from './base'
import { toGrid, toGroups, toItems, toMatrix, toPoints } from './convert'
import { drawHeatmap } from './heatmap'
import { drawHistogram } from './histogram'
import { drawNetwork } from './network'
import type { Theme } from './palette'
import { drawScatter } from './scatter'
import { drawArea, drawBars, drawLine, drawRadar, drawStep } from './series'
import {
  drawBoxplot,
  drawBubble,
  drawChord,
  drawCumulative,
  drawDraws,
  drawPairs,
  drawParallel,
  drawRanking,
  tableParallel,
} from './shapes'

export const NAMES: Record<ChartType, string> = {
  bars: 'Barres',
  line: 'Courbe',
  radar: 'Radar',
  histogram: 'Histogramme',
  heatmap: 'Carte de chaleur',
  scatter: 'Nuage de points',
  network: 'Réseau',
  table: 'Tableau',
  passages: 'Versets',
  links: 'Liaisons',
  area: 'Aires',
  step: 'Escalier',
  boxplot: 'Boîtes à moustaches',
  cumulative: 'Courbe cumulée',
  ranking: 'Classement',
  parallel: 'Axes parallèles',
  bubble: 'Bulles',
  density: 'Densité',
  pairs: 'Colonnes deux à deux',
  chord: 'Cordes',
}

const COLOURS = 8 // beyond, series can no longer be told apart
const CARTESIAN = { bars: drawBars, line: drawLine, area: drawArea, step: drawStep, radar: drawRadar }

/** Options of the chart declared with this type; otherwise those of the others. */
export function optionsFor(result: Result, type: ChartType): Options {
  const own = result.charts.find((c) => c.type === type)
  return own?.options ?? Object.assign({}, ...result.charts.map((c) => c.options))
}

/** null when the type does not suit the data. Tables, verses and links are not drawn here. */
export function build(result: Result, type: ChartType, title: string, t: Theme): Drawing | null {
  const r = result
  const options = optionsFor(r, type)
  const declared = r.charts.some((c) => c.type === type)
  switch (type) {
    case 'bars':
    case 'line':
    case 'area':
    case 'step':
    case 'radar': {
      if (r.format === 'distribution')
        return type === 'area' ? drawDraws(r.data, options, false, t) : null
      if (r.format === 'passages') {
        const items = toItems(r)!
        const data = {
          x: items.map((i) => i.label),
          series: [{ name: 'Mots surlignés', y: items.map((i) => i.value) }],
        }
        return drawBars({ data, options: { x_label: 'Verset', y_label: 'Mots surlignés' } as Options, title }, t)
      }
      if (r.format !== 'series' && r.format !== 'matrix') return null
      const data =
        r.format === 'series'
          ? r.data
          : { x: r.data.columns, series: r.data.rows.map((name, i) => ({ name, y: r.data.values[i] })) }
      if (data.series.length > COLOURS || data.x.length < 2) return null
      if (type === 'radar' && (data.x.length < 3 || data.x.length > 40)) return null
      // A line joins values that follow one another, not separate categories.
      const ordered = data.x.every((x) => x !== '' && Number.isFinite(Number(x)))
      const linear = r.charts.some((c) => ['line', 'area', 'step'].includes(c.type))
      if (['line', 'area', 'step'].includes(type) && !ordered && !linear) return null
      // The vertical axis carries the values, not the rows of the matrix.
      const shown = r.format === 'matrix' ? { ...options, y_label: null } : options
      return CARTESIAN[type]({ data, options: shown, title }, t)
    }
    case 'histogram':
      return r.format === 'distribution' ? drawHistogram({ data: r.data, options, title }, t) : null
    case 'network':
      return r.format === 'network' ? drawNetwork({ data: r.data, title }, t) : null
    case 'chord':
      return r.format === 'network' && r.data.nodes.length <= 40 ? drawChord(r.data, t) : null
    case 'pairs':
      return r.format === 'table' ? drawPairs(r.data, t) : null
    case 'heatmap':
    case 'bubble': {
      const m = toMatrix(r, options)
      if (!m || (m.data.rows.length < 2 && !declared)) return null
      if (type === 'heatmap') return drawHeatmap({ ...m, title }, t)
      return m.data.rows.length * m.data.columns.length <= 1500 ? drawBubble(m.data, m.options, t) : null
    }
    case 'parallel': {
      if (r.format === 'table') return tableParallel(r.data, t)
      if (r.format !== 'matrix') return null
      const { rows, columns, values } = r.data
      if (columns.length < 3 || columns.length > 24 || rows.length < 2 || rows.length > 130) return null
      const all = values.flat().filter((v) => v != null)
      const [min, max] = [Math.min(...all), Math.max(...all)]
      return drawParallel(
        columns.map((name) => ({ name, min, max })),
        rows.map((name, i) => ({ name, values: values[i] })),
        t,
      )
    }
    case 'scatter':
    case 'density': {
      const p = toPoints(r, options)
      if (!p) return null
      const groups = new Set(p.data.points.map((x) => x.group)).size
      if (type === 'scatter') return groups <= COLOURS ? drawScatter({ ...p, title }, t) : null
      if (p.data.points.length < 30) return null
      return drawHeatmap(
        { data: toGrid(p.data), options: { ...p.options, unit: null, midpoint: null }, title, counts: true },
        t,
      )
    }
    case 'boxplot':
    case 'cumulative': {
      if (r.format === 'distribution')
        return type === 'cumulative' ? drawDraws(r.data, options, true, t) : null
      const groups = toGroups(r)?.filter((g) => g.values.length > 0)
      if (!groups?.length || Math.max(...groups.map((g) => g.values.length)) < 5) return null
      const shown = r.format === 'matrix' ? { ...options, y_label: null } : r.format === 'links' ? { ...options, y_label: 'Score' } : options
      if (type === 'boxplot') return groups.length <= 40 ? drawBoxplot(groups, shown, t) : null
      return groups.length <= COLOURS ? drawCumulative(groups, shown, t) : null
    }
    case 'ranking': {
      const items = toItems(r)
      if (!items || items.length < 2) return null
      const shown = r.format === 'matrix' ? { ...options, y_label: null } : r.format === 'links' ? { ...options, y_label: 'Score' } : options
      return drawRanking(items, shown, t)
    }
    default:
      return null
  }
}

/** Types that suit the result; those that are not drawn by ECharts come from the site itself. */
export function availableTypes(result: Result, t: Theme): ChartType[] {
  const own: ChartType[] = ['table', 'passages', 'links']
  return result.possible_types.filter(
    (type) => own.includes(type) || build(result, type, '', t) !== null,
  )
}

export const titleOf = (result: Result, type: ChartType): string =>
  (result.charts.find((c: Chart) => c.type === type) ?? result.charts[0]).title
