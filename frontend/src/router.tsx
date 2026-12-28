import { useQuery } from '@tanstack/react-query'
import { createRootRoute, createRoute, createRouter, Link, Outlet, redirect } from '@tanstack/react-router'
import { TriangleAlert } from 'lucide-react'
import { queries } from '@/api/client'
import { Message } from '@/components/common'
import { STATUSES } from '@/lib/format'
import { Compare } from '@/pages/Compare'
import { Corpus } from '@/pages/Corpus'
import { Explore } from '@/pages/Explore'
import { Images } from '@/pages/Images'
import { Lead } from '@/pages/Lead'
import { Leads } from '@/pages/Leads'

function Layout() {
  const { data: status, error } = useQuery(queries.status)
  const link =
    'text-sm text-muted-foreground hover:text-foreground [&.active]:font-medium [&.active]:text-foreground'
  const warning = error
    ? "L'API ne répond pas. Lancez « make dev »."
    : status && !status.worker_active
      ? 'Le worker est arrêté : les calculs restent en attente. Lancez « make worker ».'
      : null
  return (
    <>
      <header className="sticky top-0 z-10 border-b bg-background">
        <nav className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4">
          <Link to="/" className="font-semibold">
            Hourouf
          </Link>
          <Link to="/" activeOptions={{ exact: true, includeSearch: false }} className={link}>
            Pistes
          </Link>
          <Link to="/explore" className={link}>
            Explorer
          </Link>
          <Link to="/compare" className={link}>
            Comparer
          </Link>
          <Link to="/images" className={link}>
            Images
          </Link>
          <Link to="/corpus" className={link}>
            Corpus
          </Link>
        </nav>
      </header>
      {warning && (
        <p role="status" className="flex items-center justify-center gap-2 bg-muted px-4 py-2 text-sm">
          <TriangleAlert className="size-4" aria-hidden /> {warning}
        </p>
      )}
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-8 has-[[data-wide]]:max-w-none">
        <Outlet />
      </main>
    </>
  )
}

const root = createRootRoute({
  component: Layout,
  notFoundComponent: () => <Message>Cette page n'existe pas.</Message>,
})

type Search = Record<string, unknown>
const text = (v: unknown) => (v == null ? undefined : String(v))

type LeadFilters = {
  q?: string
  family?: string
  status?: keyof typeof STATUSES
  measure?: string
  sort?: string
  desc?: boolean
}

const leads = createRoute({
  getParentRoute: () => root,
  path: '/',
  component: Leads,
  validateSearch: (s: Search): LeadFilters => ({
    q: text(s.q),
    family: text(s.family),
    status: Object.hasOwn(STATUSES, String(s.status))
      ? (s.status as keyof typeof STATUSES)
      : undefined,
    measure: text(s.measure),
    sort: text(s.sort),
    desc: s.desc === true || undefined,
  }),
})

const lead = createRoute({
  getParentRoute: () => root,
  path: '/leads/$slug',
  component: Lead,
  validateSearch: (s: Search): { run?: number } => ({ run: Number(s.run) || undefined }),
})

const explore = createRoute({
  getParentRoute: () => root,
  path: '/explore',
  component: Explore,
})

const compare = createRoute({
  getParentRoute: () => root,
  path: '/compare',
  component: Compare,
  validateSearch: (s: Search): { measure?: string; all?: boolean } => ({
    measure: text(s.measure),
    all: s.all === true || undefined,
  }),
})

const images = createRoute({
  getParentRoute: () => root,
  path: '/images',
  component: Images,
  validateSearch: (
    s: Search,
  ): { q?: string; lead?: string; type?: string; image?: string } => ({
    q: text(s.q),
    lead: text(s.lead),
    type: text(s.type),
    image: text(s.image),
  }),
})

const corpus = createRoute({
  getParentRoute: () => root,
  path: '/corpus',
  beforeLoad: ({ location }) => {
    if (/^\/corpus\/?$/.test(location.pathname))
      throw redirect({ to: '/corpus/$surah', params: { surah: '2' } })
  },
})

const corpusSurah = createRoute({
  getParentRoute: () => corpus,
  path: '$surah',
  component: Corpus,
  validateSearch: (s: Search): { convention?: string; letters?: string } => ({
    convention: text(s.convention),
    letters: text(s.letters),
  }),
})

export const router = createRouter({
  routeTree: root.addChildren([leads, lead, explore, compare, images, corpus.addChildren([corpusSurah])]),
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}
