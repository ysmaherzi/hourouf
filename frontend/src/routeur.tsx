import { useQuery } from '@tanstack/react-query'
import { createRootRoute, createRoute, createRouter, Link, Outlet, redirect } from '@tanstack/react-router'
import { TriangleAlert } from 'lucide-react'
import { requetes } from '@/api/client'
import { Message } from '@/composants/divers'
import { STATUTS } from '@/lib/format'
import { Comparer } from '@/pages/Comparer'
import { Corpus } from '@/pages/Corpus'
import { Piste } from '@/pages/Piste'
import { Pistes } from '@/pages/Pistes'

function Cadre() {
  const { data: etat, error } = useQuery(requetes.etat)
  const lien = 'text-sm text-muted-foreground hover:text-foreground [&.active]:font-medium [&.active]:text-foreground'
  const alerte = error
    ? "L'API ne répond pas. Lancez « make dev »."
    : etat && !etat.worker_actif
      ? 'Le worker est arrêté : les calculs restent en attente. Lancez « make worker ».'
      : null
  return (
    <>
      <header className="sticky top-0 z-10 border-b bg-background">
        <nav className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4">
          <Link to="/" className="font-semibold">
            Hourouf
          </Link>
          <Link to="/" activeOptions={{ exact: true, includeSearch: false }} className={lien}>
            Pistes
          </Link>
          <Link to="/comparer" className={lien}>
            Comparer
          </Link>
          <Link to="/corpus" className={lien}>
            Corpus
          </Link>
        </nav>
      </header>
      {alerte && (
        <p role="status" className="flex items-center justify-center gap-2 bg-muted px-4 py-2 text-sm">
          <TriangleAlert className="size-4" aria-hidden /> {alerte}
        </p>
      )}
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-8">
        <Outlet />
      </main>
    </>
  )
}

const racine = createRootRoute({
  component: Cadre,
  notFoundComponent: () => <Message>Cette page n'existe pas.</Message>,
})

const texte = (v: unknown) => (v == null ? undefined : String(v))

type FiltresPistes = {
  q?: string
  famille?: string
  statut?: keyof typeof STATUTS
  mesure?: string
  tri?: string
  desc?: boolean
}

const pistes = createRoute({
  getParentRoute: () => racine,
  path: '/',
  component: Pistes,
  validateSearch: (s: Record<string, unknown>): FiltresPistes => ({
    q: texte(s.q),
    famille: texte(s.famille),
    statut: Object.hasOwn(STATUTS, String(s.statut)) ? (s.statut as keyof typeof STATUTS) : undefined,
    mesure: texte(s.mesure),
    tri: texte(s.tri),
    desc: s.desc === true || undefined,
  }),
})

const piste = createRoute({
  getParentRoute: () => racine,
  path: '/pistes/$slug',
  component: Piste,
  validateSearch: (s: Record<string, unknown>): { execution?: number } => ({
    execution: Number(s.execution) || undefined,
  }),
})

const comparer = createRoute({
  getParentRoute: () => racine,
  path: '/comparer',
  component: Comparer,
  validateSearch: (s: Record<string, unknown>): { mesure?: string; toutes?: boolean } => ({
    mesure: texte(s.mesure),
    toutes: s.toutes === true || undefined,
  }),
})

const corpus = createRoute({
  getParentRoute: () => racine,
  path: '/corpus',
  beforeLoad: ({ location }) => {
    if (/^\/corpus\/?$/.test(location.pathname))
      throw redirect({ to: '/corpus/$sourate', params: { sourate: '2' } })
  },
})

const corpusSourate = createRoute({
  getParentRoute: () => corpus,
  path: '$sourate',
  component: Corpus,
  validateSearch: (s: Record<string, unknown>): { convention?: string; lettres?: string } => ({
    convention: texte(s.convention),
    lettres: texte(s.lettres),
  }),
})

export const routeur = createRouter({
  routeTree: racine.addChildren([pistes, piste, comparer, corpus.addChildren([corpusSourate])]),
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof routeur
  }
}
