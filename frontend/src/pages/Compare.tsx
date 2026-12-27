import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import { queries, type ComparisonRow } from '@/api/client'
import { EChart } from '@/charts/EChart'
import { drawBars } from '@/charts/series'
import { useTheme } from '@/charts/theme'
import { Message, Select, Waiting } from '@/components/common'
import { ConventionName } from '@/components/ConventionPicker'
import { SortableTable, type Column } from '@/components/SortableTable'
import { describeParameters, formatDate, formatNumber, label } from '@/lib/format'
import { Card, CardContent, CardHeader, CardTitle } from '@/ui/card'

const route = getRouteApi('/compare')

function Comparison({ name, all }: { name: string; all: boolean }) {
  const { data, error } = useQuery(queries.measure(name))
  const t = useTheme()
  if (!data) return <Waiting error={error} />
  const rows = data.filter((r) => all || r.latest)
  // Different units cannot be compared on one axis: one chart per unit.
  const units = [...new Set(rows.map((r) => r.unit))]
  const columns: Column<ComparisonRow>[] = [
    {
      id: 'lead',
      title: 'Piste',
      value: (r) => r.title,
      render: (r) => (
        <Link
          to="/leads/$slug"
          params={{ slug: r.slug }}
          search={{ run: r.run_id }}
          className="font-medium whitespace-normal hover:underline"
        >
          {r.title}
        </Link>
      ),
    },
    { id: 'run', title: 'Exécution', value: (r) => r.run_id, numeric: true },
    {
      id: 'value',
      title: label(name),
      value: (r) => r.value,
      render: (r) => formatNumber(r.value, r.unit),
      numeric: true,
    },
    { id: 'parameters', title: 'Paramètres', value: (r) => describeParameters(r.parameters) || null },
    {
      id: 'convention',
      title: 'Convention',
      value: (r) => r.convention,
      render: (r) => <ConventionName code={r.convention} />,
    },
    {
      id: 'finished',
      title: 'Calculée',
      value: (r) => r.finished_at,
      render: (r) => formatDate(r.finished_at),
    },
  ]
  return (
    <>
      {units.map((unit) => {
        const same = rows.filter((r) => r.unit === unit)
        return (
          <Card key={unit ?? ''}>
            <CardHeader>
              <CardTitle>
                {label(name)}
                {unit && ` (${unit})`}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <EChart
                title={label(name)}
                {...drawBars(
                  {
                    title: label(name),
                    data: {
                      x: same.map((r) => `${r.slug} #${r.run_id}`),
                      series: [{ name: label(name), y: same.map((r) => r.value) }],
                    },
                    options: { unit, stacked: false },
                  },
                  t,
                )}
              />
            </CardContent>
          </Card>
        )
      })}
      <SortableTable rows={rows} columns={columns} />
    </>
  )
}

export function Compare() {
  const { measure, all } = route.useSearch()
  const navigate = route.useNavigate()
  const { data: names, error } = useQuery(queries.measureNames)
  if (!names) return <Waiting error={error} />
  const chosen = measure ?? names[0]
  return (
    <>
      <h1 className="text-2xl font-semibold">Comparer</h1>
      {!chosen ? (
        <Message>Aucune mesure : lancez d'abord une piste.</Message>
      ) : (
        <>
          <div className="flex flex-wrap gap-3">
            <Select
              name="Mesure"
              id="measure"
              value={chosen}
              options={names.map((n) => [n, label(n)] as const)}
              onChoose={(v) => void navigate({ search: (s) => ({ ...s, measure: v }) })}
            />
            <Select
              name="Exécutions"
              id="all"
              value={all ? 'all' : 'latest'}
              options={[
                ['latest', 'La dernière de chaque piste'],
                ['all', 'Toutes'],
              ]}
              onChoose={(v) =>
                void navigate({ search: (s) => ({ ...s, all: v === 'all' || undefined }) })
              }
            />
          </div>
          <Comparison name={chosen} all={all ?? false} />
        </>
      )}
    </>
  )
}
