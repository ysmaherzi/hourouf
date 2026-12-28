import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import { ChevronLeft, ChevronRight, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { queries, type DrawnRun, type Image } from '@/api/client'
import { NAMES } from '@/charts/build'
import { Field, Message, Select, Waiting } from '@/components/common'
import { describeParameters, formatDate } from '@/lib/format'
import { Button } from '@/ui/button'
import { Input } from '@/ui/input'

const route = getRouteApi('/images')

const SIZE = { min: 120, max: 1100, step: 20, initial: 280 }
const STORED = 'hourouf.thumbnails'

/** Width of the thumbnails, kept from one visit to the next. */
function useSize() {
  const [size, setSize] = useState(() => {
    const stored = Number(localStorage.getItem(STORED))
    return stored >= SIZE.min && stored <= SIZE.max ? stored : SIZE.initial
  })
  const change = (value: number) => {
    setSize(value)
    localStorage.setItem(STORED, String(value))
  }
  return [size, change] as const
}

type Shown = { image: Image; run: DrawnRun }

type ViewerProps = {
  shown: Shown
  position: string
  url: string
  onStep: (step: 1 | -1) => void
  onClose: () => void
}

function Viewer({ shown: { image, run }, position, url, onStep, onClose }: ViewerProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => dialog.current?.showModal(), [])
  return (
    <dialog
      ref={dialog}
      aria-label={image.title}
      onClose={onClose}
      onClick={(e) => e.target === e.currentTarget && onClose()}
      onKeyDown={(e) => {
        if (e.key === 'ArrowRight') onStep(1)
        if (e.key === 'ArrowLeft') onStep(-1)
      }}
      className="m-auto max-h-none max-w-none rounded-lg bg-background text-foreground backdrop:bg-black/60"
    >
      <div className="flex h-[94vh] w-[96vw] flex-col gap-3 p-4">
        <div className="flex items-center gap-2">
          <p className="min-w-0 flex-1 truncate text-sm">
            <span className="font-medium">{image.title}</span> · {NAMES[image.type]} ·{' '}
            <Link
              to="/leads/$slug"
              params={{ slug: run.slug }}
              search={{ run: run.run_id }}
              className="underline"
            >
              {run.title}
            </Link>
          </p>
          <span className="text-sm text-muted-foreground tabular-nums">{position}</span>
          <Button variant="outline" size="icon" aria-label="Précédente" onClick={() => onStep(-1)}>
            <ChevronLeft />
          </Button>
          <Button variant="outline" size="icon" aria-label="Suivante" onClick={() => onStep(1)}>
            <ChevronRight />
          </Button>
          <Button variant="outline" size="icon" aria-label="Fermer" onClick={onClose}>
            <X />
          </Button>
        </div>
        <img src={url} alt={image.title} className="min-h-0 flex-1 object-contain" />
      </div>
    </dialog>
  )
}

export function Images() {
  const { data, error } = useQuery(queries.images)
  const filters = route.useSearch()
  const navigate = route.useNavigate()
  const [size, setSize] = useSize()
  if (!data) return <Waiting error={error} />

  const change = (update: Partial<typeof filters>) =>
    void navigate({
      search: (previous) => ({ ...previous, ...update }),
      replace: true,
      resetScroll: false,
    })
  const url = (image: Image) => `/api/images/files/${image.file}?v=${data.version}`

  const leads = [...new Map(data.runs.map((r) => [r.slug, r.title]))]
  const types = [...new Set(data.runs.flatMap((r) => r.images.map((i) => i.type)))]
    .map((t) => [t as string, NAMES[t]] as const)
    .sort((a, b) => a[1].localeCompare(b[1], 'fr'))
  const query = filters.q?.toLowerCase() ?? ''
  const runs = data.runs
    .filter((r) => !filters.lead || r.slug === filters.lead)
    .map((r) => ({
      ...r,
      images: r.images.filter(
        (i) =>
          (!filters.type || i.type === filters.type) &&
          `${i.title} ${r.title}`.toLowerCase().includes(query),
      ),
    }))
    .filter((r) => r.images.length > 0)
  const all: Shown[] = runs.flatMap((run) => run.images.map((image) => ({ image, run })))
  const open = all.findIndex((s) => s.image.file === filters.image)
  const columns = `repeat(auto-fill, min(100%, ${size}px))`

  return (
    <div data-wide className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Images des graphes</h1>
      <div className="flex flex-wrap items-end gap-4">
        <Field name="Rechercher" id="q">
          <Input
            id="q"
            type="search"
            value={filters.q ?? ''}
            onChange={(e) => change({ q: e.target.value || undefined })}
          />
        </Field>
        <Select
          name="Piste"
          id="lead"
          value={filters.lead ?? ''}
          options={[['', 'Toutes'], ...leads]}
          onChoose={(v) => change({ lead: v || undefined })}
        />
        <Select
          name="Type de graphe"
          id="type"
          value={filters.type ?? ''}
          options={[['', 'Tous'], ...types]}
          onChoose={(v) => change({ type: v || undefined })}
        />
        <Field name={`Taille des miniatures : ${size} px`} id="size">
          <input
            id="size"
            type="range"
            min={SIZE.min}
            max={SIZE.max}
            step={SIZE.step}
            value={size}
            onChange={(e) => setSize(Number(e.target.value))}
            className="h-8 w-56 accent-primary"
          />
        </Field>
        <p role="status" className="pb-1.5 text-sm text-muted-foreground">
          {all.length} image{all.length > 1 ? 's' : ''}
        </p>
      </div>
      {all.length === 0 && (
        <Message>
          {data.runs.length
            ? 'Aucune image ne correspond à ces filtres.'
            : 'Aucune image. Lancez « make images ».'}
        </Message>
      )}
      {runs.map((run) => (
        <section key={run.run_id} className="flex flex-col gap-3">
          <header>
            <h2 className="text-lg font-semibold">
              <Link
                to="/leads/$slug"
                params={{ slug: run.slug }}
                search={{ run: run.run_id }}
                className="hover:underline"
              >
                {run.title}
              </Link>
            </h2>
            <p className="text-xs text-muted-foreground">
              {[
                `Exécution ${run.run_id}`,
                formatDate(run.finished_at),
                describeParameters(run.parameters),
              ]
                .filter(Boolean)
                .join(' · ')}
            </p>
          </header>
          <div className="grid gap-3" style={{ gridTemplateColumns: columns }}>
            {run.images.map((image) => (
              <button
                key={image.file}
                type="button"
                title={`${image.title} · ${NAMES[image.type]}`}
                onClick={() => change({ image: image.file })}
                className="flex min-w-0 cursor-zoom-in flex-col gap-1 rounded-md border p-1.5 text-left outline-none hover:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
              >
                <img
                  loading="lazy"
                  src={url(image)}
                  alt=""
                  className="aspect-2/1 w-full rounded-sm bg-white object-contain"
                />
                <span className="w-full truncate text-xs">{image.title}</span>
                <span className="w-full truncate text-xs text-muted-foreground">
                  {NAMES[image.type]}
                </span>
              </button>
            ))}
          </div>
        </section>
      ))}
      {open >= 0 && (
        <Viewer
          shown={all[open]}
          position={`${open + 1} / ${all.length}`}
          url={url(all[open].image)}
          onStep={(step) =>
            change({ image: all[(open + step + all.length) % all.length].image.file })
          }
          onClose={() => change({ image: undefined })}
        />
      )}
    </div>
  )
}
