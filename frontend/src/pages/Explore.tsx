import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { Check, Loader2, Sparkles, X } from 'lucide-react'
import { askProposals, decideProposal, queries, type Feature, type Proposal } from '@/api/client'
import { Message, RunState, Waiting } from '@/components/common'
import { LaunchForm } from '@/components/LaunchForm'
import { SortableTable, type Column } from '@/components/SortableTable'
import { label } from '@/lib/format'
import { Results } from '@/pages/Lead'
import { Button } from '@/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/ui/card'

function ProposalItem({ proposal }: { proposal: Proposal }) {
  const client = useQueryClient()
  const { mutate, isPending, error } = useMutation({
    mutationFn: (accept: boolean) => decideProposal(proposal.slug, accept),
    onSuccess: (left) => {
      client.setQueryData(queries.proposals.queryKey, left)
      void client.invalidateQueries({ queryKey: ['features'] })
    },
  })
  return (
    <li className="flex flex-col gap-2">
      <span className="text-sm font-medium">{proposal.slug}.py</span>
      <pre className="max-h-96 overflow-auto rounded-md bg-muted p-3 text-xs">{proposal.code}</pre>
      <div className="flex items-center gap-2">
        <Button size="sm" disabled={isPending} onClick={() => mutate(true)}>
          <Check /> Accepter
        </Button>
        <Button size="sm" variant="outline" disabled={isPending} onClick={() => mutate(false)}>
          <X /> Rejeter
        </Button>
        {error && (
          <span role="alert" className="text-sm text-destructive">
            {error.message}
          </span>
        )}
      </div>
    </li>
  )
}

function Proposals() {
  const client = useQueryClient()
  const { data = [], error: unreadable } = useQuery(queries.proposals)
  const { mutate, isPending, error } = useMutation({
    mutationFn: () => askProposals(3),
    onSuccess: () => client.invalidateQueries({ queryKey: ['proposals'] }),
  })
  const problem = error ?? unreadable
  return (
    <Card>
      <CardHeader>
        <CardTitle>Propositions de Claude</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <p className="max-w-prose text-sm text-muted-foreground">
          Claude écrit trois nouvelles propriétés. Il reçoit le code des propriétés existantes, pas
          les résultats : il ne peut donc pas viser une liaison déjà presque trouvée. Chaque demande
          est facturée sur votre compte API. Lisez le code avant d'accepter : il s'exécutera sur ce
          poste au prochain calcul.
        </p>
        <div className="flex items-center gap-3">
          <Button variant="outline" disabled={isPending} onClick={() => mutate()}>
            {isPending ? <Loader2 className="animate-spin" /> : <Sparkles />}
            {isPending ? 'Claude réfléchit…' : 'Proposer des propriétés'}
          </Button>
          {problem && (
            <span role="alert" className="text-sm text-destructive">
              {problem.message}
            </span>
          )}
        </div>
        {data.length > 0 && (
          <ul className="flex flex-col gap-6">
            {data.map((p) => (
              <ProposalItem key={p.slug} proposal={p} />
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

const featureColumns: Column<Feature>[] = [
  {
    id: 'title',
    title: 'Propriété',
    value: (f) => f.title,
    render: (f) => <span className="font-medium">{f.title}</span>,
  },
  { id: 'family', title: 'Famille', value: (f) => label(f.family) },
  { id: 'origin', title: 'Origine', value: (f) => label(f.origin) },
  {
    id: 'rationale',
    title: 'Pourquoi',
    value: (f) => f.rationale,
    render: (f) => (
      <span className={`whitespace-normal ${f.error ? 'text-destructive' : ''}`}>
        {f.error ?? f.rationale}
      </span>
    ),
  },
]

function Features() {
  const { data, error } = useQuery(queries.features)
  if (!data) return <Waiting error={error} />
  return <SortableTable rows={data} columns={featureColumns} empty="Aucune propriété." />
}

export function Explore() {
  const { data: lead, error } = useQuery(queries.lead('explore'))
  if (!lead) return <Waiting error={error} />
  const latest = lead.runs[0]
  const shown = lead.runs.find((r) => r.state === 'done')
  return (
    <>
      <header className="flex flex-col gap-2">
        <h1 className="text-2xl font-semibold">Explorer</h1>
        <p className="max-w-prose text-sm text-muted-foreground">
          Chaque groupe d'ouvertures est croisé avec chaque propriété du texte. Une liaison ne compte
          que si elle dépasse ce qu'une recherche entière trouve par hasard.{' '}
          <Link to="/leads/$slug" params={{ slug: 'explore' }} className="underline">
            Méthode et historique
          </Link>{' '}
          ·{' '}
          <Link to="/leads/$slug" params={{ slug: 'explore_check' }} className="underline">
            Contrôle de l'outil
          </Link>
        </p>
      </header>
      <Card>
        <CardHeader>
          <CardTitle>Nouvelle exploration</CardTitle>
        </CardHeader>
        <CardContent>
          <LaunchForm lead={lead} onLaunch={() => {}} />
        </CardContent>
      </Card>
      {latest && latest.state !== 'done' && (
        <p className="flex items-center gap-2 text-sm">
          Exécution {latest.id} : <RunState state={latest.state} />
          {latest.state === 'error' && (
            <Link to="/leads/$slug" params={{ slug: 'explore' }} className="underline">
              Voir l'erreur
            </Link>
          )}
        </p>
      )}
      {shown ? (
        <Results key={shown.id} summary={shown} />
      ) : (
        <Message>Aucune exploration terminée.</Message>
      )}
      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold">Propriétés testées</h2>
        <Features />
      </section>
      <Proposals />
    </>
  )
}
