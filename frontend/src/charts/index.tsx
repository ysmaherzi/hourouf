import { useMemo, useState } from 'react'
import type { Chart, ChartType, Result } from '@/api/client'
import { Card, CardAction, CardContent, CardHeader, CardTitle } from '@/ui/card'
import { NativeSelect, NativeSelectOption } from '@/ui/native-select'
import { availableTypes, build, NAMES } from './build'
import { EChart } from './EChart'
import { Links } from './Links'
import { Passages } from './Passages'
import { TableView, toTable } from './TableView'
import { useTheme } from './theme'

type Props = { result: Result; chart: Chart }

function Content({ result: r, type, chart }: Props & { type: ChartType }) {
  const t = useTheme()
  const drawing = useMemo(() => build(r, type, chart.title, t), [r, type, chart.title, t])
  if (type === 'passages' && r.format === 'passages') return <Passages data={r.data} />
  if (type === 'links' && r.format === 'links') return <Links data={r.data} />
  if (!drawing) return <TableView data={toTable(r)} />
  // A new type is a new chart: ECharts would otherwise animate from one to the other.
  return <EChart key={type} {...drawing} title={chart.title} />
}

export function ChartCard({ result, chart }: Props) {
  const [type, setType] = useState(chart.type)
  const t = useTheme()
  const available = useMemo(() => {
    const types = availableTypes(result, t)
    return types.includes('table') ? types : [...types, 'table' as const]
  }, [result, t])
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
