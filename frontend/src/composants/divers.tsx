import { AlertCircle, CheckCircle2, Clock, Loader2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { STATUTS } from '@/lib/format'
import { Badge } from '@/ui/badge'
import { Label } from '@/ui/label'
import { NativeSelect, NativeSelectOption } from '@/ui/native-select'

const ETATS = {
  en_attente: { texte: 'En attente', icone: Clock, classe: '' },
  en_cours: { texte: 'En cours', icone: Loader2, classe: 'animate-spin' },
  terminee: { texte: 'Terminée', icone: CheckCircle2, classe: 'text-[#0aac23]' },
  erreur: { texte: 'Erreur', icone: AlertCircle, classe: 'text-destructive' },
}

export function Etat({ etat }: { etat: keyof typeof ETATS }) {
  const { texte, icone: Icone, classe } = ETATS[etat]
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <Icone className={`size-4 ${classe}`} aria-hidden />
      {texte}
    </span>
  )
}

export function Statut({ statut }: { statut: keyof typeof STATUTS }) {
  const variante = { proposee: 'outline', retenue: 'default', ecartee: 'secondary' } as const
  return <Badge variant={variante[statut]}>{STATUTS[statut]}</Badge>
}

export function Champ({ nom, id, children }: { nom: string; id: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {nom}
      </Label>
      {children}
    </div>
  )
}

type ChoixProps<V extends string> = {
  nom: string
  id: string
  valeur: V
  options: readonly (readonly [V, string])[]
  surChoix: (v: V) => void
}

export function Choix<V extends string>({ nom, id, valeur, options, surChoix }: ChoixProps<V>) {
  return (
    <Champ nom={nom} id={id}>
      <NativeSelect id={id} value={valeur} onChange={(e) => surChoix(e.target.value as V)}>
        {options.map(([v, texte]) => (
          <NativeSelectOption key={v} value={v}>
            {texte}
          </NativeSelectOption>
        ))}
      </NativeSelect>
    </Champ>
  )
}

export function Message({ children, erreur }: { children: ReactNode; erreur?: boolean }) {
  return (
    <p
      role={erreur ? 'alert' : undefined}
      className={`py-10 text-center text-sm ${erreur ? 'text-destructive' : 'text-muted-foreground'}`}
    >
      {children}
    </p>
  )
}

/** Attente ou erreur d'une requête sans données. */
export function Attente({ erreur }: { erreur: Error | null }) {
  return erreur ? <Message erreur>{erreur.message}</Message> : <Message>Chargement…</Message>
}
