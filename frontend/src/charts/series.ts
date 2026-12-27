import type { Options, ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { axis, base, type Drawing, type EChartsOption } from './base'
import type { Theme } from './palette'

type Props = { data: ResultOf<'series'>['data']; options: Options; title: string }

const axisTitle = ({ y_label, unit }: Options) =>
  y_label && unit ? `${y_label} (${unit})` : (y_label ?? unit)

function cartesian(p: Props, t: Theme): EChartsOption {
  const several = p.data.series.length > 1
  const zoom = p.data.x.length > 40
  return {
    ...base(t),
    legend: { ...base(t).legend, show: several },
    grid: { left: 8, right: 16, top: several ? 62 : 36, bottom: zoom ? 62 : 32, containLabel: true },
    xAxis: {
      type: 'category',
      data: p.data.x.map(String),
      ...axis(t, p.options.x_label),
      splitLine: { show: false },
    },
    yAxis: { type: 'value', ...axis(t, axisTitle(p.options), true) },
    dataZoom: zoom
      ? [{ type: 'inside', zoomOnMouseWheel: 'ctrl' }, { type: 'slider', height: 18, bottom: 6 }]
      : [],
  }
}

/** Tooltip that skips the series without a value at that position. */
function tooltip(p: Props, t: Theme): EChartsOption['tooltip'] {
  return {
    ...(base(t).tooltip as object),
    trigger: 'axis',
    axisPointer: { type: 'line', lineStyle: { color: t.secondary } },
    formatter: (raw: unknown) => {
      const items = raw as { marker: string; seriesIndex: number; dataIndex: number }[]
      const box = document.createElement('div')
      const i = items[0]?.dataIndex ?? 0
      const heading = document.createElement('strong')
      heading.textContent = [p.options.x_label, p.data.x[i]].filter((v) => v != null).join(' ')
      box.append(heading)
      for (const item of items) {
        const series = p.data.series[item.seriesIndex]
        if (series.y[i] == null) continue
        const line = document.createElement('div')
        line.innerHTML = item.marker
        line.append(`${series.name} : ${formatNumber(series.y[i], p.options.unit)}`)
        box.append(line)
      }
      return box
    },
  }
}

export function drawBars(p: Props, t: Theme): Drawing {
  const option: EChartsOption = {
    ...cartesian(p, t),
    tooltip: tooltip(p, t),
    series: p.data.series.map((s) => ({
      type: 'bar',
      name: s.name,
      data: s.y.map((v) => v ?? '-'),
      stack: p.options.stacked ? 'total' : undefined,
      barMaxWidth: 24,
      barCategoryGap: '25%',
      itemStyle: { borderRadius: p.options.stacked ? 0 : [3, 3, 0, 0] },
    })),
  }
  return { option }
}

function lines(p: Props, t: Theme, extra: object): Drawing {
  const option: EChartsOption = {
    ...cartesian(p, t),
    tooltip: tooltip(p, t),
    series: p.data.series.map((s) => ({
      type: 'line',
      name: s.name,
      data: s.y.map((v) => v ?? '-'),
      lineStyle: { width: 2 },
      symbol: 'circle',
      symbolSize: 8,
      // A lone value between two gaps has no line: its point stays visible.
      showSymbol: p.data.x.length <= 40 || s.y.includes(null),
      ...extra,
    })),
  }
  return { option }
}

export const drawLine = (p: Props, t: Theme) => lines(p, t, {})
export const drawArea = (p: Props, t: Theme) => lines(p, t, { areaStyle: { opacity: 0.15 } })
export const drawStep = (p: Props, t: Theme) => lines(p, t, { step: 'middle', showSymbol: false })

export function drawRadar(p: Props, t: Theme): Drawing {
  const values = p.data.series.flatMap((s) => s.y).filter((v) => v != null)
  const max = Math.max(...values, 0) || 1
  const min = Math.min(...values, 0)
  const option: EChartsOption = {
    ...base(t),
    legend: { ...base(t).legend, show: p.data.series.length > 1 },
    tooltip: {
      ...(base(t).tooltip as object),
      valueFormatter: (v: unknown) =>
        typeof v === 'number' ? formatNumber(v, p.options.unit) : '–',
    },
    radar: {
      center: ['50%', '55%'],
      radius: '68%',
      indicator: p.data.x.map((x) => ({ name: String(x), min, max })),
      axisName: { color: t.secondary },
      splitArea: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
      axisLine: { lineStyle: { color: t.grid } },
    },
    series: [
      {
        type: 'radar',
        data: p.data.series.map((s) => ({
          name: s.name,
          value: s.y.map((v) => v ?? '-') as number[],
        })),
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.1 },
      },
    ],
  }
  return { option, height: 420 }
}
