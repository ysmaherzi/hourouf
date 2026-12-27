import type { ResultOf } from '@/api/client'
import { formatNumber } from '@/lib/format'
import { base, type Drawing, type EChartsOption } from './base'
import type { Theme } from './palette'

type Props = { data: ResultOf<'network'>['data']; title: string }

export function drawNetwork({ data }: Props, t: Theme): Drawing {
  const { nodes, links } = data
  const maxNode = Math.max(...nodes.map((n) => n.weight), 1)
  const maxLink = Math.max(...links.map((l) => l.weight), 1)
  const groups = [...new Set(nodes.map((n) => n.group))]
  const long = nodes.some((n) => n.id.length > 3)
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
        // Short names fit in the circles; the others are written around.
        circular: { rotateLabel: long },
        label: long
          ? { show: true, position: 'right', color: t.text, fontSize: 13 }
          : { show: true, color: '#ffffff', fontSize: 16 },
        lineStyle: { color: t.secondary, opacity: 0.45, curveness: 0.12 },
        emphasis: { focus: 'adjacency' },
        data: nodes.map((n) => ({
          id: n.id,
          name: n.id,
          value: n.weight,
          category: groups.indexOf(n.group),
          symbolSize: (long ? 0.5 : 1) * (26 + 26 * Math.sqrt(n.weight / maxNode)),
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
  return { option, height: 460 }
}
