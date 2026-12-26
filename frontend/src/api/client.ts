import { queryOptions } from '@tanstack/react-query'
import type { components } from './types'

type S = components['schemas']
export type PisteResume = S['PisteResume']
export type PisteDetail = S['PisteDetail']
export type ExecutionResume = S['ExecutionResume']
export type ExecutionDetail = S['ExecutionDetail']
export type Resultat = ExecutionDetail['resultats'][number]
export type ResultatDe<F extends Resultat['format']> = Extract<Resultat, { format: F }>
export type GraphiqueLu = S['GraphiqueLu']
export type TypeGraphique = GraphiqueLu['type']
export type Options = S['OptionsGraphique']
export type Convention = S['ConventionLue']
export type Regles = S['Regles']
export type Parametres = PisteDetail['parametres']
export type LigneComparaison = S['LigneComparaison']

async function appeler<T>(url: string, init?: RequestInit): Promise<T> {
  const reponse = await fetch(url, init).catch(() => {
    throw new Error("L'API ne répond pas.")
  })
  if (!reponse.ok) {
    const corps = await reponse.json().catch(() => null)
    const detail = corps?.detail
    throw new Error(
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join(' ; ')
          : `L'API ne répond pas correctement (${reponse.status}).`,
    )
  }
  return reponse.json()
}

const enCalcul = (e?: { etat: string } | null) => e?.etat === 'en_attente' || e?.etat === 'en_cours'

export const requetes = {
  etat: queryOptions({
    queryKey: ['etat'],
    queryFn: () => appeler<S['EtatOutil']>('/api/etat'),
    refetchInterval: 3000,
  }),
  // Rafraîchie aussi au repos : une piste peut être ajoutée ou lancée hors du site.
  pistes: queryOptions({
    queryKey: ['pistes'],
    queryFn: () => appeler<PisteResume[]>('/api/pistes'),
    refetchInterval: (q) => (q.state.data?.some((p) => enCalcul(p.derniere)) ? 1000 : 5000),
  }),
  piste: (slug: string) =>
    queryOptions({
      queryKey: ['piste', slug],
      queryFn: () => appeler<PisteDetail>(`/api/pistes/${encodeURIComponent(slug)}`),
      refetchInterval: (q) => (q.state.data?.executions.some(enCalcul) ? 1000 : 5000),
    }),
  execution: (id: number) =>
    queryOptions({
      queryKey: ['execution', id],
      queryFn: () => appeler<ExecutionDetail>(`/api/executions/${id}`),
      staleTime: Infinity, // une exécution terminée ne change plus
    }),
  nomsMesures: queryOptions({
    queryKey: ['mesures'],
    queryFn: () => appeler<string[]>('/api/mesures'),
  }),
  mesure: (nom: string) =>
    queryOptions({
      queryKey: ['mesures', nom],
      queryFn: () => appeler<LigneComparaison[]>(`/api/mesures/${encodeURIComponent(nom)}`),
    }),
  conventions: queryOptions({
    queryKey: ['conventions'],
    queryFn: () => appeler<Convention[]>('/api/conventions'),
    staleTime: Infinity,
  }),
  sourates: queryOptions({
    queryKey: ['sourates'],
    queryFn: () => appeler<S['SourateLue'][]>('/api/sourates'),
    staleTime: Infinity,
  }),
  sourate: (numero: number, convention?: string, lettres = '') =>
    queryOptions({
      queryKey: ['sourate', numero, convention, lettres],
      queryFn: () => {
        const q = new URLSearchParams({ lettres })
        if (convention) q.set('convention', convention)
        return appeler<S['PageSourate']>(`/api/corpus/${numero}?${q}`)
      },
      placeholderData: (avant) => (avant?.sourate.numero === numero ? avant : undefined),
    }),
  passages: (texte: string, refs: string) =>
    queryOptions({
      queryKey: ['passages', texte, refs],
      queryFn: () =>
        appeler<S['PassageLu'][]>(`/api/passages?${new URLSearchParams({ texte, refs })}`),
      staleTime: Infinity,
    }),
}

export const lancer = (slug: string, corps: { parametres: Parametres; graine?: number }) =>
  appeler<ExecutionResume>(`/api/pistes/${encodeURIComponent(slug)}/executions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(corps),
  })
