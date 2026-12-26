import { useQuery } from '@tanstack/react-query'
import { getRouteApi, Link } from '@tanstack/react-router'
import { requetes, type PisteResume } from '@/api/client'
import { Attente, Champ, Choix, Etat, Statut } from '@/composants/divers'
import { TableTriable, type Colonne } from '@/composants/TableTriable'
import { date, libelle, nombre, ORIGINES, STATUTS } from '@/lib/format'
import { Input } from '@/ui/input'

const route = getRouteApi('/')

export function Pistes() {
  const { data, error } = useQuery(requetes.pistes)
  const filtres = route.useSearch()
  const naviguer = route.useNavigate()
  const changer = (maj: Partial<typeof filtres>) =>
    void naviguer({ search: (avant) => ({ ...avant, ...maj }), replace: true })
  if (!data) return <Attente erreur={error} />

  const familles = [...new Set(data.map((p) => p.famille))].sort()
  const noms = [...new Set(data.flatMap((p) => p.mesures.map((m) => m.nom)))].sort()
  const recherche = filtres.q?.toLowerCase() ?? ''
  const pistes = data.filter(
    (p) =>
      (!filtres.famille || p.famille === filtres.famille) &&
      (!filtres.statut || p.statut === filtres.statut) &&
      p.titre.toLowerCase().includes(recherche),
  )
  const mesure = (p: PisteResume) => p.mesures.find((m) => m.nom === filtres.mesure)

  const colonnes: Colonne<PisteResume>[] = [
    {
      id: 'titre',
      titre: 'Piste',
      valeur: (p) => p.titre,
      rendu: (p) => (
        <Link
          to="/pistes/$slug"
          params={{ slug: p.slug }}
          className="font-medium whitespace-normal hover:underline"
        >
          {p.titre}
        </Link>
      ),
    },
    { id: 'famille', titre: 'Famille', valeur: (p) => libelle(p.famille) },
    { id: 'origine', titre: 'Origine', valeur: (p) => ORIGINES[p.origine] ?? p.origine },
    {
      id: 'statut',
      titre: 'Statut',
      valeur: (p) => STATUTS[p.statut],
      rendu: (p) => <Statut statut={p.statut} />,
    },
    {
      id: 'calcul',
      titre: 'Dernier calcul',
      valeur: (p) => p.derniere?.demande_le,
      rendu: (p) =>
        p.derniere ? (
          <span className="flex items-center gap-2">
            <Etat etat={p.derniere.etat} />
            <span className="text-xs text-muted-foreground">{date(p.derniere.demande_le)}</span>
          </span>
        ) : (
          <span className="text-muted-foreground">Jamais lancée</span>
        ),
    },
  ]
  if (filtres.mesure)
    colonnes.push({
      id: 'mesure',
      titre: libelle(filtres.mesure),
      nombre: true,
      valeur: (p) => mesure(p)?.valeur,
      rendu: (p) => nombre(mesure(p)?.valeur, mesure(p)?.unite),
    })

  return (
    <>
      <h1 className="text-2xl font-semibold">Pistes</h1>
      <div className="flex flex-wrap items-end gap-3">
        <Champ nom="Recherche" id="q">
          <Input
            id="q"
            type="search"
            className="w-56"
            value={filtres.q ?? ''}
            onChange={(e) => changer({ q: e.target.value || undefined })}
          />
        </Champ>
        <Choix
          nom="Famille"
          id="famille"
          valeur={filtres.famille ?? ''}
          options={[['', 'Toutes'], ...familles.map((f) => [f, libelle(f)] as const)]}
          surChoix={(v) => changer({ famille: v || undefined })}
        />
        <Choix
          nom="Statut"
          id="statut"
          valeur={filtres.statut ?? ''}
          options={[['', 'Tous'], ...(Object.entries(STATUTS) as [keyof typeof STATUTS, string][])]}
          surChoix={(v) => changer({ statut: v || undefined })}
        />
        <Choix
          nom="Afficher une mesure"
          id="mesure"
          valeur={filtres.mesure ?? ''}
          options={[['', 'Aucune'], ...noms.map((n) => [n, libelle(n)] as const)]}
          surChoix={(v) =>
            changer(v ? { mesure: v, tri: 'mesure', desc: false } : { mesure: undefined, tri: undefined })
          }
        />
      </div>
      <TableTriable
        lignes={pistes}
        colonnes={colonnes}
        tri={
          filtres.tri && colonnes.some((c) => c.id === filtres.tri)
            ? { id: filtres.tri, desc: filtres.desc ?? false }
            : undefined
        }
        surTri={(tri) => changer({ tri: tri?.id, desc: tri?.desc || undefined })}
        vide={
          data.length
            ? 'Aucune piste ne correspond à ces filtres.'
            : 'Aucune piste. Le worker charge les fichiers de pistes/ quand il démarre.'
        }
      />
    </>
  )
}
