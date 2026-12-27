import type { Options, ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { axis, base, columnLabels, type Drawing, type EChartsOption } from './base'
import type { Theme } from './palette'

type Props = { data: ResultOf<'matrix'>['data']; options: Options; title: string; counts?: boolean }

export function drawHeatmap({ data, options, counts = false }: Props, t: Theme): Drawing {
  const { rows, columns, values } = data
  const present = values.flat().filter((v) => v != null)
  let [min, max] = [Math.min(...present), Math.max(...present)]
  const midpoint = options.midpoint
  if (midpoint != null) {
    // Same extent on both sides, so that grey falls on the neutral value.
    const extent = Math.max(max - midpoint, midpoint - min)
    ;[min, max] = [midpoint - extent, midpoint + extent]
  }
  const { labels, gap } = columnLabels(columns)
  const option: EChartsOption = {
    ...base(t),
    grid: { left: 8, right: 16, top: 30, bottom: 74, containLabel: true },
    tooltip: {
      ...(base(t).tooltip as object),
      formatter: (p: unknown) => {
        const [x, y, v] = (p as { value: [number, number, number] }).value
        const box = document.createElement('div')
        box.append(
          `${options.y_label ?? ''} ${rows[y]} · ${options.x_label ?? ''} ${columns[x]} : ${formatNumber(v, options.unit)}${counts ? ' point(s)' : ''}`,
        )
        return box
      },
    },
    xAxis: {
      type: 'category',
      data: columns,
      ...axis(t, options.x_label),
      nameGap: gap,
      axisLabel: { color: t.secondary, ...labels },
      splitLine: { show: false },
    },
    yAxis: {
      type: 'category',
      data: rows,
      inverse: true,
      ...axis(t, counts ? options.y_label : null, true),
      nameLocation: 'start', // at the top: the axis is inverted
      axisLabel: { color: t.text, fontSize: rows.some((r) => r.length > 3) ? 12 : 15 },
      splitLine: { show: false },
    },
    visualMap: {
      min,
      max,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: 0,
      itemHeight: 160,
      itemWidth: 12,
      textStyle: { color: t.secondary },
      formatter: (v) => formatNumber(Number(v), options.unit),
      inRange: { color: midpoint == null ? t.sequential : t.diverging },
    },
    series: [
      {
        type: 'heatmap',
        data: values.flatMap((row, y) => row.flatMap((v, x) => (v == null ? [] : [[x, y, v]]))),
        itemStyle: { borderColor: t.surface, borderWidth: 1 },
      },
    ],
  }
  return { option, height: 100 + gap + Math.max(rows.length, 4) * 26 }
}
