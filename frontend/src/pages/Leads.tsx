import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import { queries, type LeadSummary } from '@/api/client'
import { Field, LeadStatus, RunState, Select, Waiting } from '@/components/common'
import { SortableTable, type Column } from '@/components/SortableTable'
import { formatDate, formatNumber, label, STATUSES } from '@/lib/format'
import { Input } from '@/ui/input'

const route = getRouteApi('/')

export function Leads() {
  const { data, error } = useQuery(queries.leads)
  const filters = route.useSearch()
  const navigate = route.useNavigate()
  const change = (update: Partial<typeof filters>) =>
    void navigate({ search: (previous) => ({ ...previous, ...update }), replace: true })
  if (!data) return <Waiting error={error} />

  const families = [...new Set(data.map((l) => l.family))].sort()
  const names = [...new Set(data.flatMap((l) => l.measures.map((m) => m.name)))].sort()
  const query = filters.q?.toLowerCase() ?? ''
  const leads = data.filter(
    (l) =>
      (!filters.family || l.family === filters.family) &&
      (!filters.status || l.status === filters.status) &&
      l.title.toLowerCase().includes(query),
  )
  const measure = (l: LeadSummary) => l.measures.find((m) => m.name === filters.measure)

  const columns: Column<LeadSummary>[] = [
    {
      id: 'title',
      title: 'Piste',
      value: (l) => l.title,
      render: (l) => (
        <Link
          to="/leads/$slug"
          params={{ slug: l.slug }}
          className="font-medium whitespace-normal hover:underline"
        >
          {l.title}
        </Link>
      ),
    },
    { id: 'family', title: 'Famille', value: (l) => label(l.family) },
    { id: 'origin', title: 'Origine', value: (l) => label(l.origin) },
    {
      id: 'status',
      title: 'Statut',
      value: (l) => STATUSES[l.status],
      render: (l) => <LeadStatus status={l.status} />,
    },
    {
      id: 'run',
      title: 'Dernier calcul',
      value: (l) => l.latest?.requested_at,
      render: (l) =>
        l.latest ? (
          <span className="flex items-center gap-2">
            <RunState state={l.latest.state} />
            <span className="text-xs text-muted-foreground">{formatDate(l.latest.requested_at)}</span>
          </span>
        ) : (
          <span className="text-muted-foreground">Jamais lancée</span>
        ),
    },
  ]
  if (filters.measure)
    columns.push({
      id: 'measure',
      title: label(filters.measure),
      numeric: true,
      value: (l) => measure(l)?.value,
      render: (l) => formatNumber(measure(l)?.value, measure(l)?.unit),
    })

  return (
    <>
      <h1 className="text-2xl font-semibold">Pistes</h1>
      <div className="flex flex-wrap items-end gap-3">
        <Field name="Recherche" id="q">
          <Input
            id="q"
            type="search"
            className="w-56"
            value={filters.q ?? ''}
            onChange={(e) => change({ q: e.target.value || undefined })}
          />
        </Field>
        <Select
          name="Famille"
          id="family"
          value={filters.family ?? ''}
          options={[['', 'Toutes'], ...families.map((f) => [f, label(f)] as const)]}
          onChoose={(v) => change({ family: v || undefined })}
        />
        <Select
          name="Statut"
          id="status"
          value={filters.status ?? ''}
          options={[['', 'Tous'], ...(Object.entries(STATUSES) as [keyof typeof STATUSES, string][])]}
          onChoose={(v) => change({ status: v || undefined })}
        />
        <Select
          name="Afficher une mesure"
          id="measure"
          value={filters.measure ?? ''}
          options={[['', 'Aucune'], ...names.map((n) => [n, label(n)] as const)]}
          onChoose={(v) =>
            change(
              v
                ? { measure: v, sort: 'measure', desc: undefined }
                : { measure: undefined, sort: undefined, desc: undefined },
            )
          }
        />
      </div>
      <SortableTable
        rows={leads}
        columns={columns}
        sort={
          filters.sort && columns.some((c) => c.id === filters.sort)
            ? { id: filters.sort, desc: filters.desc ?? false }
            : undefined
        }
        onSort={(sort) => change({ sort: sort?.id, desc: sort?.desc || undefined })}
        empty={
          data.length
            ? 'Aucune piste ne correspond à ces filtres.'
            : 'Aucune piste. Le worker charge les fichiers de leads/ quand il démarre.'
        }
      />
    </>
  )
}
