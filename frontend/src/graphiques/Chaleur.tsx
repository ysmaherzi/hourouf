import type { Options, ResultatDe } from '@/api/client'
import { nombre } from '@/lib/format'
import { axe, commun, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Props = { donnees: ResultatDe<'matrice'>['donnees']; options: Options; titre: string }

export function Chaleur({ donnees, options, titre }: Props) {
  const t = useTheme()
  const { lignes, colonnes, valeurs } = donnees
  const presentes = valeurs.flat().filter((v) => v != null)
  let [min, max] = [Math.min(...presentes), Math.max(...presentes)]
  const milieu = options.milieu
  if (milieu != null) {
    // Même étendue des deux côtés, pour que le gris tombe sur la valeur neutre.
    const ecart = Math.max(max - milieu, milieu - min)
    ;[min, max] = [milieu - ecart, milieu + ecart]
  }
  const option: EChartsOption = {
    ...commun(t),
    grid: { left: 8, right: 16, top: 30, bottom: 74, containLabel: true },
    tooltip: {
      ...(commun(t).tooltip as object),
      formatter: (p: unknown) => {
        const [x, y, v] = (p as { value: [number, number, number] }).value
        const boite = document.createElement('div')
        boite.append(
          `${options.axe_y ?? ''} ${lignes[y]} · ${options.axe_x ?? ''} ${colonnes[x]} : ${nombre(v, options.unite)}`,
        )
        return boite
      },
    },
    xAxis: { type: 'category', data: colonnes, ...axe(t, options.axe_x), splitLine: { show: false } },
    yAxis: {
      type: 'category',
      data: lignes,
      inverse: true,
      ...axe(t),
      axisLabel: { color: t.texte, fontSize: 15 },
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
      textStyle: { color: t.secondaire },
      formatter: (v) => nombre(Number(v), options.unite),
      inRange: { color: milieu == null ? t.sequence : t.divergence },
    },
    series: [
      {
        type: 'heatmap',
        data: valeurs.flatMap((ligne, y) =>
          ligne.flatMap((v, x) => (v == null ? [] : [[x, y, v]])),
        ),
        itemStyle: { borderColor: t.surface, borderWidth: 1 },
      },
    ],
  }
  return <EChart option={option} titre={titre} hauteur={130 + Math.max(lignes.length, 4) * 26} />
}
