/** Charts shared by several formats: see convert.ts for the shapes they take. */
import type { Options, ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { axis, base, columnLabels, type Drawing, type EChartsOption } from './base'
import { numericColumns, type Group, type Item } from './convert'
import type { Theme } from './palette'

const SHOWN = 30

/** Tooltip made of text only: labels come from the data. */
function tooltip(t: Theme, text: (p: { seriesIndex: number; dataIndex: number }) => string) {
  return {
    ...(base(t).tooltip as object),
    formatter: (raw: unknown) => {
      const box = document.createElement('div')
      box.textContent = text(raw as { seriesIndex: number; dataIndex: number })
      return box
    },
  }
}

const valueName = ({ y_label, unit }: Options) =>
  y_label && unit ? `${y_label} (${unit})` : (y_label ?? unit)

const names = (t: Theme, data: string[]) => ({
  type: 'category' as const,
  data,
  inverse: true,
  ...axis(t),
  axisLabel: { color: t.text, width: 430, overflow: 'truncate' as const, interval: 0 },
  splitLine: { show: false },
})

function quantile(sorted: number[], q: number): number {
  const at = (sorted.length - 1) * q
  const low = Math.floor(at)
  return sorted[low] + (at - low) * ((sorted[low + 1] ?? sorted[low]) - sorted[low])
}

/** Box: quartiles and median. Whiskers: last values within 1.5 × the box; beyond, points. */
export function drawBoxplot(groups: Group[], options: Options, t: Theme): Drawing {
  const boxes = groups.map(({ values }) => {
    const v = values.toSorted((a, b) => a - b)
    const [q1, q2, q3] = [0.25, 0.5, 0.75].map((q) => quantile(v, q))
    const reach = 1.5 * (q3 - q1)
    const inside = v.filter((x) => x >= q1 - reach && x <= q3 + reach)
    return { box: [inside[0], q1, q2, q3, inside.at(-1)!], beyond: v.filter((x) => !inside.includes(x)) }
  })
  const option: EChartsOption = {
    ...base(t),
    legend: { show: false },
    grid: { left: 8, right: 24, top: 12, bottom: 40, containLabel: true },
    tooltip: tooltip(t, ({ seriesIndex, dataIndex: i }) =>
      seriesIndex === 0
        ? `${groups[i].name} : médiane ${formatNumber(boxes[i].box[2])}, moitié centrale de ${formatNumber(boxes[i].box[1])} à ${formatNumber(boxes[i].box[3])}`
        : 'Valeur isolée',
    ),
    xAxis: { type: 'value', scale: true, ...axis(t, valueName(options)) },
    yAxis: names(t, groups.map((g) => `${g.name || 'Toutes'} (n = ${g.values.length})`)),
    series: [
      {
        type: 'boxplot',
        data: boxes.map((b) => b.box),
        boxWidth: [7, 24],
        itemStyle: { color: t.sequential[0], borderColor: t.series[0], borderWidth: 1.5 },
      },
      {
        type: 'scatter',
        symbolSize: 6,
        itemStyle: { color: t.series[0], opacity: 0.45 },
        data: boxes.flatMap((b, i) => b.beyond.map((v) => [v, i])),
      },
    ],
  }
  return { option, height: 80 + Math.max(groups.length, 3) * 34 }
}

function curves(lines: { name: string; data: number[][] }[], x: string | null | undefined, t: Theme) {
  const several = lines.length > 1
  return {
    ...base(t),
    legend: { ...base(t).legend, show: several },
    grid: { left: 8, right: 24, top: several ? 62 : 36, bottom: 32, containLabel: true },
    tooltip: tooltip(t, ({ seriesIndex: s, dataIndex: i }) => {
      const [value, share] = lines[s].data[i]
      return `${lines[s].name} : ${formatNumber(share)} % des valeurs ≤ ${formatNumber(value)}`
    }),
    xAxis: { type: 'value', scale: true, ...axis(t, x) },
    yAxis: { type: 'value', max: 100, ...axis(t, 'Part des valeurs (%)', true) },
  } satisfies EChartsOption
}

/** Share of the values below each value. */
export function drawCumulative(groups: Group[], options: Options, t: Theme): Drawing {
  const lines = groups.map(({ name, values }) => {
    const v = values.toSorted((a, b) => a - b)
    return { name: name || 'Toutes', data: v.map((x, i) => [x, (100 * (i + 1)) / v.length]) }
  })
  const option: EChartsOption = {
    ...curves(lines, valueName(options), t),
    series: lines.map((l) => ({
      type: 'line',
      step: 'end',
      name: l.name,
      data: l.data,
      symbolSize: 5,
      showSymbol: l.data.length <= 60,
      lineStyle: { width: 2 },
    })),
  }
  return { option, height: 360 }
}

type Distribution = ResultOf<'distribution'>['data']

/** The same draws as the histogram, as an area or as a cumulated share. */
export function drawDraws(
  { edges, counts, observed }: Distribution,
  options: Options,
  cumulative: boolean,
  t: Theme,
): Drawing {
  const total = counts.reduce((a, b) => a + b, 0)
  let sum = 0
  const data = cumulative
    ? [[edges[0], 0], ...counts.map((n, i) => [edges[i + 1], (100 * (sum += n)) / total])]
    : [
        [edges[0], 0],
        ...counts.map((n, i) => [(edges[i] + edges[i + 1]) / 2, n]),
        [edges.at(-1)!, 0],
      ]
  const shown = observed == null ? edges : [...edges, observed]
  const [min, max] = [Math.min(...shown), Math.max(...shown)]
  const margin = (max - min || 1) * 0.03
  const frame = curves([{ name: 'Tirages', data }], options.x_label, t)
  const option: EChartsOption = {
    ...frame,
    tooltip: cumulative
      ? frame.tooltip
      : tooltip(t, ({ dataIndex: i }) => `${formatNumber(data[i][0])} : ${formatNumber(data[i][1])}`),
    grid: { ...frame.grid, top: 48 },
    xAxis: {
      ...frame.xAxis,
      min: min - margin,
      max: max + margin,
      axisLabel: { ...axis(t).axisLabel, showMinLabel: false, showMaxLabel: false },
    },
    // The name stays above the label of the observed value.
    yAxis: cumulative
      ? { ...frame.yAxis, nameGap: 26 }
      : { type: 'value', ...axis(t, options.y_label, true), nameGap: 26 },
    series: [
      {
        type: 'line',
        name: 'Tirages',
        data,
        showSymbol: false,
        lineStyle: { width: 2 },
        areaStyle: { opacity: cumulative ? 0 : 0.15 },
        markLine:
          observed == null
            ? undefined
            : {
                symbol: 'none',
                silent: true,
                lineStyle: { color: t.secondary, width: 1.5, type: [6, 4] },
                label: { color: t.text, formatter: `Observé : ${formatNumber(observed)}` },
                data: [{ xAxis: observed }],
              },
      },
    ],
  }
  return { option }
}

/** The strongest values, whatever their sign. */
export function drawRanking(items: Item[], options: Options, t: Theme): Drawing {
  const shown = items
    .toSorted((a, b) => Math.abs(b.value) - Math.abs(a.value))
    .slice(0, SHOWN)
    .toSorted((a, b) => b.value - a.value)
  const negative = shown.some((x) => x.value < 0)
  const note = items.length > SHOWN ? `${SHOWN} valeurs les plus fortes sur ${formatNumber(items.length)}` : ''
  const option: EChartsOption = {
    ...base(t),
    grid: { left: 8, right: 56, top: 12, bottom: 40, containLabel: true },
    tooltip: tooltip(t, ({ dataIndex: i }) => `${shown[i].label} : ${formatNumber(shown[i].value, options.unit)}`),
    xAxis: { type: 'value', boundaryGap: negative ? ['10%', '10%'] : undefined, ...axis(t, [valueName(options), note].filter(Boolean).join(' · ')) },
    yAxis: names(t, shown.map((x) => x.label)),
    series: [
      {
        type: 'bar',
        barMaxWidth: 14,
        data: shown.map(({ value }) => ({
          value,
          itemStyle: { borderRadius: value < 0 ? [3, 0, 0, 3] : [0, 3, 3, 0] },
          label: { position: value < 0 ? ('left' as const) : ('right' as const) },
        })),
        label: {
          show: true,
          color: t.secondary,
          fontSize: 11,
          formatter: ({ dataIndex: i }) => formatNumber(shown[i].value),
        },
      },
    ],
  }
  return { option, height: 80 + shown.length * 23 }
}

/** One word per line when there are many axes: names would otherwise overlap. */
const wrap = (name: string) => (name.length > 9 ? name.replaceAll(' ', '\n') : name)

type Dimension = { name: string; min?: number; max?: number; log?: boolean }

/** One vertical axis per column, one line per row. */
export function drawParallel(
  dimensions: Dimension[],
  rows: { name: string; values: (number | null)[] }[],
  t: Theme,
): Drawing {
  const few = rows.length <= 8
  const option: EChartsOption = {
    ...base(t),
    legend: { ...base(t).legend, show: few },
    tooltip: tooltip(t, ({ seriesIndex: s }) => rows[s].name),
    parallel: { left: 50, right: 70, top: 40 + (few ? 24 : 0) + 14 * Math.max(...dimensions.map((d) => wrap(d.name).split('\n').length)), bottom: 24 },
    parallelAxis: dimensions.map((d, dim) => ({
      dim,
      type: d.log ? 'log' : 'value',
      name: wrap(d.name),
      min: d.min,
      max: d.max,
      scale: true,
      nameTextStyle: { color: t.text, lineHeight: 14 },
      nameTruncate: { maxWidth: 400 },
      axisLine: { lineStyle: { color: t.secondary } },
      axisTick: { show: false },
      axisLabel: {
        show: d.min == null || dim === 0, // a shared scale is written once
        color: t.secondary,
        showMinLabel: d.min == null,
        showMaxLabel: d.min == null,
        formatter: (v: string | number) => formatNumber(Number(v)),
      },
      splitLine: { show: false },
    })),
    series: rows.map((r) => ({
      type: 'parallel',
      name: r.name,
      lineStyle: few ? { width: 2, opacity: 0.9 } : { width: 1, opacity: 0.35, color: t.series[0] },
      emphasis: { lineStyle: { width: 3, opacity: 1 } },
      data: [r.values.map((v) => v ?? '-')],
    })) as EChartsOption['series'],
  }
  return { option, height: 420 }
}

type Matrix = ResultOf<'matrix'>['data']

/** Same reading as the heatmap, with areas: easier to compare, and readable without colour. */
export function drawBubble({ rows, columns, values }: Matrix, options: Options, t: Theme): Drawing {
  const centre = options.midpoint ?? 0
  const cells = values.flatMap((row, y) =>
    row.flatMap((v, x) => (v == null || v === centre ? [] : [{ x, y, v }])),
  )
  const largest = Math.max(...cells.map((c) => Math.abs(c.v - centre)), 1e-12)
  const parts = [
    { name: centre ? `Plus de ${formatNumber(centre)}` : 'Positif', cells: cells.filter((c) => c.v > centre) },
    { name: centre ? `Moins de ${formatNumber(centre)}` : 'Négatif', cells: cells.filter((c) => c.v < centre) },
  ]
  const { labels, gap } = columnLabels(columns)
  const both = parts.every((p) => p.cells.length > 0)
  const option: EChartsOption = {
    ...base(t),
    legend: { ...base(t).legend, show: both },
    grid: { left: 8, right: 16, top: both ? 36 : 12, bottom: 40, containLabel: true },
    tooltip: tooltip(t, ({ seriesIndex: s, dataIndex: i }) => {
      const c = parts[s].cells[i]
      return `${rows[c.y]} · ${columns[c.x]} : ${formatNumber(c.v, options.unit)}`
    }),
    xAxis: {
      type: 'category',
      data: columns,
      ...axis(t, options.x_label),
      nameGap: gap,
      axisLabel: { color: t.secondary, ...labels },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    },
    yAxis: { ...names(t, rows), splitLine: { show: true, lineStyle: { color: t.grid } } },
    series: parts.map((p, i) => ({
      type: 'scatter',
      name: p.name,
      // As in the heatmap: red above, blue below.
      itemStyle: { color: both ? t.diverging[i ? 1 : 3] : t.series[0], opacity: 0.9 },
      data: p.cells.map((c) => ({
        value: [c.x, c.y],
        symbolSize: 3 + 19 * Math.sqrt(Math.abs(c.v - centre) / largest),
      })),
    })),
  }
  return { option, height: 80 + gap + Math.max(rows.length, 4) * 24 }
}

type Table = ResultOf<'table'>['data']

const spread = (values: number[]) => ({
  // Values spanning more than three powers of ten, such as p-values, need a log axis.
  log: Math.min(...values) > 0 && Math.max(...values) / Math.min(...values) > 1000,
})

const column = (data: Table, i: number) => data.rows.map((r) => r[i] as number | null)
const known = (values: (number | null)[]) => values.filter((v) => v != null)

export function tableParallel(data: Table, t: Theme): Drawing | null {
  const numeric = numericColumns(data)
  if (numeric.length < 3) return null
  const words = data.columns.map((_, i) => i).filter((i) => !numeric.includes(i))
  return drawParallel(
    numeric.map((i) => ({ name: data.columns[i], ...spread(known(column(data, i))) })),
    data.rows.map((r) => ({
      name: words.map((i) => r[i]).join(' · '),
      values: numeric.map((i) => r[i] as number | null),
    })),
    t,
  )
}

/** Every pair of the first four numeric columns, as small scatter plots. */
export function drawPairs(data: Table, t: Theme): Drawing | null {
  const numeric = numericColumns(data).slice(0, 4)
  if (numeric.length < 2 || data.rows.length < 5) return null
  const pairs = numeric.flatMap((a, i) => numeric.slice(i + 1).map((b) => [a, b]))
  const across = Math.min(pairs.length, 3)
  const down = Math.ceil(pairs.length / across)
  const cell = 280
  const place = (i: number) => ({
    left: `${((i % across) * 100) / across + 0.5}%`,
    width: `${100 / across - 3}%`,
    top: 34 + Math.floor(i / across) * cell,
    height: cell - 76,
    containLabel: true,
  })
  const scale = (i: number) => ({
    type: spread(known(column(data, i))).log ? ('log' as const) : ('value' as const),
    scale: true,
  })
  const option: EChartsOption = {
    ...base(t),
    legend: { show: false },
    tooltip: tooltip(t, ({ seriesIndex: s, dataIndex: i }) =>
      pairs[s].map((c) => `${data.columns[c]} : ${formatNumber(data.rows[i][c] as number)}`).join(' · '),
    ),
    grid: pairs.map((_, i) => place(i)),
    xAxis: pairs.map(([a], i) => ({
      gridIndex: i,
      ...scale(a),
      ...axis(t, data.columns[a]),
      axisLabel: { ...axis(t).axisLabel, hideOverlap: true },
    })) as EChartsOption['xAxis'],
    yAxis: pairs.map(([, b], i) => ({
      gridIndex: i,
      ...scale(b),
      ...axis(t, data.columns[b], true),
    })) as EChartsOption['yAxis'],
    series: pairs.map(([a, b], i) => ({
      type: 'scatter',
      xAxisIndex: i,
      yAxisIndex: i,
      symbolSize: 8,
      itemStyle: { color: t.series[0], opacity: 0.5 },
      data: data.rows.map((r) => [r[a] ?? '-', r[b] ?? '-']) as (number | string)[][],
    })),
  }
  return { option, height: 20 + down * cell }
}

type Network = ResultOf<'network'>['data']

export function drawChord({ nodes, links }: Network, t: Theme): Drawing {
  const groups = [...new Set(nodes.map((n) => n.group))]
  const option: EChartsOption = {
    ...base(t),
    legend: { show: false },
    tooltip: { ...(base(t).tooltip as object) },
    series: [
      {
        type: 'chord',
        radius: ['66%', '72%'],
        center: ['50%', '50%'],
        padAngle: 2,
        label: { show: true, color: t.text, fontSize: 14 },
        lineStyle: { opacity: 0.3, color: 'source' },
        data: nodes.map((n) => ({
          name: n.id,
          itemStyle: { color: t.series[groups.indexOf(n.group) % t.series.length] },
        })),
        links: links.map((l) => ({ source: l.source, target: l.target, value: l.weight })),
      },
    ],
  }
  return { option, height: 520 }
}
