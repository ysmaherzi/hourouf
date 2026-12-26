import { useQuery } from '@tanstack/react-query'
import { getRouteApi } from '@tanstack/react-router'
import { useEffect, type ReactNode } from 'react'
import { requetes } from '@/api/client'
import { ChoixConvention, nomTexte } from '@/composants/ChoixConvention'
import { Attente, Champ, Choix } from '@/composants/divers'
import { nombre } from '@/lib/format'
import { Button } from '@/ui/button'

const route = getRouteApi('/corpus/$sourate')
const SIGNE = /\p{M}/u

/** Surligne des lettres avec leurs voyelles, sans couper les ligatures entre lettres. */
function Surligne({ texte, positions }: { texte: string; positions: number[] }) {
  const morceaux: ReactNode[] = []
  let fin = 0
  for (const debut of positions) {
    if (debut < fin) continue // alif suscrit déjà pris avec la lettre qui le porte
    let suite = debut + 1
    while (suite < texte.length && SIGNE.test(texte[suite])) suite++
    if (debut > fin) morceaux.push(texte.slice(fin, debut))
    morceaux.push(
      <span key={debut} className="surligne">
        {texte.slice(debut, suite)}
      </span>,
    )
    fin = suite
  }
  morceaux.push(texte.slice(fin))
  return morceaux
}

export function Corpus() {
  const { sourate } = route.useParams()
  const { convention, lettres } = route.useSearch()
  const naviguer = route.useNavigate()
  const numero = Number(sourate)
  const { data: sourates } = useQuery(requetes.sourates)
  const ouverture = sourates?.find((s) => s.numero === numero)?.ouverture ?? ''
  // Sans choix explicite, on surligne les lettres d'ouverture de la sourate.
  const choisies = lettres ?? ouverture
  const { data: page, error } = useQuery({
    ...requetes.sourate(numero, convention, choisies),
    enabled: sourates !== undefined,
  })
  const changer = (maj: { convention?: string; lettres?: string }) =>
    void naviguer({ search: (avant) => ({ ...avant, ...maj }), replace: true })

  const chargee = page !== undefined
  useEffect(() => {
    if (chargee && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView()
  }, [chargee, numero])

  const basculer = (lettre: string) =>
    changer({
      lettres: choisies.includes(lettre) ? choisies.replaceAll(lettre, '') : choisies + lettre,
    })
  const basmala = page?.versets[0]?.basmala
  const total = page?.comptes.reduce((s, c) => s + c.n, 0) ?? 0

  return (
    <>
      <div className="flex flex-wrap items-end gap-3">
        <Choix
          nom="Sourate"
          id="sourate"
          valeur={sourate}
          options={(sourates ?? []).map(
            (s) =>
              [String(s.numero), `${s.numero}. ${s.nom_fr}${s.ouverture ? ` (${s.ouverture})` : ''}`] as const,
          )}
          surChoix={(s) =>
            void naviguer({ params: { sourate: s }, search: (a) => ({ ...a, lettres: undefined }) })
          }
        />
        <ChoixConvention valeur={convention} surChoix={(c) => changer({ convention: c })} />
      </div>
      {!page ? (
        <Attente erreur={error} />
      ) : (
        <div className="grid items-start gap-8 lg:grid-cols-[1fr_19rem]">
          <article>
            <header className="mb-4 flex items-baseline justify-between gap-4">
              <h1 className="text-2xl font-semibold">
                {page.sourate.numero}. {page.sourate.nom_fr}
              </h1>
              <span dir="rtl" lang="ar" className="coran text-2xl">
                {page.sourate.nom_ar}
              </span>
            </header>
            <p className="mb-6 text-sm text-muted-foreground">
              {page.sourate.periode === 'mecquoise' ? 'Mecquoise' : 'Médinoise'} ·{' '}
              {page.sourate.ordre_revelation}ᵉ dans l'ordre de révélation · {page.versets.length} versets
            </p>
            {basmala && (
              <p dir="rtl" lang="ar" className="coran mb-4 text-center text-2xl">
                <Surligne texte={basmala} positions={page.versets[0].surlignes_basmala} />
              </p>
            )}
            <ol className="divide-y">
              {page.versets.map((v) => (
                <li
                  key={v.numero}
                  id={`v${v.numero}`}
                  className="flex scroll-mt-20 items-baseline gap-4 py-2 target:bg-muted"
                >
                  <span className="w-8 shrink-0 text-xs text-muted-foreground tabular-nums">
                    {v.numero}
                  </span>
                  <p dir="rtl" lang="ar" className="coran grow text-2xl">
                    <Surligne texte={v.contenu} positions={v.surlignes} />
                  </p>
                </li>
              ))}
            </ol>
            <p className="mt-6 text-xs text-muted-foreground">
              Texte : {nomTexte(page.convention.split('.')[0])}, {page.source}, licence {page.licence}.{' '}
              <a href={page.source_url} className="underline" target="_blank" rel="noreferrer">
                {page.source_url}
              </a>
            </p>
          </article>
          <aside className="flex flex-col gap-3 lg:sticky lg:top-20">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold">Lettres</h2>
              <span className="flex gap-1">
                {choisies && (
                  <Button size="xs" variant="ghost" onClick={() => changer({ lettres: '' })}>
                    Effacer
                  </Button>
                )}
                {ouverture && choisies !== ouverture && (
                  <Button size="xs" variant="ghost" onClick={() => changer({ lettres: undefined })}>
                    Ouverture
                  </Button>
                )}
              </span>
            </div>
            <Champ nom="Lettres surlignées" id="lettres">
              <output id="lettres" dir="rtl" lang="ar" className="min-h-7 text-lg">
                {[...choisies].join(' ') || '–'}
              </output>
            </Champ>
            <ul className="grid grid-cols-4 gap-1.5">
              {page.comptes.map((c) => (
                <li key={c.lettre}>
                  <Button
                    variant={choisies.includes(c.lettre) ? 'default' : 'outline'}
                    aria-pressed={choisies.includes(c.lettre)}
                    title={`${nombre(total ? (100 * c.n) / total : 0)} % des lettres${c.n_ouverture ? `, dont ${c.n_ouverture} en ouverture` : ''}`}
                    className="h-auto w-full flex-col gap-0 py-1"
                    onClick={() => basculer(c.lettre)}
                  >
                    <span lang="ar" className="text-lg leading-7">
                      {c.lettre}
                    </span>
                    <span className="text-xs tabular-nums opacity-80">{nombre(c.n)}</span>
                  </Button>
                </li>
              ))}
            </ul>
            <p className="text-xs text-muted-foreground">
              {nombre(total)} lettres, ouverture comprise. Cliquez sur une lettre pour la surligner.
            </p>
          </aside>
        </div>
      )}
    </>
  )
}
