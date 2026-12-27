import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useState } from 'react'
import { launch, type FoundLink, type ResultOf } from '@/api/client'
import { Select } from '@/components/common'
import { SortableTable, type Column } from '@/components/SortableTable'
import { formatNumber, label } from '@/lib/format'
import { Button } from '@/ui/button'

const LEVEL = 0.05

export function Links({ data }: { data: ResultOf<'links'>['data'] }) {
  const [group, setGroup] = useState('')
  const [family, setFamily] = useState('')
  const client = useQueryClient()
  const navigate = useNavigate()
  const { mutate, isPending, error } = useMutation({
    mutationFn: (l: FoundLink) =>
      launch('link_detail', { parameters: { group: l.group, feature: l.feature } }),
    onSuccess: async (run) => {
      await client.invalidateQueries({ queryKey: ['lead', 'link_detail'] })
      void navigate({ to: '/leads/$slug', params: { slug: 'link_detail' }, search: { run: run.id } })
    },
  })

  const { links } = data
  const groups = new Map(links.map((l) => [l.group, l.group_label]))
  const families = [...new Set(links.map((l) => l.family))].sort()
  const shown = links.filter(
    (l) => (!group || l.group === group) && (!family || l.family === family),
  )
  const found = links.filter((l) => l.p_corrected <= LEVEL).length

  const columns: Column<FoundLink>[] = [
    { id: 'group', title: 'Groupe', value: (l) => l.group_label },
    { id: 'feature', title: 'Propriété', value: (l) => l.feature_label },
    {
      id: 'surahs',
      title: 'Sourates',
      value: (l) => l.surahs.length,
      render: (l) => <span title={l.surahs.join(', ')}>{l.surahs.length}</span>,
      numeric: true,
    },
    {
      id: 'score',
      title: 'Score',
      value: (l) => l.score,
      render: (l) => formatNumber(l.score),
      numeric: true,
    },
    {
      id: 'p_value',
      title: 'p seule',
      value: (l) => l.p_value,
      render: (l) => <span className="text-muted-foreground">{formatNumber(l.p_value)}</span>,
      numeric: true,
    },
    {
      id: 'p_corrected',
      title: 'p corrigée',
      value: (l) => l.p_corrected,
      render: (l) => (
        <span className={l.p_corrected <= LEVEL ? 'font-semibold' : undefined}>
          {formatNumber(l.p_corrected)}
        </span>
      ),
      numeric: true,
    },
    {
      id: 'examine',
      title: 'Détail',
      value: () => null,
      render: (l) => (
        <Button size="sm" variant="outline" disabled={isPending} onClick={() => mutate(l)}>
          Examiner
        </Button>
      ),
    },
  ]

  return (
    <div className="flex flex-col gap-4">
      <p className="text-sm">
        {found === 0
          ? "Aucune liaison ne dépasse ce que le hasard produit. Les lignes ci-dessous sont les plus fortes, sans être significatives."
          : `${found} ${found > 1 ? 'liaisons restent significatives' : 'liaison reste significative'} après correction (p corrigée ≤ 5 %).`}
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <Select
          name="Groupe"
          id="links-group"
          value={group}
          options={[['', 'Tous'], ...groups]}
          onChoose={setGroup}
        />
        <Select
          name="Famille"
          id="links-family"
          value={family}
          options={[['', 'Toutes'], ...families.map((f) => [f, label(f)] as const)]}
          onChoose={setFamily}
        />
      </div>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error.message}
        </p>
      )}
      <div className="max-h-[32rem] overflow-y-auto">
        <SortableTable rows={shown} columns={columns} />
      </div>
    </div>
  )
}
