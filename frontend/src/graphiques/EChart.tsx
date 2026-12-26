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
import { nombre } from '@/lib/format'
import type { Theme } from './theme'

// SVG plutôt que canvas : l'arabe reste net et le texte sélectionnable à toute échelle.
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

/** Réglages communs : axes discrets, texte toujours dans les couleurs de texte. */
export function commun(t: Theme): EChartsOption {
  return {
    color: t.series,
    textStyle: { fontFamily: 'Geist Variable, sans-serif', color: t.texte },
    animationDuration: 300,
    legend: { top: 0, left: 0, icon: 'circle', itemHeight: 9, itemWidth: 9, itemGap: 16, textStyle: { color: t.texte } },
    tooltip: {
      confine: true,
      backgroundColor: t.surface,
      borderColor: t.grille,
      textStyle: { color: t.texte, fontSize: 13 },
    },
  }
}

export function axe(t: Theme, nom?: string | null, vertical = false) {
  return {
    name: nom ?? undefined,
    nameLocation: (vertical ? 'end' : 'middle') as 'end' | 'middle',
    nameGap: vertical ? 12 : 30,
    nameTextStyle: { color: t.secondaire, align: (vertical ? 'left' : 'center') as 'left' | 'center' },
    axisLine: { onZero: false, lineStyle: { color: t.grille } },
    axisTick: { show: false },
    axisLabel: { color: t.secondaire, formatter: (v: string | number) => (typeof v === 'number' ? nombre(v) : v) },
    splitLine: { lineStyle: { color: t.grille } },
  }
}

type Props = { option: EChartsOption; hauteur?: number; titre: string }

export function EChart({ option, hauteur = 340, titre }: Props) {
  const boite = useRef<HTMLDivElement>(null)
  const graphe = useRef<echarts.ECharts>(null)

  useEffect(() => {
    const g = echarts.init(boite.current!, null, { renderer: 'svg' })
    graphe.current = g
    const taille = new ResizeObserver(() => g.resize())
    taille.observe(boite.current!)
    return () => {
      taille.disconnect()
      g.dispose()
    }
  }, [])

  useEffect(() => {
    graphe.current?.setOption(option, { notMerge: true })
  }, [option])

  return <div ref={boite} role="img" aria-label={titre} style={{ height: hauteur }} />
}
