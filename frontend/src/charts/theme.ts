import { useSyncExternalStore } from 'react'

/** Validated palette (colour blindness and contrast), in a fixed order. */
const LIGHT = {
  series: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'],
  text: '#191919',
  secondary: '#666666',
  grid: '#e6e6e6',
  surface: '#ffffff',
  sequential: ['#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'],
  diverging: ['#1757ac', '#6aabf1', '#efefef', '#f08a8a', '#b3282a'],
}
const DARK: typeof LIGHT = {
  series: ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'],
  text: '#efefef',
  secondary: '#9c9c9c',
  grid: '#333333',
  surface: '#191919',
  sequential: ['#0e3d7e', '#1b64be', '#338ced', '#84b9f3', '#cce3fd'],
  diverging: ['#6aabf1', '#1757ac', '#383838', '#a83234', '#f08a8a'],
}
export type Theme = typeof LIGHT

const media = matchMedia('(prefers-color-scheme: dark)')

export function useTheme(): Theme {
  const dark = useSyncExternalStore(
    (notify) => {
      media.addEventListener('change', notify)
      return () => media.removeEventListener('change', notify)
    },
    () => media.matches,
  )
  return dark ? DARK : LIGHT
}
