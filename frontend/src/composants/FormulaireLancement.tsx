import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Play } from 'lucide-react'
import { useState } from 'react'
import { lancer, type ExecutionResume, type Parametres, type PisteDetail } from '@/api/client'
import { libelle } from '@/lib/format'
import { Button } from '@/ui/button'
import { Checkbox } from '@/ui/checkbox'
import { Input } from '@/ui/input'
import { ChoixConvention } from './ChoixConvention'
import { Champ } from './divers'

type Props = { piste: PisteDetail; surLancement: (e: ExecutionResume) => void }

export function FormulaireLancement({ piste, surLancement }: Props) {
  const client = useQueryClient()
  // Champs de texte tels que saisis ; convertis au lancement selon la valeur par défaut.
  const [saisies, setSaisies] = useState<Parametres>({})
  const [convention, setConvention] = useState<string>()
  const [graine, setGraine] = useState('')

  const { mutate, isPending, error } = useMutation({
    mutationFn: () => {
      const parametres: Parametres = {}
      for (const [nom, defaut] of Object.entries(piste.parametres)) {
        const v = saisies[nom] ?? defaut
        parametres[nom] = typeof defaut === 'number' ? Number(v) : v
      }
      if (convention) parametres.convention = convention
      return lancer(piste.slug, { parametres, graine: graine ? Number(graine) : undefined })
    },
    onSuccess: async (execution) => {
      await client.invalidateQueries({ queryKey: ['piste', piste.slug] })
      void client.invalidateQueries({ queryKey: ['pistes'] })
      surLancement(execution)
    },
  })

  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(e) => {
        e.preventDefault()
        mutate()
      }}
    >
      <div className="flex flex-wrap items-end gap-3">
        {Object.entries(piste.parametres).map(([nom, defaut]) => {
          const id = `param-${nom}`
          const valeur = saisies[nom] ?? defaut
          const changer = (v: string | boolean) => setSaisies((s) => ({ ...s, [nom]: v }))
          return (
            <Champ key={nom} nom={libelle(nom)} id={id}>
              {typeof defaut === 'boolean' ? (
                <Checkbox id={id} checked={Boolean(valeur)} onCheckedChange={(v) => changer(v === true)} />
              ) : (
                <Input
                  id={id}
                  className="w-32"
                  required
                  type={typeof defaut === 'number' ? 'number' : 'text'}
                  step={Number.isInteger(defaut) ? 1 : 'any'}
                  value={String(valeur)}
                  onChange={(e) => changer(e.target.value)}
                />
              )}
            </Champ>
          )
        })}
        <Champ nom="Graine aléatoire" id="graine">
          <Input
            id="graine"
            className="w-36"
            type="number"
            min={0}
            step={1}
            placeholder="Au hasard"
            value={graine}
            onChange={(e) => setGraine(e.target.value)}
          />
        </Champ>
      </div>
      <ChoixConvention valeur={convention} surChoix={setConvention} />
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={isPending}>
          <Play /> Lancer
        </Button>
        {error && (
          <span role="alert" className="text-sm text-destructive">
            {error.message}
          </span>
        )}
      </div>
    </form>
  )
}
