import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Play } from 'lucide-react'
import { useState } from 'react'
import { launch, type LeadDetail, type Parameters, type RunSummary } from '@/api/client'
import { label } from '@/lib/format'
import { Button } from '@/ui/button'
import { Checkbox } from '@/ui/checkbox'
import { Input } from '@/ui/input'
import { Field } from './common'
import { ConventionPicker } from './ConventionPicker'

type Props = { lead: LeadDetail; onLaunch: (r: RunSummary) => void }

export function LaunchForm({ lead, onLaunch }: Props) {
  const client = useQueryClient()
  // Text fields as typed; converted at launch according to the default value.
  const [inputs, setInputs] = useState<Parameters>({})
  const [convention, setConvention] = useState<string>()
  const [seed, setSeed] = useState('')

  const { mutate, isPending, error } = useMutation({
    mutationFn: () => {
      const parameters: Parameters = {}
      for (const [name, defaultValue] of Object.entries(lead.parameters)) {
        const v = inputs[name] ?? defaultValue
        parameters[name] = typeof defaultValue === 'number' ? Number(v) : v
      }
      if (convention) parameters.convention = convention
      return launch(lead.slug, { parameters, seed: seed ? Number(seed) : undefined })
    },
    onSuccess: async (run) => {
      await client.invalidateQueries({ queryKey: ['lead', lead.slug] })
      void client.invalidateQueries({ queryKey: ['leads'] })
      onLaunch(run)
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
        {Object.entries(lead.parameters).map(([name, defaultValue]) => {
          const id = `param-${name}`
          const value = inputs[name] ?? defaultValue
          const change = (v: string | boolean) => setInputs((s) => ({ ...s, [name]: v }))
          return (
            <Field key={name} name={label(name)} id={id}>
              {typeof defaultValue === 'boolean' ? (
                <Checkbox
                  id={id}
                  checked={Boolean(value)}
                  onCheckedChange={(v) => change(v === true)}
                />
              ) : (
                <Input
                  id={id}
                  className="w-32"
                  required
                  type={typeof defaultValue === 'number' ? 'number' : 'text'}
                  step={Number.isInteger(defaultValue) ? 1 : 'any'}
                  value={String(value)}
                  onChange={(e) => change(e.target.value)}
                />
              )}
            </Field>
          )
        })}
        <Field name="Graine aléatoire" id="seed">
          <Input
            id="seed"
            className="w-36"
            type="number"
            min={0}
            step={1}
            placeholder="Au hasard"
            value={seed}
            onChange={(e) => setSeed(e.target.value)}
          />
        </Field>
      </div>
      <ConventionPicker value={convention} onChoose={setConvention} />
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
