import { useSyncExternalStore } from 'react'

/** Palette validée (daltonisme et contraste), dans un ordre fixe. */
const CLAIR = {
  series: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'],
  texte: '#191919',
  secondaire: '#666666',
  grille: '#e6e6e6',
  surface: '#ffffff',
  sequence: ['#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'],
  divergence: ['#1757ac', '#6aabf1', '#efefef', '#f08a8a', '#b3282a'],
}
const SOMBRE: typeof CLAIR = {
  series: ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'],
  texte: '#efefef',
  secondaire: '#9c9c9c',
  grille: '#333333',
  surface: '#191919',
  sequence: ['#0e3d7e', '#1b64be', '#338ced', '#84b9f3', '#cce3fd'],
  divergence: ['#6aabf1', '#1757ac', '#383838', '#a83234', '#f08a8a'],
}
export type Theme = typeof CLAIR

const media = matchMedia('(prefers-color-scheme: dark)')

export function useTheme(): Theme {
  const sombre = useSyncExternalStore(
    (f) => {
      media.addEventListener('change', f)
      return () => media.removeEventListener('change', f)
    },
    () => media.matches,
  )
  return sombre ? SOMBRE : CLAIR
}
