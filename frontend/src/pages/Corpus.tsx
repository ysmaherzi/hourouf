import { useQuery } from '@tanstack/react-query'
import { getRouteApi } from '@tanstack/react-router'
import { useEffect, type ReactNode } from 'react'
import { queries } from '@/api/client'
import { Field, Select, Waiting } from '@/components/common'
import { ConventionPicker, textName } from '@/components/ConventionPicker'
import { formatNumber, label } from '@/lib/format'
import { Button } from '@/ui/button'

const route = getRouteApi('/corpus/$surah')
const MARK = /\p{M}/u

/** Highlights letters with their vowels, without breaking the joins between letters. */
function Highlighted({ text, positions }: { text: string; positions: number[] }) {
  const parts: ReactNode[] = []
  let end = 0
  for (const start of positions) {
    if (start < end) continue // dagger alif already taken with the letter that carries it
    let next = start + 1
    while (next < text.length && MARK.test(text[next])) next++
    if (start > end) parts.push(text.slice(end, start))
    parts.push(
      <span key={start} className="highlight">
        {text.slice(start, next)}
      </span>,
    )
    end = next
  }
  parts.push(text.slice(end))
  return parts
}

export function Corpus() {
  const { surah } = route.useParams()
  const { convention, letters } = route.useSearch()
  const navigate = route.useNavigate()
  const number = Number(surah)
  const { data: surahs } = useQuery(queries.surahs)
  const opening = surahs?.find((s) => s.number === number)?.opening ?? ''
  // Without an explicit choice, the opening letters of the surah are highlighted.
  const chosen = letters ?? opening
  const { data: page, error } = useQuery({
    ...queries.surah(number, convention, chosen),
    enabled: surahs !== undefined,
  })
  const change = (update: { convention?: string; letters?: string }) =>
    void navigate({ search: (previous) => ({ ...previous, ...update }), replace: true })

  const loaded = page !== undefined
  useEffect(() => {
    if (loaded && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView()
  }, [loaded, number])

  const toggle = (letter: string) =>
    change({
      letters: chosen.includes(letter) ? chosen.replaceAll(letter, '') : chosen + letter,
    })
  const basmala = page?.verses[0]?.basmala
  const total = page?.counts.reduce((sum, c) => sum + c.n, 0) ?? 0

  return (
    <>
      <div className="flex flex-wrap items-end gap-3">
        <Select
          name="Sourate"
          id="surah"
          value={surah}
          options={(surahs ?? []).map(
            (s) =>
              [
                String(s.number),
                `${s.number}. ${s.name_fr}${s.opening ? ` (${s.opening})` : ''}`,
              ] as const,
          )}
          onChoose={(s) =>
            void navigate({ params: { surah: s }, search: (p) => ({ ...p, letters: undefined }) })
          }
        />
        <ConventionPicker value={convention} onChoose={(c) => change({ convention: c })} />
      </div>
      {!page ? (
        <Waiting error={error} />
      ) : (
        <div className="grid items-start gap-8 lg:grid-cols-[1fr_19rem]">
          <article>
            <header className="mb-4 flex items-baseline justify-between gap-4">
              <h1 className="text-2xl font-semibold">
                {page.surah.number}. {page.surah.name_fr}
              </h1>
              <span dir="rtl" lang="ar" className="quran text-2xl">
                {page.surah.name_ar}
              </span>
            </header>
            <p className="mb-6 text-sm text-muted-foreground">
              {label(page.surah.period)} · {page.surah.revelation_order}ᵉ dans l'ordre de révélation ·{' '}
              {page.verses.length} versets
            </p>
            {basmala && (
              <p dir="rtl" lang="ar" className="quran mb-4 text-center text-2xl">
                <Highlighted text={basmala} positions={page.verses[0].basmala_highlights} />
              </p>
            )}
            <ol className="divide-y">
              {page.verses.map((v) => (
                <li
                  key={v.number}
                  id={`v${v.number}`}
                  className="flex scroll-mt-20 items-baseline gap-4 py-2 target:bg-muted"
                >
                  <span className="w-8 shrink-0 text-xs text-muted-foreground tabular-nums">
                    {v.number}
                  </span>
                  <p dir="rtl" lang="ar" className="quran grow text-2xl">
                    <Highlighted text={v.content} positions={v.highlights} />
                  </p>
                </li>
              ))}
            </ol>
            <p className="mt-6 text-xs text-muted-foreground">
              Texte : {textName(page.convention.split('.')[0])}, {page.source}, licence {page.license}.{' '}
              <a href={page.source_url} className="underline" target="_blank" rel="noreferrer">
                {page.source_url}
              </a>
            </p>
          </article>
          <aside className="flex flex-col gap-3 lg:sticky lg:top-20">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold">Lettres</h2>
              <span className="flex gap-1">
                {chosen && (
                  <Button size="xs" variant="ghost" onClick={() => change({ letters: '' })}>
                    Effacer
                  </Button>
                )}
                {opening && chosen !== opening && (
                  <Button size="xs" variant="ghost" onClick={() => change({ letters: undefined })}>
                    Ouverture
                  </Button>
                )}
              </span>
            </div>
            <Field name="Lettres surlignées" id="letters">
              <output id="letters" dir="rtl" lang="ar" className="min-h-7 text-lg">
                {[...chosen].join(' ') || '–'}
              </output>
            </Field>
            <ul className="grid grid-cols-4 gap-1.5">
              {page.counts.map((c) => (
                <li key={c.letter}>
                  <Button
                    variant={chosen.includes(c.letter) ? 'default' : 'outline'}
                    aria-pressed={chosen.includes(c.letter)}
                    title={`${formatNumber(total ? (100 * c.n) / total : 0)} % des lettres${c.n_opening ? `, dont ${c.n_opening} en ouverture` : ''}`}
                    className="h-auto w-full flex-col gap-0 py-1"
                    onClick={() => toggle(c.letter)}
                  >
                    <span lang="ar" className="text-lg leading-7">
                      {c.letter}
                    </span>
                    <span className="text-xs tabular-nums opacity-80">{formatNumber(c.n)}</span>
                  </Button>
                </li>
              ))}
            </ul>
            <p className="text-xs text-muted-foreground">
              {formatNumber(total)} lettres, ouverture comprise. Cliquez sur une lettre pour la surligner.
            </p>
          </aside>
        </div>
      )}
    </>
  )
}
