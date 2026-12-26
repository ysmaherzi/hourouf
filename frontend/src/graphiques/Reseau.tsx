import type { Options, ResultatDe } from '@/api/client'
import { nombre } from '@/lib/format'
import { commun, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Props = { donnees: ResultatDe<'reseau'>['donnees']; options: Options; titre: string }

export function Reseau({ donnees, titre }: Props) {
  const t = useTheme()
  const { noeuds, liens } = donnees
  const maxNoeud = Math.max(...noeuds.map((n) => n.poids), 1)
  const maxLien = Math.max(...liens.map((l) => l.poids), 1)
  const groupes = [...new Set(noeuds.map((n) => n.groupe))]
  const option: EChartsOption = {
    ...commun(t),
    legend: { ...commun(t).legend, show: groupes.length > 1 },
    tooltip: {
      ...(commun(t).tooltip as object),
      formatter: (brut: unknown) => {
        const { dataType, dataIndex: i } = brut as { dataType: string; dataIndex: number }
        const boite = document.createElement('div')
        boite.textContent =
          dataType === 'edge'
            ? `${liens[i].source} – ${liens[i].cible} : ${nombre(liens[i].poids)}`
            : `${noeuds[i].id} : ${nombre(noeuds[i].poids)}`
        return boite
      },
    },
    series: [
      {
        type: 'graph',
        // En cercle, l'image est toujours la même ; au-delà, les liens se liraient mal.
        layout: noeuds.length <= 30 ? 'circular' : 'force',
        force: { repulsion: 160 },
        top: 50,
        bottom: 50,
        roam: noeuds.length > 30,
        categories: groupes.map((g) => ({ name: g })),
        label: { show: true, color: '#ffffff', fontSize: 16 },
        lineStyle: { color: t.secondaire, opacity: 0.45, curveness: 0.12 },
        emphasis: { focus: 'adjacency' },
        data: noeuds.map((n) => ({
          id: n.id,
          name: n.id,
          value: n.poids,
          category: groupes.indexOf(n.groupe),
          symbolSize: 26 + 26 * Math.sqrt(n.poids / maxNoeud),
          itemStyle: groupes.length > 1 ? undefined : { color: '#2370cd' },
        })),
        links: liens.map((l) => ({
          source: l.source,
          target: l.cible,
          value: l.poids,
          lineStyle: { width: 1 + 5 * (l.poids / maxLien) },
        })),
      },
    ],
  }
  return <EChart option={option} titre={titre} hauteur={460} />
}
