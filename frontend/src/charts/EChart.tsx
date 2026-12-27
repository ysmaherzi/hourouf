import {
  BarChart,
  CustomChart,
  GraphChart,
  HeatmapChart,
  LineChart,
  RadarChart,
  ScatterChart,
} from 'echarts/charts'
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  RadarComponent,
  TooltipComponent,
  VisualMapComponent,
} from 'echarts/components'
import * as echarts from 'echarts/core'
import type { EChartsOption } from 'echarts'
import { SVGRenderer } from 'echarts/renderers'
import { useEffect, useRef } from 'react'
import { formatNumber } from '@/lib/format'
import type { Theme } from './theme'

// SVG rather than canvas: Arabic stays sharp and text selectable at any scale.
echarts.use([
  BarChart,
  CustomChart,
  GraphChart,
  HeatmapChart,
  LineChart,
  RadarChart,
  ScatterChart,
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  RadarComponent,
  TooltipComponent,
  VisualMapComponent,
  SVGRenderer,
])

export type { EChartsOption }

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

type Props = { option: EChartsOption; height?: number; title: string }

export function EChart({ option, height = 340, title }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const chart = useRef<echarts.ECharts>(null)

  useEffect(() => {
    const c = echarts.init(box.current!, null, { renderer: 'svg' })
    chart.current = c
    const size = new ResizeObserver(() => c.resize())
    size.observe(box.current!)
    return () => {
      size.disconnect()
      c.dispose()
    }
  }, [])

  useEffect(() => {
    chart.current?.setOption(option, { notMerge: true })
  }, [option])

  return <div ref={box} role="img" aria-label={title} style={{ height }} />
}
