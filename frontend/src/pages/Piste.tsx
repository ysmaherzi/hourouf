import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import Markdown from 'react-markdown'
import { requetes, type ExecutionResume } from '@/api/client'
import { NomConvention } from '@/composants/ChoixConvention'
import { Attente, Etat, Message, Statut } from '@/composants/divers'
import { FormulaireLancement } from '@/composants/FormulaireLancement'
import { TableTriable } from '@/composants/TableTriable'
import { CarteGraphique } from '@/graphiques'
import { date, duree, libelle, nombre, ORIGINES } from '@/lib/format'
import { Card, CardContent, CardHeader, CardTitle } from '@/ui/card'

const route = getRouteApi('/pistes/$slug')

const parametresTexte = (e: ExecutionResume) =>
  Object.entries(e.parametres)
    .filter(([nom]) => nom !== 'convention')
    .map(([nom, v]) => `${libelle(nom)} : ${v}`)
    .join(' · ')

function Resultats({ resume }: { resume: ExecutionResume }) {
  const termine = resume.etat === 'terminee'
  const { data, error } = useQuery({ ...requetes.execution(resume.id), enabled: termine })
  if (resume.etat === 'erreur')
    return (
      <Card>
        <CardHeader>
          <CardTitle>
            <Etat etat="erreur" />
          </CardTitle>
        </CardHeader>
        <CardContent>
          <pre className="overflow-x-auto text-xs">{resume.erreur}</pre>
        </CardContent>
      </Card>
    )
  if (!termine)
    return (
      <Message>
        <Etat etat={resume.etat} />
      </Message>
    )
  if (!data) return <Attente erreur={error} />

  const principale = String(resume.parametres.convention)
  return (
    <>
      <p className="text-sm text-muted-foreground">
        Exécution {data.id}, {date(data.fin)}. <NomConvention code={principale} />
      </p>
      {data.mesures.length > 0 && (
        <dl className="flex flex-wrap gap-x-10 gap-y-4">
          {data.mesures.map((m, i) => (
            <div key={i}>
              <dt className="text-xs text-muted-foreground">
                <Link to="/comparer" search={{ mesure: m.nom }} className="hover:underline">
                  {libelle(m.nom)}
                </Link>
              </dt>
              <dd className="text-2xl font-semibold">{nombre(m.valeur, m.unite)}</dd>
              {m.convention !== principale && (
                <dd className="text-xs text-muted-foreground"><NomConvention code={m.convention} /></dd>
              )}
            </div>
          ))}
        </dl>
      )}
      {data.resultats.flatMap((r) =>
        r.graphiques.map((g) => <CarteGraphique key={g.id} resultat={r} graphique={g} />),
      )}
    </>
  )
}

export function Piste() {
  const { slug } = route.useParams()
  const { execution } = route.useSearch()
  const naviguer = route.useNavigate()
  const { data: piste, error } = useQuery(requetes.piste(slug))
  if (!piste) return <Attente erreur={error} />
  const choisie = piste.executions.find((e) => e.id === execution) ?? piste.executions[0]

  return (
    <>
      <header className="flex flex-col gap-2">
        <h1 className="text-2xl font-semibold">{piste.titre}</h1>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          <Statut statut={piste.statut} />
          {libelle(piste.famille)} · {ORIGINES[piste.origine] ?? piste.origine} · pistes/{piste.slug}.py
        </div>
      </header>
      <div className="markdown max-w-prose">
        <Markdown>{piste.hypothese}</Markdown>
      </div>
      {piste.conclusion && (
        <Card>
          <CardHeader>
            <CardTitle>Conclusion</CardTitle>
          </CardHeader>
          <CardContent className="markdown max-w-prose">
            <Markdown>{piste.conclusion}</Markdown>
          </CardContent>
        </Card>
      )}
      <Card>
        <CardHeader>
          <CardTitle>Nouveau calcul</CardTitle>
        </CardHeader>
        <CardContent>
          <FormulaireLancement
            key={slug}
            piste={piste}
            surLancement={(e) => void naviguer({ search: { execution: e.id } })}
          />
        </CardContent>
      </Card>
      {choisie ? (
        <Resultats key={choisie.id} resume={choisie} />
      ) : (
        <Message>Cette piste n'a pas encore été calculée.</Message>
      )}
      {piste.executions.length > 0 && (
        <section className="flex flex-col gap-2">
          <h2 className="text-lg font-semibold">Historique</h2>
          <TableTriable
            lignes={piste.executions}
            colonnes={[
              {
                id: 'id',
                titre: 'Exécution',
                valeur: (e) => e.id,
                rendu: (e) => (
                  <Link
                    to="/pistes/$slug"
                    params={{ slug }}
                    search={{ execution: e.id }}
                    className={`hover:underline ${e.id === choisie?.id ? 'font-semibold' : ''}`}
                  >
                    {e.id}
                    {e.id === choisie?.id && ' (affichée)'}
                  </Link>
                ),
              },
              { id: 'etat', titre: 'État', valeur: (e) => e.etat, rendu: (e) => <Etat etat={e.etat} /> },
              { id: 'date', titre: 'Demandée', valeur: (e) => e.demande_le, rendu: (e) => date(e.demande_le) },
              { id: 'duree', titre: 'Durée', valeur: (e) => e.fin && e.debut && Date.parse(e.fin) - Date.parse(e.debut), rendu: (e) => duree(e.debut, e.fin), nombre: true },
              { id: 'parametres', titre: 'Paramètres', valeur: (e) => parametresTexte(e) || null },
              { id: 'convention', titre: 'Convention', valeur: (e) => String(e.parametres.convention), rendu: (e) => <NomConvention code={String(e.parametres.convention)} /> },
              { id: 'graine', titre: 'Graine', valeur: (e) => e.graine, nombre: true },
              { id: 'commit', titre: 'Code', valeur: (e) => e.commit_git && e.commit_git.slice(0, 7) + (e.commit_git.endsWith('+') ? '+' : '') },
            ]}
          />
        </section>
      )}
    </>
  )
}
