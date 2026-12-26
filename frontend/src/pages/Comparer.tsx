import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import { requetes, type LigneComparaison } from '@/api/client'
import { NomConvention } from '@/composants/ChoixConvention'
import { Attente, Choix, Message } from '@/composants/divers'
import { TableTriable } from '@/composants/TableTriable'
import { Barres } from '@/graphiques/Serie'
import { date, libelle, nombre } from '@/lib/format'
import { Card, CardContent, CardHeader, CardTitle } from '@/ui/card'

const route = getRouteApi('/comparer')

const parametres = (l: LigneComparaison) =>
  Object.entries(l.parametres)
    .filter(([nom]) => nom !== 'convention')
    .map(([nom, v]) => `${libelle(nom)} : ${v}`)
    .join(' · ')

function Comparaison({ nom, toutes }: { nom: string; toutes: boolean }) {
  const { data, error } = useQuery(requetes.mesure(nom))
  if (!data) return <Attente erreur={error} />
  const lignes = data.filter((l) => toutes || l.derniere)
  // Des unités différentes ne se comparent pas sur un même axe : un graphe par unité.
  const unites = [...new Set(lignes.map((l) => l.unite))]
  return (
    <>
      {unites.map((unite) => {
        const memes = lignes.filter((l) => l.unite === unite)
        return (
          <Card key={unite ?? ''}>
            <CardHeader>
              <CardTitle>
                {libelle(nom)}
                {unite && ` (${unite})`}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Barres
                titre={libelle(nom)}
                donnees={{
                  x: memes.map((l) => `${l.slug} #${l.execution_id}`),
                  series: [{ nom: libelle(nom), y: memes.map((l) => l.valeur) }],
                }}
                options={{ unite, empile: false }}
              />
            </CardContent>
          </Card>
        )
      })}
      <TableTriable
        lignes={lignes}
        colonnes={[
          {
            id: 'piste',
            titre: 'Piste',
            valeur: (l) => l.titre,
            rendu: (l) => (
              <Link
                to="/pistes/$slug"
                params={{ slug: l.slug }}
                search={{ execution: l.execution_id }}
                className="font-medium whitespace-normal hover:underline"
              >
                {l.titre}
              </Link>
            ),
          },
          { id: 'execution', titre: 'Exécution', valeur: (l) => l.execution_id, nombre: true },
          { id: 'valeur', titre: libelle(nom), valeur: (l) => l.valeur, rendu: (l) => nombre(l.valeur, l.unite), nombre: true },
          { id: 'parametres', titre: 'Paramètres', valeur: (l) => parametres(l) || null },
          { id: 'convention', titre: 'Convention', valeur: (l) => l.convention, rendu: (l) => <NomConvention code={l.convention} /> },
          { id: 'fin', titre: 'Calculée', valeur: (l) => l.fin, rendu: (l) => date(l.fin) },
        ]}
      />
    </>
  )
}

export function Comparer() {
  const { mesure, toutes } = route.useSearch()
  const naviguer = route.useNavigate()
  const { data: noms, error } = useQuery(requetes.nomsMesures)
  if (!noms) return <Attente erreur={error} />
  const choisie = mesure ?? noms[0]
  return (
    <>
      <h1 className="text-2xl font-semibold">Comparer</h1>
      {!choisie ? (
        <Message>Aucune mesure : lancez d'abord une piste.</Message>
      ) : (
        <>
          <div className="flex flex-wrap gap-3">
            <Choix
              nom="Mesure"
              id="mesure"
              valeur={choisie}
              options={noms.map((n) => [n, libelle(n)] as const)}
              surChoix={(v) => void naviguer({ search: (a) => ({ ...a, mesure: v }) })}
            />
            <Choix
              nom="Exécutions"
              id="toutes"
              valeur={toutes ? 'toutes' : 'dernieres'}
              options={[
                ['dernieres', 'La dernière de chaque piste'],
                ['toutes', 'Toutes'],
              ]}
              surChoix={(v) =>
                void naviguer({ search: (a) => ({ ...a, toutes: v === 'toutes' || undefined }) })
              }
            />
          </div>
          <Comparaison nom={choisie} toutes={toutes ?? false} />
        </>
      )}
    </>
  )
}
