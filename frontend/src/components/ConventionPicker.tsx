import { useQuery } from '@tanstack/react-query'
import { queries, type Convention, type Rules } from '@/api/client'
import { Select } from './common'

const TEXTS: Record<string, string> = {
  'hafs-uthmani': 'حفص، عثماني',
  'hafs-imlai': 'حفص، إملائي',
  warsh: 'ورش',
}
export const textName = (code: string) => TEXTS[code] ?? code

const HAMZA = [
  ['seat', 'Lettre qui la porte'],
  ['separate', 'Lettre à part (ء)'],
  ['alif', 'Comptée ا'],
] as const
const MARBUTA = [
  ['ta', 'Comptée ت'],
  ['ha', 'Comptée ه'],
] as const
const COUNTED = [
  ['no', 'Non comptée'],
  ['yes', 'Comptée'],
] as const

/** Isolates each part left to right: French word order, even when it starts in Arabic. */
const isolate = (part: string) => `\u2066${part}\u2069`

function summary(c: Convention): string {
  const { hamza, dagger_alif, ta_marbuta, basmala } = c.rules
  return [
    textName(c.text),
    `همزة : ${HAMZA.find(([v]) => v === hamza)![1].toLowerCase()}`,
    dagger_alif && 'ألف خنجرية comptée',
    ta_marbuta === 'ha' && 'ة comptée ه',
    basmala && 'بسملة comptée',
  ]
    .filter((part) => typeof part === 'string')
    .map(isolate)
    .join(' · ')
}

export function ConventionName({ code }: { code: string | null }) {
  const { data } = useQuery(queries.conventions)
  const c = data?.find((x) => x.code === code)
  return <span title={code ?? undefined}>{c ? summary(c) : (code ?? '–')}</span>
}

type Props = { value?: string; onChoose: (code: string) => void }

export function ConventionPicker({ value, onChoose }: Props) {
  const { data: conventions = [] } = useQuery(queries.conventions)
  const current = conventions.find((c) => c.code === value) ?? conventions[0]
  if (!current) return null
  const { text, rules } = current
  const texts = [...new Set(conventions.map((c) => c.text))]
  const sameRules = (a: Rules, b: Rules) =>
    a.hamza === b.hamza && a.dagger_alif === b.dagger_alif && a.ta_marbuta === b.ta_marbuta

  function change(update: Partial<Rules>, newText = text) {
    const wanted = { ...rules, ...update }
    const close = conventions.filter((c) => c.text === newText && sameRules(c.rules, wanted))
    // A text without a separate basmala (Warsh) has no convention that counts it.
    onChoose((close.find((c) => c.rules.basmala === wanted.basmala) ?? close[0]).code)
  }
  const hasBasmala = conventions.some((c) => c.text === text && c.rules.basmala)

  return (
    <div className="flex flex-wrap gap-3">
      <Select
        name="Texte"
        id="conv-text"
        value={text}
        options={texts.map((t) => [t, textName(t)] as const)}
        onChoose={(t) => change({}, t)}
      />
      <Select
        name="همزة"
        id="conv-hamza"
        value={rules.hamza}
        options={HAMZA}
        onChoose={(hamza) => change({ hamza })}
      />
      <Select
        name="ألف خنجرية"
        id="conv-alif"
        value={rules.dagger_alif ? 'yes' : 'no'}
        options={COUNTED}
        onChoose={(v) => change({ dagger_alif: v === 'yes' })}
      />
      <Select
        name="تاء مربوطة"
        id="conv-marbuta"
        value={rules.ta_marbuta}
        options={MARBUTA}
        onChoose={(ta_marbuta) => change({ ta_marbuta })}
      />
      {hasBasmala && (
        <Select
          name="بسملة"
          id="conv-basmala"
          value={rules.basmala ? 'yes' : 'no'}
          options={COUNTED}
          onChoose={(v) => change({ basmala: v === 'yes' })}
        />
      )}
    </div>
  )
}
