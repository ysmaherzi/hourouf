import type { ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { base, EChart, type EChartsOption } from './EChart'
import { useTheme } from './theme'

type Props = { data: ResultOf<'network'>['data']; title: string }

export function Network({ data, title }: Props) {
  const t = useTheme()
  const { nodes, links } = data
  const maxNode = Math.max(...nodes.map((n) => n.weight), 1)
  const maxLink = Math.max(...links.map((l) => l.weight), 1)
  const groups = [...new Set(nodes.map((n) => n.group))]
  const option: EChartsOption = {
    ...base(t),
    legend: { ...base(t).legend, show: groups.length > 1 },
    tooltip: {
      ...(base(t).tooltip as object),
      formatter: (raw: unknown) => {
        const { dataType, dataIndex: i } = raw as { dataType: string; dataIndex: number }
        const box = document.createElement('div')
        box.textContent =
          dataType === 'edge'
            ? `${links[i].source} – ${links[i].target} : ${formatNumber(links[i].weight)}`
            : `${nodes[i].id} : ${formatNumber(nodes[i].weight)}`
        return box
      },
    },
    series: [
      {
        type: 'graph',
        // In a circle the picture is always the same; with more nodes, links would be hard to read.
        layout: nodes.length <= 30 ? 'circular' : 'force',
        force: { repulsion: 160 },
        top: 50,
        bottom: 50,
        roam: nodes.length > 30,
        categories: groups.map((g) => ({ name: g })),
        label: { show: true, color: '#ffffff', fontSize: 16 },
        lineStyle: { color: t.secondary, opacity: 0.45, curveness: 0.12 },
        emphasis: { focus: 'adjacency' },
        data: nodes.map((n) => ({
          id: n.id,
          name: n.id,
          value: n.weight,
          category: groups.indexOf(n.group),
          symbolSize: 26 + 26 * Math.sqrt(n.weight / maxNode),
          itemStyle: groups.length > 1 ? undefined : { color: '#2370cd' },
        })),
        links: links.map((l) => ({
          source: l.source,
          target: l.target,
          value: l.weight,
          lineStyle: { width: 1 + 5 * (l.weight / maxLink) },
        })),
      },
    ],
  }
  return <EChart option={option} title={title} height={460} />
}
