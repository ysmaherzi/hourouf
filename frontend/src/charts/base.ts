import type { EChartsOption } from 'echarts'
import { formatNumber } from '@/lib/format'
import type { Theme } from './palette'

export type { EChartsOption }

/** What is needed to draw a chart, on the site or in an image: no DOM, no React. */
export type Drawing = { option: EChartsOption; height?: number }

/** Every label of a category axis, slanted when they would not fit side by side. */
export function columnLabels(columns: string[]) {
  const longest = Math.max(...columns.map((c) => c.length))
  if (columns.length > 40) return { labels: {}, gap: 30 }
  const slanted = longest * 7 > 900 / columns.length
  return {
    labels: { interval: 0, rotate: slanted ? 40 : 0 },
    gap: slanted ? 16 + longest * 3.6 : 30,
  }
}

/** Shared settings: discreet axes, text always in text colours. */
export function base(t: Theme): EChartsOption {
  return {
    color: t.series,
    textStyle: { fontFamily: 'Geist Variable, sans-serif', color: t.text },
    animationDuration: 300,
    legend: {
      top: 0,
      left: 0,
      icon: 'circle',
      itemHeight: 9,
      itemWidth: 9,
      itemGap: 16,
      textStyle: { color: t.text },
    },
    tooltip: {
      confine: true,
      backgroundColor: t.surface,
      borderColor: t.grid,
      textStyle: { color: t.text, fontSize: 13 },
    },
  }
}

export function axis(t: Theme, name?: string | null, vertical = false) {
  return {
    name: name ?? undefined,
    nameLocation: (vertical ? 'end' : 'middle') as 'end' | 'middle',
    nameGap: vertical ? 12 : 30,
    nameTextStyle: { color: t.secondary, align: (vertical ? 'left' : 'center') as 'left' | 'center' },
    axisLine: { onZero: false, lineStyle: { color: t.grid } },
    axisTick: { show: false },
    axisLabel: {
      color: t.secondary,
      formatter: (v: string | number) => (typeof v === 'number' ? formatNumber(v) : v),
    },
    splitLine: { lineStyle: { color: t.grid } },
  }
}
