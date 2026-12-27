import { useSyncExternalStore } from 'react'
import { DARK, LIGHT, type Theme } from './palette'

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
