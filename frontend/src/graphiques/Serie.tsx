import type { Options, ResultatDe } from '@/api/client'
import { nombre } from '@/lib/format'
import { axe, commun, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Donnees = ResultatDe<'serie'>['donnees']
type Props = { donnees: Donnees; options: Options; titre: string }

const titreAxe = ({ axe_y, unite }: Options) =>
  axe_y && unite ? `${axe_y} (${unite})` : (axe_y ?? unite)

function cartesien(p: Props, t: ReturnType<typeof useTheme>): EChartsOption {
  const plusieurs = p.donnees.series.length > 1
  const zoom = p.donnees.x.length > 40
  return {
    ...commun(t),
    legend: { ...commun(t).legend, show: plusieurs },
    grid: { left: 8, right: 16, top: plusieurs ? 62 : 36, bottom: zoom ? 62 : 32, containLabel: true },
    xAxis: {
      type: 'category',
      data: p.donnees.x.map(String),
      ...axe(t, p.options.axe_x),
      splitLine: { show: false },
    },
    yAxis: { type: 'value', ...axe(t, titreAxe(p.options), true) },
    dataZoom: zoom
      ? [{ type: 'inside', zoomOnMouseWheel: 'ctrl' }, { type: 'slider', height: 18, bottom: 6 }]
      : [],
  }
}

const formater = (unite?: string | null) => (v: unknown) =>
  typeof v === 'number' ? nombre(v, unite) : '–'

/** Bulle qui ignore les séries sans valeur à cet endroit. */
function bulle(p: Props, t: ReturnType<typeof useTheme>): EChartsOption['tooltip'] {
  return {
    ...(commun(t).tooltip as object),
    trigger: 'axis',
    axisPointer: { type: 'line', lineStyle: { color: t.secondaire } },
    formatter: (brut: unknown) => {
      const lignes = brut as { marker: string; seriesIndex: number; dataIndex: number }[]
      const boite = document.createElement('div')
      const i = lignes[0]?.dataIndex ?? 0
      const tete = document.createElement('strong')
      tete.textContent = [p.options.axe_x, p.donnees.x[i]].filter((v) => v != null).join(' ')
      boite.append(tete)
      for (const l of lignes) {
        const serie = p.donnees.series[l.seriesIndex]
        if (serie.y[i] == null) continue
        const ligne = document.createElement('div')
        ligne.innerHTML = l.marker
        ligne.append(`${serie.nom} : ${nombre(serie.y[i], p.options.unite)}`)
        boite.append(ligne)
      }
      return boite
    },
  }
}

export function Barres(p: Props) {
  const t = useTheme()
  const option: EChartsOption = {
    ...cartesien(p, t),
    tooltip: bulle(p, t),
    series: p.donnees.series.map((s) => ({
      type: 'bar',
      name: s.nom,
      data: s.y.map((v) => v ?? '-'),
      stack: p.options.empile ? 'total' : undefined,
      barMaxWidth: 24,
      barCategoryGap: '25%',
      itemStyle: { borderRadius: p.options.empile ? 0 : [3, 3, 0, 0] },
    })),
  }
  return <EChart option={option} titre={p.titre} />
}

export function Courbe(p: Props) {
  const t = useTheme()
  const option: EChartsOption = {
    ...cartesien(p, t),
    tooltip: bulle(p, t),
    series: p.donnees.series.map((s) => ({
      type: 'line',
      name: s.nom,
      data: s.y.map((v) => v ?? '-'),
      lineStyle: { width: 2 },
      symbol: 'circle',
      symbolSize: 8,
      // Une valeur isolée entre deux absences n'a pas de trait : son point reste visible.
      showSymbol: p.donnees.x.length <= 40 || s.y.includes(null),
    })),
  }
  return <EChart option={option} titre={p.titre} />
}

export function Radar(p: Props) {
  const t = useTheme()
  const valeurs = p.donnees.series.flatMap((s) => s.y).filter((v) => v != null)
  const max = Math.max(...valeurs, 0) || 1
  const min = Math.min(...valeurs, 0)
  const option: EChartsOption = {
    ...commun(t),
    legend: { ...commun(t).legend, show: p.donnees.series.length > 1 },
    tooltip: { ...(commun(t).tooltip as object), valueFormatter: formater(p.options.unite) },
    radar: {
      center: ['50%', '55%'],
      radius: '68%',
      indicator: p.donnees.x.map((x) => ({ name: String(x), min, max })),
      axisName: { color: t.secondaire },
      splitArea: { show: false },
      splitLine: { lineStyle: { color: t.grille } },
      axisLine: { lineStyle: { color: t.grille } },
    },
    series: [
      {
        type: 'radar',
        data: p.donnees.series.map((s) => ({
          name: s.nom,
          value: s.y.map((v) => v ?? '-') as number[],
        })),
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.1 },
      },
    ],
  }
  return <EChart option={option} titre={p.titre} hauteur={420} />
}
