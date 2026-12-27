import type { Options, ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { axis, base, type Drawing, type EChartsOption } from './base'
import type { Theme } from './palette'

type Props = { data: ResultOf<'points'>['data']; options: Options; title: string }

// Shape doubles colour: the group stays readable without it.
const SHAPES = ['circle', 'diamond', 'triangle', 'rect', 'roundRect', 'arrow', 'pin', 'emptyCircle']

export function drawScatter({ data, options, title }: Props, t: Theme): Drawing {
  const groups = [...new Set(data.points.map((p) => p.group))]
  const option: EChartsOption = {
    ...base(t),
    legend: { ...base(t).legend, icon: undefined, show: groups.length > 1 },
    grid: { left: 8, right: 24, top: groups.length > 1 ? 62 : 36, bottom: 32, containLabel: true },
    tooltip: {
      ...(base(t).tooltip as object),
      formatter: (raw: unknown) => {
        const { value } = raw as { value: [number, number, string] }
        const box = document.createElement('div')
        const heading = document.createElement('strong')
        heading.textContent = value[2]
        box.append(heading)
        for (const [name, v] of [
          [options.x_label ?? 'x', value[0]],
          [options.y_label ?? 'y', value[1]],
        ] as const) {
          const line = document.createElement('div')
          line.textContent = `${name} : ${formatNumber(v)}`
          box.append(line)
        }
        return box
      },
    },
    xAxis: { type: 'value', scale: true, ...axis(t, options.x_label) },
    yAxis: { type: 'value', scale: true, ...axis(t, options.y_label, true) },
    dataZoom: [
      { type: 'inside', xAxisIndex: 0, zoomOnMouseWheel: 'ctrl' },
      { type: 'inside', yAxisIndex: 0, zoomOnMouseWheel: 'ctrl' },
    ],
    series: groups.map((g, i) => ({
      type: 'scatter',
      name: g || title,
      z: 2 + groups.length - i, // the first group stays visible on top
      symbol: SHAPES[i % SHAPES.length],
      symbolSize: 10,
      itemStyle: { borderColor: t.surface, borderWidth: 1 },
      // Names are written where there is room; the tooltip gives the others.
      label: {
        show: data.points.length <= 130,
        position: 'right',
        color: t.secondary,
        fontSize: 12,
        formatter: (q: { value: unknown }) => (q.value as [number, number, string])[2],
      },
      labelLayout: { hideOverlap: true },
      data: data.points.filter((p) => p.group === g).map((p) => [p.x, p.y, p.label]),
    })),
  }
  return { option, height: 400 }
}
