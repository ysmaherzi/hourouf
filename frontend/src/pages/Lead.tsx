import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import Markdown from 'react-markdown'
import { queries, type RunSummary } from '@/api/client'
import { ChartCard } from '@/charts'
import { LeadStatus, Message, RunState, Waiting } from '@/components/common'
import { ConventionName } from '@/components/ConventionPicker'
import { LaunchForm } from '@/components/LaunchForm'
import { SortableTable, type Column } from '@/components/SortableTable'
import { describeParameters, formatDate, formatDuration, formatNumber, label } from '@/lib/format'
import { Card, CardContent, CardHeader, CardTitle } from '@/ui/card'

const route = getRouteApi('/leads/$slug')

const conventionOf = (r: RunSummary) => String(r.parameters.convention)

const shortCommit = (commit: string | null) =>
  commit && commit.slice(0, 7) + (commit.endsWith('+') ? '+' : '')

export function Results({ summary }: { summary: RunSummary }) {
  const done = summary.state === 'done'
  const { data, error } = useQuery({ ...queries.run(summary.id), enabled: done })
  if (summary.state === 'error')
    return (
      <Card>
        <CardHeader>
          <CardTitle>
            <RunState state="error" />
          </CardTitle>
        </CardHeader>
        <CardContent>
          <pre className="overflow-x-auto text-xs">{summary.error}</pre>
        </CardContent>
      </Card>
    )
  if (!done)
    return (
      <Message>
        <RunState state={summary.state} />
      </Message>
    )
  if (!data) return <Waiting error={error} />

  const main = conventionOf(summary)
  return (
    <>
      <p className="text-sm text-muted-foreground">
        Exécution {data.id}, {formatDate(data.finished_at)}. <ConventionName code={main} />
      </p>
      {data.measures.length > 0 && (
        <dl className="flex flex-wrap gap-x-10 gap-y-4">
          {data.measures.map((m, i) => (
            <div key={i}>
              <dt className="text-xs text-muted-foreground">
                <Link to="/compare" search={{ measure: m.name }} className="hover:underline">
                  {label(m.name)}
                </Link>
              </dt>
              <dd className="text-2xl font-semibold">{formatNumber(m.value, m.unit)}</dd>
              {m.convention !== main && (
                <dd className="text-xs text-muted-foreground">
                  <ConventionName code={m.convention} />
                </dd>
              )}
            </div>
          ))}
        </dl>
      )}
      {data.results.flatMap((r) =>
        r.charts.map((c) => <ChartCard key={c.id} result={r} chart={c} />),
      )}
    </>
  )
}

export function Lead() {
  const { slug } = route.useParams()
  const { run } = route.useSearch()
  const navigate = route.useNavigate()
  const { data: lead, error } = useQuery(queries.lead(slug))
  if (!lead) return <Waiting error={error} />
  const chosen = lead.runs.find((r) => r.id === run) ?? lead.runs[0]

  const columns: Column<RunSummary>[] = [
    {
      id: 'id',
      title: 'Exécution',
      value: (r) => r.id,
      render: (r) => (
        <Link
          to="/leads/$slug"
          params={{ slug }}
          search={{ run: r.id }}
          className={`hover:underline ${r.id === chosen?.id ? 'font-semibold' : ''}`}
        >
          {r.id}
          {r.id === chosen?.id && ' (affichée)'}
        </Link>
      ),
    },
    { id: 'state', title: 'État', value: (r) => r.state, render: (r) => <RunState state={r.state} /> },
    {
      id: 'requested',
      title: 'Demandée',
      value: (r) => r.requested_at,
      render: (r) => formatDate(r.requested_at),
    },
    {
      id: 'duration',
      title: 'Durée',
      value: (r) =>
        r.finished_at && r.started_at && Date.parse(r.finished_at) - Date.parse(r.started_at),
      render: (r) => formatDuration(r.started_at, r.finished_at),
      numeric: true,
    },
    { id: 'parameters', title: 'Paramètres', value: (r) => describeParameters(r.parameters) || null },
    {
      id: 'convention',
      title: 'Convention',
      value: conventionOf,
      render: (r) => <ConventionName code={conventionOf(r)} />,
    },
    { id: 'seed', title: 'Graine', value: (r) => r.seed, numeric: true },
    { id: 'commit', title: 'Code', value: (r) => shortCommit(r.git_commit) },
  ]

  return (
    <>
      <header className="flex flex-col gap-2">
        <h1 className="text-2xl font-semibold">{lead.title}</h1>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          <LeadStatus status={lead.status} />
          {label(lead.family)} · {label(lead.origin)} · leads/{lead.slug}.py
        </div>
      </header>
      <div className="markdown max-w-prose">
        <Markdown>{lead.hypothesis}</Markdown>
      </div>
      {lead.conclusion && (
        <Card>
          <CardHeader>
            <CardTitle>Conclusion</CardTitle>
          </CardHeader>
          <CardContent className="markdown max-w-prose">
            <Markdown>{lead.conclusion}</Markdown>
          </CardContent>
        </Card>
      )}
      <Card>
        <CardHeader>
          <CardTitle>Nouveau calcul</CardTitle>
        </CardHeader>
        <CardContent>
          <LaunchForm
            key={slug}
            lead={lead}
            onLaunch={(r) => void navigate({ search: { run: r.id } })}
          />
        </CardContent>
      </Card>
      {chosen ? (
        <Results key={chosen.id} summary={chosen} />
      ) : (
        <Message>Cette piste n'a pas encore été calculée.</Message>
      )}
      {lead.runs.length > 0 && (
        <section className="flex flex-col gap-2">
          <h2 className="text-lg font-semibold">Historique</h2>
          <SortableTable rows={lead.runs} columns={columns} />
        </section>
      )}
    </>
  )
}
