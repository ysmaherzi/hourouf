import { useState } from 'react'
import type { Chart, ChartType, Result } from '@/api/client'
import { Card, CardAction, CardContent, CardHeader, CardTitle } from '@/ui/card'
import { NativeSelect, NativeSelectOption } from '@/ui/native-select'
import { Heatmap } from './Heatmap'
import { Histogram } from './Histogram'
import { Links } from './Links'
import { Network } from './Network'
import { Passages } from './Passages'
import { Scatter } from './Scatter'
import { Bars, Line, Radar } from './Series'
import { TableView, toTable } from './TableView'

const NAMES: Record<ChartType, string> = {
  bars: 'Barres',
  line: 'Courbe',
  radar: 'Radar',
  histogram: 'Histogramme',
  heatmap: 'Carte de chaleur',
  scatter: 'Nuage de points',
  network: 'Réseau',
  table: 'Tableau',
  passages: 'Versets',
  links: 'Liaisons',
}

type Props = { result: Result; chart: Chart }

function Content({ result: r, type, chart }: Props & { type: ChartType }) {
  const { options, title } = chart
  if (type === 'table') return <TableView data={toTable(r)} />
  switch (r.format) {
    case 'series': {
      const View = type === 'line' ? Line : type === 'radar' ? Radar : Bars
      return <View data={r.data} options={options} title={title} />
    }
    case 'matrix': {
      if (type !== 'bars') return <Heatmap data={r.data} options={options} title={title} />
      const { rows, columns, values } = r.data
      const series = rows.map((name, i) => ({ name, y: values[i] }))
      // The vertical axis of the bars carries the values, not the rows of the matrix.
      return <Bars data={{ x: columns, series }} options={{ ...options, y_label: null }} title={title} />
    }
    case 'distribution':
      return <Histogram data={r.data} options={options} title={title} />
    case 'points':
      return <Scatter data={r.data} options={options} title={title} />
    case 'network':
      return <Network data={r.data} title={title} />
    case 'passages':
      return <Passages data={r.data} />
    case 'links':
      return <Links data={r.data} />
    case 'table':
      return <TableView data={r.data} />
  }
}

/** Offered types. Beyond 8 series, colours can no longer be told apart. */
function availableTypes(r: Result): ChartType[] {
  const types = r.possible_types.filter(
    (t) => !(r.format === 'matrix' && t === 'bars' && r.data.rows.length > 8),
  )
  return types.includes('table') ? types : [...types, 'table']
}

export function ChartCard({ result, chart }: Props) {
  const [type, setType] = useState(chart.type)
  const available = availableTypes(result)
  return (
    <Card>
      <CardHeader>
        <CardTitle>{chart.title}</CardTitle>
        {available.length > 1 && (
          <CardAction>
            <NativeSelect
              size="sm"
              aria-label="Affichage"
              value={type}
              onChange={(e) => setType(e.target.value as ChartType)}
            >
              {available.map((t) => (
                <NativeSelectOption key={t} value={t}>
                  {NAMES[t]}
                </NativeSelectOption>
              ))}
            </NativeSelect>
          </CardAction>
        )}
      </CardHeader>
      <CardContent>
        <Content result={result} type={type} chart={chart} />
      </CardContent>
    </Card>
  )
}
