const courant = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 4 })
const entier = new Intl.NumberFormat('fr-FR')
const scientifique = new Intl.NumberFormat('fr-FR', {
  notation: 'scientific',
  maximumSignificantDigits: 3,
})

export function nombre(v: number | null | undefined, unite?: string | null): string {
  if (v == null) return '–'
  const texte = Number.isInteger(v)
    ? entier.format(v)
    : Math.abs(v) < 0.001
      ? scientifique.format(v)
      : courant.format(v)
  return unite ? `${texte} ${unite}` : texte
}

const horloge = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'medium' })
export const date = (iso: string | null | undefined) => (iso ? horloge.format(new Date(iso)) : '–')

export function duree(debut?: string | null, fin?: string | null): string {
  if (!debut || !fin) return '–'
  return `${nombre((Date.parse(fin) - Date.parse(debut)) / 1000)} s`
}

// Les noms enregistrés sont sans accents ; on les rétablit à l'affichage.
const ACCENTS: Record<string, string> = {
  frequence: 'fréquence',
  phonetique: 'phonétique',
  concernees: 'concernées',
  correlation: 'corrélation',
  ecart: 'écart',
  ecarts: 'écarts',
  numero: 'numéro',
}

/** « taux_sourate_50 » → « Taux sourate 50 » */
export function libelle(nom: string): string {
  if (nom === 'p_valeur') return 'p-valeur'
  const texte = nom
    .split('_')
    .map((mot) => ACCENTS[mot] ?? mot)
    .join(' ')
  return texte.charAt(0).toUpperCase() + texte.slice(1)
}

export const STATUTS = { proposee: 'Proposée', retenue: 'Retenue', ecartee: 'Écartée' }
export const ORIGINES: Record<string, string> = {
  claude: 'Claude',
  litterature: 'Littérature',
  utilisateur: 'Utilisateur',
}
