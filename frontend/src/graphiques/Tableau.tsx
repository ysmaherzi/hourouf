import type { Resultat, ResultatDe } from '@/api/client'
import { TableTriable, type Colonne } from '@/composants/TableTriable'
import { nombre } from '@/lib/format'

type Donnees = ResultatDe<'tableau'>['donnees']
type Ligne = Donnees['lignes'][number]

export function Tableau({ donnees }: { donnees: Donnees }) {
  return (
    <div className="max-h-[32rem] overflow-y-auto">
      <TableTriable
        lignes={donnees.lignes}
        colonnes={donnees.colonnes.map((titre, i): Colonne<Ligne> => {
          const numerique = donnees.lignes.some((l) => typeof l[i] === 'number')
          return {
            id: `${i}`,
            titre,
            nombre: numerique,
            valeur: (l) => l[i],
            rendu: (l) => {
              const v = l[i]
              if (typeof v === 'number') return nombre(v)
              return typeof v === 'boolean' ? (v ? 'oui' : 'non') : (v ?? '–')
            },
          }
        })}
      />
    </div>
  )
}

/** Tout résultat peut aussi se lire en tableau. */
export function enTableau(r: Resultat): Donnees {
  switch (r.format) {
    case 'serie':
      return {
        colonnes: ['', ...r.donnees.series.map((s) => s.nom)],
        lignes: r.donnees.x.map((x, i) => [x, ...r.donnees.series.map((s) => s.y[i])]),
      }
    case 'distribution':
      return {
        colonnes: ['De', 'À', 'Effectif'],
        lignes: r.donnees.effectifs.map((n, i) => [r.donnees.bornes[i], r.donnees.bornes[i + 1], n]),
      }
    case 'matrice':
      return {
        colonnes: ['', ...r.donnees.colonnes],
        lignes: r.donnees.lignes.map((l, i) => [l, ...r.donnees.valeurs[i]]),
      }
    case 'points':
      return {
        colonnes: ['Étiquette', 'Groupe', 'x', 'y'],
        lignes: r.donnees.points.map((p) => [p.etiquette, p.groupe, p.x, p.y]),
      }
    case 'reseau':
      return {
        colonnes: ['De', 'À', 'Poids'],
        lignes: r.donnees.liens.map((l) => [l.source, l.cible, l.poids]),
      }
    case 'tableau':
      return r.donnees
    case 'passages':
      return {
        colonnes: ['Texte', 'Sourate', 'Verset', 'Mots surlignés'],
        lignes: r.donnees.passages.map((p) => [p.texte, p.sourate, p.verset, p.mots.length]),
      }
  }
}
