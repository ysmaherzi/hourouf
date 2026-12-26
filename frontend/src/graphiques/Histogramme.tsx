import type { Options, ResultatDe } from '@/api/client'
import { nombre } from '@/lib/format'
import { axe, commun, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Props = { donnees: ResultatDe<'distribution'>['donnees']; options: Options; titre: string }

export function Histogramme({ donnees, options, titre }: Props) {
  const t = useTheme()
  const { bornes, effectifs, observe } = donnees
  const visibles = observe == null ? bornes : [...bornes, observe]
  const [min, max] = [Math.min(...visibles), Math.max(...visibles)]
  const marge = (max - min || 1) * 0.03
  const option: EChartsOption = {
    ...commun(t),
    grid: { left: 8, right: 16, top: 48, bottom: 32, containLabel: true },
    tooltip: {
      ...(commun(t).tooltip as object),
      formatter: (p: unknown) => {
        const { dataIndex: i } = p as { dataIndex: number }
        return `De ${nombre(bornes[i])} à ${nombre(bornes[i + 1])} : <strong>${nombre(effectifs[i])}</strong>`
      },
    },
    xAxis: {
      type: 'value',
      min: min - marge,
      max: max + marge,
      ...axe(t, options.axe_x),
      axisLabel: { color: t.secondaire, showMinLabel: false, showMaxLabel: false, formatter: (v: number) => nombre(v) },
      splitLine: { show: false },
    },
    yAxis: { type: 'value', ...axe(t, options.axe_y, true) },
    series: [
      {
        type: 'custom',
        data: effectifs.map((n, i) => [bornes[i], bornes[i + 1], n]),
        encode: { x: [0, 1], y: 2 },
        itemStyle: { color: t.series[0] },
        renderItem: (_, api) => {
          const [gauche, haut] = api.coord([api.value(0), api.value(2)])
          const [droite, bas] = api.coord([api.value(1), 0])
          return {
            type: 'rect',
            shape: { x: gauche + 0.5, y: haut, width: Math.max(droite - gauche - 1, 1), height: bas - haut },
            style: { fill: api.visual('color') },
          }
        },
      },
      {
        type: 'line',
        data: [],
        markLine:
          observe == null
            ? undefined
            : {
                symbol: 'none',
                silent: true,
                lineStyle: { color: t.secondaire, width: 1.5, type: [6, 4] },
                label: { color: t.texte, formatter: `Observé : ${nombre(observe)}` },
                data: [{ xAxis: observe }],
              },
      },
    ],
  }
  return <EChart option={option} titre={titre} />
}
