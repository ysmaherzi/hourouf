import { useState } from 'react'
import type { GraphiqueLu, Resultat, TypeGraphique } from '@/api/client'
import { Card, CardAction, CardContent, CardHeader, CardTitle } from '@/ui/card'
import { NativeSelect, NativeSelectOption } from '@/ui/native-select'
import { Chaleur } from './Chaleur'
import { Histogramme } from './Histogramme'
import { Nuage } from './Nuage'
import { Passages } from './Passages'
import { Reseau } from './Reseau'
import { Barres, Courbe, Radar } from './Serie'
import { enTableau, Tableau } from './Tableau'

const NOMS: Record<TypeGraphique, string> = {
  barres: 'Barres',
  courbe: 'Courbe',
  radar: 'Radar',
  histogramme: 'Histogramme',
  chaleur: 'Carte de chaleur',
  nuage: 'Nuage de points',
  reseau: 'Réseau',
  tableau: 'Tableau',
  passages: 'Versets',
}

type Props = { resultat: Resultat; graphique: GraphiqueLu }

function Contenu({ resultat: r, type, graphique }: Props & { type: TypeGraphique }) {
  const { options, titre } = graphique
  if (type === 'tableau') return <Tableau donnees={enTableau(r)} />
  switch (r.format) {
    case 'serie': {
      const Vue = type === 'courbe' ? Courbe : type === 'radar' ? Radar : Barres
      return <Vue donnees={r.donnees} options={options} titre={titre} />
    }
    case 'matrice': {
      if (type !== 'barres') return <Chaleur donnees={r.donnees} options={options} titre={titre} />
      const { lignes, colonnes, valeurs } = r.donnees
      const series = lignes.map((nom, i) => ({ nom, y: valeurs[i] }))
      // L'axe vertical des barres porte les valeurs, pas les lignes de la matrice.
      return <Barres donnees={{ x: colonnes, series }} options={{ ...options, axe_y: null }} titre={titre} />
    }
    case 'distribution':
      return <Histogramme donnees={r.donnees} options={options} titre={titre} />
    case 'points':
      return <Nuage donnees={r.donnees} options={options} titre={titre} />
    case 'reseau':
      return <Reseau donnees={r.donnees} options={options} titre={titre} />
    case 'passages':
      return <Passages donnees={r.donnees} />
    case 'tableau':
      return <Tableau donnees={r.donnees} />
  }
}

/** Types proposés. Au-delà de 8 séries, les couleurs ne se distinguent plus. */
function choixPossibles(r: Resultat): TypeGraphique[] {
  const types = r.types_possibles.filter(
    (t) => !(r.format === 'matrice' && t === 'barres' && r.donnees.lignes.length > 8),
  )
  return types.includes('tableau') ? types : [...types, 'tableau']
}

export function CarteGraphique({ resultat, graphique }: Props) {
  const [type, setType] = useState(graphique.type)
  const possibles = choixPossibles(resultat)
  return (
    <Card>
      <CardHeader>
        <CardTitle>{graphique.titre}</CardTitle>
        {possibles.length > 1 && (
          <CardAction>
            <NativeSelect
              size="sm"
              aria-label="Affichage"
              value={type}
              onChange={(e) => setType(e.target.value as TypeGraphique)}
            >
              {possibles.map((t) => (
                <NativeSelectOption key={t} value={t}>
                  {NOMS[t]}
                </NativeSelectOption>
              ))}
            </NativeSelect>
          </CardAction>
        )}
      </CardHeader>
      <CardContent>
        <Contenu resultat={resultat} type={type} graphique={graphique} />
      </CardContent>
    </Card>
  )
}
