import type { Options, ResultatDe } from '@/api/client'
import { nombre } from '@/lib/format'
import { axe, commun, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Props = { donnees: ResultatDe<'points'>['donnees']; options: Options; titre: string }

// La forme double la couleur : le groupe reste lisible sans elle.
const FORMES = ['circle', 'diamond', 'triangle', 'rect']

export function Nuage({ donnees, options, titre }: Props) {
  const t = useTheme()
  const groupes = [...new Set(donnees.points.map((p) => p.groupe))]
  const option: EChartsOption = {
    ...commun(t),
    legend: { ...commun(t).legend, icon: undefined, show: groupes.length > 1 },
    grid: { left: 8, right: 24, top: groupes.length > 1 ? 62 : 36, bottom: 32, containLabel: true },
    tooltip: {
      ...(commun(t).tooltip as object),
      formatter: (brut: unknown) => {
        const { value } = brut as { value: [number, number, string] }
        const boite = document.createElement('div')
        const tete = document.createElement('strong')
        tete.textContent = value[2]
        boite.append(tete)
        for (const [nom, v] of [
          [options.axe_x ?? 'x', value[0]],
          [options.axe_y ?? 'y', value[1]],
        ] as const) {
          const ligne = document.createElement('div')
          ligne.textContent = `${nom} : ${nombre(v)}`
          boite.append(ligne)
        }
        return boite
      },
    },
    xAxis: { type: 'value', scale: true, ...axe(t, options.axe_x) },
    yAxis: { type: 'value', scale: true, ...axe(t, options.axe_y, true) },
    dataZoom: [
      { type: 'inside', xAxisIndex: 0, zoomOnMouseWheel: 'ctrl' },
      { type: 'inside', yAxisIndex: 0, zoomOnMouseWheel: 'ctrl' },
    ],
    series: groupes.map((g, i) => ({
      type: 'scatter',
      name: g || titre,
      z: 2 + groupes.length - i, // le premier groupe reste visible au-dessus
      symbol: FORMES[i % FORMES.length],
      symbolSize: 10,
      itemStyle: { borderColor: t.surface, borderWidth: 1 },
      data: donnees.points.filter((p) => p.groupe === g).map((p) => [p.x, p.y, p.etiquette]),
    })),
  }
  return <EChart option={option} titre={titre} hauteur={400} />
}
