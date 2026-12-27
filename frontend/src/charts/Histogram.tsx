import type { Options, ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { axis, base, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Props = { data: ResultOf<'distribution'>['data']; options: Options; title: string }

export function Histogram({ data, options, title }: Props) {
  const t = useTheme()
  const { edges, counts, observed } = data
  const visible = observed == null ? edges : [...edges, observed]
  const [min, max] = [Math.min(...visible), Math.max(...visible)]
  const margin = (max - min || 1) * 0.03
  const option: EChartsOption = {
    ...base(t),
    grid: { left: 8, right: 16, top: 48, bottom: 32, containLabel: true },
    tooltip: {
      ...(base(t).tooltip as object),
      formatter: (p: unknown) => {
        const { dataIndex: i } = p as { dataIndex: number }
        return `From ${formatNumber(edges[i])} to ${formatNumber(edges[i + 1])}: <strong>${formatNumber(counts[i])}</strong>`
      },
    },
    xAxis: {
      type: 'value',
      min: min - margin,
      max: max + margin,
      ...axis(t, options.x_label),
      axisLabel: {
        color: t.secondary,
        showMinLabel: false,
        showMaxLabel: false,
        formatter: (v: number) => formatNumber(v),
      },
      splitLine: { show: false },
    },
    yAxis: { type: 'value', ...axis(t, options.y_label, true) },
    series: [
      {
        type: 'custom',
        data: counts.map((n, i) => [edges[i], edges[i + 1], n]),
        encode: { x: [0, 1], y: 2 },
        itemStyle: { color: t.series[0] },
        renderItem: (_, api) => {
          const [left, top] = api.coord([api.value(0), api.value(2)])
          const [right, bottom] = api.coord([api.value(1), 0])
          return {
            type: 'rect',
            shape: {
              x: left + 0.5,
              y: top,
              width: Math.max(right - left - 1, 1),
              height: bottom - top,
            },
            style: { fill: api.visual('color') },
          }
        },
      },
      {
        type: 'line',
        data: [],
        markLine:
          observed == null
            ? undefined
            : {
                symbol: 'none',
                silent: true,
                lineStyle: { color: t.secondary, width: 1.5, type: [6, 4] },
                label: { color: t.text, formatter: `Observed: ${formatNumber(observed)}` },
                data: [{ xAxis: observed }],
              },
      },
    ],
  }
  return <EChart option={option} title={title} />
}
