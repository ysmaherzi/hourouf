import { queryOptions } from '@tanstack/react-query'
import type { components } from './types'

type S = components['schemas']
export type LeadSummary = S['LeadSummary']
export type LeadDetail = S['LeadDetail']
export type RunSummary = S['RunSummary']
export type RunDetail = S['RunDetail']
export type Result = RunDetail['results'][number]
export type ResultOf<F extends Result['format']> = Extract<Result, { format: F }>
export type Chart = S['ChartOut']
export type ChartType = Chart['type']
export type Options = S['ChartOptions']
export type Convention = S['ConventionOut']
export type Rules = S['Rules']
export type Parameters = LeadDetail['parameters']
export type ComparisonRow = S['ComparisonRow']

async function call<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init).catch(() => {
    throw new Error('The API is not responding.')
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail
    throw new Error(
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join('; ')
          : `The API is not responding properly (${response.status}).`,
    )
  }
  return response.json()
}

const inProgress = (r?: { state: string } | null) =>
  r?.state === 'pending' || r?.state === 'running'

export const queries = {
  status: queryOptions({
    queryKey: ['status'],
    queryFn: () => call<S['ToolStatus']>('/api/status'),
    refetchInterval: 3000,
  }),
  // Also refreshed when idle: a lead can be added or launched outside the site.
  leads: queryOptions({
    queryKey: ['leads'],
    queryFn: () => call<LeadSummary[]>('/api/leads'),
    refetchInterval: (q) => (q.state.data?.some((l) => inProgress(l.latest)) ? 1000 : 5000),
  }),
  lead: (slug: string) =>
    queryOptions({
      queryKey: ['lead', slug],
      queryFn: () => call<LeadDetail>(`/api/leads/${encodeURIComponent(slug)}`),
      refetchInterval: (q) => (q.state.data?.runs.some(inProgress) ? 1000 : 5000),
    }),
  run: (id: number) =>
    queryOptions({
      queryKey: ['run', id],
      queryFn: () => call<RunDetail>(`/api/runs/${id}`),
      staleTime: Infinity, // a completed run never changes
    }),
  measureNames: queryOptions({
    queryKey: ['measures'],
    queryFn: () => call<string[]>('/api/measures'),
  }),
  measure: (name: string) =>
    queryOptions({
      queryKey: ['measures', name],
      queryFn: () => call<ComparisonRow[]>(`/api/measures/${encodeURIComponent(name)}`),
    }),
  conventions: queryOptions({
    queryKey: ['conventions'],
    queryFn: () => call<Convention[]>('/api/conventions'),
    staleTime: Infinity,
  }),
  surahs: queryOptions({
    queryKey: ['surahs'],
    queryFn: () => call<S['SurahOut'][]>('/api/surahs'),
    staleTime: Infinity,
  }),
  surah: (number: number, convention?: string, letters = '') =>
    queryOptions({
      queryKey: ['surah', number, convention, letters],
      queryFn: () => {
        const q = new URLSearchParams({ letters })
        if (convention) q.set('convention', convention)
        return call<S['SurahPage']>(`/api/corpus/${number}?${q}`)
      },
      placeholderData: (previous) => (previous?.surah.number === number ? previous : undefined),
    }),
  passages: (text: string, refs: string) =>
    queryOptions({
      queryKey: ['passages', text, refs],
      queryFn: () => call<S['PassageOut'][]>(`/api/passages?${new URLSearchParams({ text, refs })}`),
      staleTime: Infinity,
    }),
}

export const launch = (slug: string, body: { parameters: Parameters; seed?: number }) =>
  call<RunSummary>(`/api/leads/${encodeURIComponent(slug)}/runs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
