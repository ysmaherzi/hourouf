import { useQueries } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { Fragment } from 'react'
import { requetes, type ResultatDe } from '@/api/client'
import { Attente } from '@/composants/divers'

type Props = { donnees: ResultatDe<'passages'>['donnees'] }

export function Passages({ donnees }: Props) {
  // Une requête par texte : une piste peut citer plusieurs graphies.
  const textes = [...new Set(donnees.passages.map((p) => p.texte))]
  const reponses = useQueries({
    queries: textes.map((texte) => {
      const refs = donnees.passages.filter((p) => p.texte === texte)
      return requetes.passages(texte, refs.map((p) => `${p.sourate}:${p.verset}`).join(','))
    }),
  })
  const enDefaut = reponses.find((r) => !r.data)
  if (enDefaut) return <Attente erreur={enDefaut.error} />
  const versets = new Map(
    reponses.flatMap((r) => r.data!.map((v) => [`${v.texte} ${v.sourate}:${v.verset}`, v] as const)),
  )
  return (
    <ol className="divide-y">
      {donnees.passages.map((p, i) => (
        <li key={i} className="flex items-baseline gap-4 py-2">
          <Link
            to="/corpus/$sourate"
            params={{ sourate: String(p.sourate) }}
            hash={`v${p.verset}`}
            className="shrink-0 text-xs text-muted-foreground tabular-nums hover:underline"
          >
            {p.sourate}:{p.verset}
          </Link>
          <p dir="rtl" lang="ar" className="coran grow text-xl">
            {versets.get(`${p.texte} ${p.sourate}:${p.verset}`)?.mots.map((m) => (
              <Fragment key={m.position}>
                <span className={p.mots.includes(m.position) ? 'surligne' : undefined}>{m.forme}</span>{' '}
              </Fragment>
            ))}
          </p>
        </li>
      ))}
    </ol>
  )
}
