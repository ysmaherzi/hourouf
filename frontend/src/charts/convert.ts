/** Reads a result in another shape, so that one format can be drawn in many ways. */
import type { Options, Result, ResultOf } from '@/api/client'
import { formatNumber, label } from '@/lib/format'

type Matrix = ResultOf<'matrix'>['data']
type Points = ResultOf<'points'>['data']
type Table = ResultOf<'table'>['data']
export type Group = { name: string; values: number[] }
export type Item = { label: string; value: number }
export type Labelled<T> = { data: T; options: Options }

const isNumber = (v: unknown): v is number => typeof v === 'number'
const MAX_FEATURES = 40

export function numericColumns({ columns, rows }: Table): number[] {
  return columns
    .map((_, i) => i)
    .filter((i) => {
      const values = rows.map((r) => r[i]).filter((v) => v != null)
      return values.length > 0 && values.every(isNumber) && new Set(values).size > 1
    })
}

export function toMatrix(r: Result, options: Options): Labelled<Matrix> | null {
  switch (r.format) {
    case 'matrix':
      return { data: r.data, options }
    case 'series': {
      const { x, series } = r.data
      if (x.length > 120) return null
      const data = {
        rows: series.map((s) => s.name),
        columns: x.map(String),
        values: series.map((s) => s.y),
      }
      return { data, options: { ...options, y_label: null } }
    }
    case 'network': {
      const ids = r.data.nodes.map((n) => n.id)
      if (ids.length > 40) return null
      const values = ids.map(() => ids.map((): number | null => null))
      for (const { source, target, weight } of r.data.links) {
        values[ids.indexOf(source)][ids.indexOf(target)] = weight
        values[ids.indexOf(target)][ids.indexOf(source)] = weight
      }
      return { data: { rows: ids, columns: ids, values }, options }
    }
    case 'links': {
      const { links } = r.data
      const columns = [...new Set(links.map((l) => l.group_label))]
      const rows = [...new Set(links.map((l) => l.feature_label))].slice(0, MAX_FEATURES)
      const scores = new Map(links.map((l) => [`${l.feature_label}|${l.group_label}`, l.score]))
      const values = rows.map((f) => columns.map((g) => scores.get(`${f}|${g}`) ?? null))
      return { data: { rows, columns, values }, options: { ...options, midpoint: 0 } }
    }
    default:
      return null
  }
}

export function toPoints(r: Result, options: Options): Labelled<Points> | null {
  if (r.format === 'points') return { data: r.data, options }
  if (r.format === 'series') {
    const { x, series } = r.data
    if (!x.every(isNumber)) return null
    const points = series.flatMap((s) =>
      s.y.flatMap((y, i) => (y == null ? [] : [{ x: x[i], y, label: `${x[i]}`, group: s.name }])),
    )
    return { data: { points }, options }
  }
  if (r.format === 'links') {
    const points = r.data.links.map((l) => ({
      x: l.score,
      y: -Math.log10(l.p_value),
      label: `${l.group_label} · ${l.feature_label}`,
      group: label(l.family),
    }))
    return {
      data: { points },
      options: { ...options, x_label: 'Score', y_label: '−log₁₀ de la p seule' },
    }
  }
  return null
}

const present = (values: (number | null)[]) => values.filter((v) => v != null)

/** Groups of values to compare. The rows of a matrix, or its columns when they are fewer. */
export function toGroups(r: Result): Group[] | null {
  switch (r.format) {
    case 'series':
      return r.data.series.map((s) => ({ name: s.name, values: present(s.y) }))
    case 'matrix': {
      const { rows, columns, values } = r.data
      return rows.length <= 40 || rows.length <= columns.length
        ? rows.map((name, i) => ({ name, values: present(values[i]) }))
        : columns.map((name, j) => ({ name, values: present(values.map((v) => v[j])) }))
    }
    case 'points':
      return [...Map.groupBy(r.data.points, (p) => p.group)].map(([name, points]) => ({
        name,
        values: points.map((p) => p.y),
      }))
    case 'links':
      return [...Map.groupBy(r.data.links, (l) => l.family)].map(([name, links]) => ({
        name: label(name),
        values: links.map((l) => l.score),
      }))
    case 'table': {
      // One number per row: compared along each of the other columns.
      const { columns, rows } = r.data
      const numeric = numericColumns(r.data)
      if (numeric.length !== 1) return null
      return columns.flatMap((title, i) => {
        if (i === numeric[0]) return []
        const kinds = Map.groupBy(rows, (row) => row[i])
        if (kinds.size < 2 || kinds.size > 12) return []
        return [...kinds].map(([kind, some]) => ({
          name: `${title} : ${kind}`,
          values: some.map((row) => row[numeric[0]]).filter(isNumber),
        }))
      })
    }
    default:
      return null
  }
}

export function toItems(r: Result): Item[] | null {
  const kept = (label: string, value: unknown) => (isNumber(value) ? [{ label, value }] : [])
  switch (r.format) {
    case 'series': {
      const several = r.data.series.length > 1
      return r.data.series.flatMap((s) =>
        s.y.flatMap((v, i) => kept(several ? `${r.data.x[i]} · ${s.name}` : `${r.data.x[i]}`, v)),
      )
    }
    case 'matrix':
      return r.data.rows.flatMap((row, i) =>
        r.data.columns.flatMap((column, j) => kept(`${row} · ${column}`, r.data.values[i][j])),
      )
    case 'points':
      return r.data.points.map((p) => ({ label: p.label, value: p.y }))
    case 'network':
      return r.data.links.map((l) => ({ label: `${l.source} – ${l.target}`, value: l.weight }))
    case 'links':
      return r.data.links.map((l) => ({
        label: `${l.group_label} · ${l.feature_label}`,
        value: l.score,
      }))
    case 'passages':
      return r.data.passages.map((p) => ({ label: `${p.surah}:${p.verse}`, value: p.words.length }))
    case 'table': {
      const numeric = numericColumns(r.data)
      if (numeric.length !== 1) return null
      return r.data.rows.flatMap((row) =>
        kept(row.filter((_, i) => i !== numeric[0]).join(' · '), row[numeric[0]]),
      )
    }
    default:
      return null
  }
}

/** Counts of points in a grid, drawn as a heatmap. */
export function toGrid({ points }: Points): Matrix {
  const bins = (values: number[], n: number) => {
    const [low, high] = [Math.min(...values), Math.max(...values)]
    const step = (high - low) / n || 1
    return {
      at: (v: number) => Math.min(n - 1, Math.floor((v - low) / step)),
      names: Array.from({ length: n }, (_, i) =>
        formatNumber(Number((low + (i + 0.5) * step).toPrecision(3))),
      ),
    }
  }
  const x = bins(points.map((p) => p.x), 24)
  const y = bins(points.map((p) => p.y), 14)
  const values = y.names.map(() => x.names.map((): number | null => null))
  for (const p of points) {
    const row = values[y.at(p.y)]
    row[x.at(p.x)] = (row[x.at(p.x)] ?? 0) + 1
  }
  return { rows: y.names.toReversed(), columns: x.names, values: values.toReversed() }
}
