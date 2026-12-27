import { AlertCircle, CheckCircle2, Clock, Loader2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { STATUSES } from '@/lib/format'
import { Badge } from '@/ui/badge'
import { Label } from '@/ui/label'
import { NativeSelect, NativeSelectOption } from '@/ui/native-select'

const STATES = {
  pending: { text: 'En attente', icon: Clock, className: '' },
  running: { text: 'En cours', icon: Loader2, className: 'animate-spin' },
  done: { text: 'Terminée', icon: CheckCircle2, className: 'text-[#0aac23]' },
  error: { text: 'Erreur', icon: AlertCircle, className: 'text-destructive' },
}

export function RunState({ state }: { state: keyof typeof STATES }) {
  const { text, icon: Icon, className } = STATES[state]
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <Icon className={`size-4 ${className}`} aria-hidden />
      {text}
    </span>
  )
}

export function LeadStatus({ status }: { status: keyof typeof STATUSES }) {
  const variants = { proposed: 'outline', kept: 'default', rejected: 'secondary' } as const
  return <Badge variant={variants[status]}>{STATUSES[status]}</Badge>
}

export function Field({ name, id, children }: { name: string; id: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {name}
      </Label>
      {children}
    </div>
  )
}

type SelectProps<V extends string> = {
  name: string
  id: string
  value: V
  options: readonly (readonly [V, string])[]
  onChoose: (v: V) => void
}

export function Select<V extends string>({ name, id, value, options, onChoose }: SelectProps<V>) {
  return (
    <Field name={name} id={id}>
      <NativeSelect id={id} value={value} onChange={(e) => onChoose(e.target.value as V)}>
        {options.map(([v, text]) => (
          <NativeSelectOption key={v} value={v}>
            {text}
          </NativeSelectOption>
        ))}
      </NativeSelect>
    </Field>
  )
}

export function Message({ children, error }: { children: ReactNode; error?: boolean }) {
  return (
    <p
      role={error ? 'alert' : undefined}
      className={`py-10 text-center text-sm ${error ? 'text-destructive' : 'text-muted-foreground'}`}
    >
      {children}
    </p>
  )
}

/** A query without data: still loading, or failed. */
export function Waiting({ error }: { error: Error | null }) {
  return error ? <Message error>{error.message}</Message> : <Message>Chargement…</Message>
}
