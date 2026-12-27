import { useQueries } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { Fragment } from 'react'
import { queries, type ResultOf } from '@/api/client'
import { Waiting } from '@/components/common'

type Props = { data: ResultOf<'passages'>['data'] }

export function Passages({ data }: Props) {
  // One query per text: a lead may quote several spellings.
  const texts = [...new Set(data.passages.map((p) => p.text))]
  const responses = useQueries({
    queries: texts.map((text) => {
      const refs = data.passages.filter((p) => p.text === text)
      return queries.passages(text, refs.map((p) => `${p.surah}:${p.verse}`).join(','))
    }),
  })
  const missing = responses.find((r) => !r.data)
  if (missing) return <Waiting error={missing.error} />
  const verses = new Map(
    responses.flatMap((r) => r.data!.map((v) => [`${v.text} ${v.surah}:${v.verse}`, v] as const)),
  )
  return (
    <ol className="divide-y">
      {data.passages.map((p, i) => (
        <li key={i} className="flex items-baseline gap-4 py-2">
          <Link
            to="/corpus/$surah"
            params={{ surah: String(p.surah) }}
            hash={`v${p.verse}`}
            className="shrink-0 text-xs text-muted-foreground tabular-nums hover:underline"
          >
            {p.surah}:{p.verse}
          </Link>
          <p dir="rtl" lang="ar" className="quran grow text-xl">
            {verses.get(`${p.text} ${p.surah}:${p.verse}`)?.words.map((w) => (
              <Fragment key={w.position}>
                <span className={p.words.includes(w.position) ? 'highlight' : undefined}>
                  {w.form}
                </span>{' '}
              </Fragment>
            ))}
          </p>
        </li>
      ))}
    </ol>
  )
}
