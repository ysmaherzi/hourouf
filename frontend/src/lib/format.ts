const standard = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 4 })
const integer = new Intl.NumberFormat('fr-FR')
const scientific = new Intl.NumberFormat('fr-FR', {
  notation: 'scientific',
  maximumSignificantDigits: 3,
})

export function formatNumber(v: number | null | undefined, unit?: string | null): string {
  if (v == null) return '–'
  const text = Number.isInteger(v)
    ? integer.format(v)
    : Math.abs(v) < 0.001
      ? scientific.format(v)
      : standard.format(v)
  return unit ? `${text} ${unit}` : text
}

const clock = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'medium' })
export const formatDate = (iso: string | null | undefined) =>
  iso ? clock.format(new Date(iso)) : '–'

export function formatDuration(start?: string | null, end?: string | null): string {
  if (!start || !end) return '–'
  return `${formatNumber((Date.parse(end) - Date.parse(start)) / 1000)} s`
}

/** French labels of the identifiers stored in English. */
const LABELS: Record<string, string> = {
  // Families and origins
  frequency: 'Fréquence',
  phonetics: 'Phonétique',
  spelling: 'Graphie',
  structure: 'Structure',
  text: 'Texte',
  exploration: 'Exploration',
  nature: 'Nature',
  checksum: 'Somme de contrôle',
  literature: 'Littérature',
  user: 'Utilisateur',
  // Parameters
  letter: 'Lettre',
  draws: 'Tirages',
  surah: 'Sourate',
  verses: 'Versets',
  min_letters: 'Lettres minimum',
  min_surahs: 'Sourates minimum',
  every_convention: 'Toutes les conventions',
  trials: 'Essais',
  max_modulus: 'Modulo maximum',
  group: 'Groupe',
  feature: 'Propriété',
  // Measures
  p_value: 'p-valeur',
  effect: 'Effet',
  rate_surah_50: 'Taux sourate 50',
  surahs_involved: 'Sourates concernées',
  max_ratio: 'Rapport maximum',
  length_deviation_correlation: 'Corrélation longueur-écart',
  distinct_letters: 'Lettres distinctes',
  distinct_pairs: 'Paires distinctes',
  min_count: 'Compte minimum',
  max_count: 'Compte maximum',
  conventions: 'Conventions',
  max_share: 'Part maximum',
  links_found: 'Liaisons significatives',
  best_score: 'Meilleur score',
  score_needed: 'Score nécessaire',
  p_corrected: 'p corrigée minimum',
  tests: 'Tests',
  groups: 'Groupes',
  properties: 'Propriétés',
  surahs_compared: 'Sourates comparées',
  false_alarms: 'Fausses alertes',
  trials_without_link: 'Essais sans liaison',
  score: 'Score',
  p_letters_moved: 'p, lettres déplacées',
  p_random_lists: 'p, listes inventées',
  p_constants_moved: 'p, constantes déplacées',
  p_openings_exchanged: 'p, ouvertures échangées',
  p_text_replaced: 'p, texte remplacé',
  p_modulus_19: 'p, modulo 19 seul',
  false_alarms_values: 'Fausses alertes, valeurs',
  false_alarms_bits: 'Fausses alertes, bits',
  numbers: 'Nombres',
  constants: 'Constantes',
  false_alarms_surahs: 'Fausses alertes, sourates',
  false_alarms_surahs_moved_only: 'Fausses alertes, sourates, lettres déplacées seules',
  false_alarms_letters: 'Fausses alertes, lettres',
  false_alarms_letters_moved_only: 'Fausses alertes, lettres, lettres déplacées seules',
  mean_in_group: 'Moyenne dans le groupe',
  mean_elsewhere: 'Moyenne ailleurs',
  pairs: 'Couples sourate-lettre',
  pairs_above_average: 'Couples au-dessus de la moyenne',
  map_share: 'Différences montrées par la carte',
  p_halves: 'p, moitié de chaque classe',
  p_properties: 'p, propriétés des lettres',
  false_alarms_own: 'Fausses alertes, lettres propres',
  false_alarms_similarity: 'Fausses alertes, ressemblance',
  p_length: 'p, longueur seule',
  p_length_and_period: 'p, longueur, période et révélation',
  score_by_chance: 'Score au hasard',
  p_among_all: 'p, parmi toutes les sourates',
  p_among_own: 'p, parmi les 29 sourates',
  phrases: 'Formules différentes',
  occurrences: 'Suites trouvées',
  letter_pairs: 'Couples de lettres',
  p_one_per_shape: 'p, une lettre par tracé',
  p_undotted: 'p, lettre sans points',
  shapes_covered: 'Tracés couverts, lettre isolée',
  shapes_covered_inside: 'Tracés couverts, milieu de mot',
  false_alarms_order: 'Fausses alertes, ordre du recueil',
  false_alarms_phrases: 'Fausses alertes, formules',
  false_alarms_rhyme: 'Fausses alertes, rime',
  false_alarms_acronyms: 'Fausses alertes, acronymes',
  worst_p_order: 'p la moins favorable, ordre du recueil',
  worst_p_phrases: 'p la moins favorable, formules',
  worst_p_rhyme: 'p la moins favorable, rime',
  worst_p_ranks: 'p la moins favorable, ordre interne',
  // Revelation periods
  meccan: 'Mecquoise',
  medinan: 'Médinoise',
}

/** A name without a French label is shown as is: "new_measure" → "New measure" */
export function label(name: string): string {
  if (Object.hasOwn(LABELS, name)) return LABELS[name]
  const text = name.replaceAll('_', ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** Parameters of a run, without the convention, which is shown separately. */
export function describeParameters(parameters: Record<string, unknown>): string {
  return Object.entries(parameters)
    .filter(([name]) => name !== 'convention')
    .map(([name, v]) => `${label(name)} : ${v}`)
    .join(' · ')
}

export const STATUSES = { proposed: 'Proposée', kept: 'Retenue', rejected: 'Écartée' }
