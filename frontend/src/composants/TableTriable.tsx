import {
  createSortedRowModel,
  rowSortingFeature,
  sortFn_alphanumeric,
  sortFn_text,
  tableFeatures,
  useTable,
  type ColumnDef,
} from '@tanstack/react-table'
import { ArrowDown, ArrowUp } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { cn } from '@/lib/utils'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/ui/table'

const features = tableFeatures({
  rowSortingFeature,
  sortedRowModel: createSortedRowModel(),
  sortFns: { alphanumeric: sortFn_alphanumeric, text: sortFn_text },
})

export type Tri = { id: string; desc: boolean }

export type Colonne<T> = {
  id: string
  titre: string
  /** Valeur de tri. Une valeur absente est toujours classée en dernier. */
  valeur: (ligne: T) => string | number | boolean | null | undefined
  rendu?: (ligne: T) => ReactNode
  nombre?: boolean
}

type Props<T> = {
  lignes: T[]
  colonnes: Colonne<T>[]
  tri?: Tri
  surTri?: (tri?: Tri) => void
  vide?: string
}

export function TableTriable<T extends object>({ lignes, colonnes, vide, ...props }: Props<T>) {
  const [triLocal, setTriLocal] = useState<Tri>()
  const tri = props.surTri ? props.tri : triLocal
  const sorting = tri ? [tri] : []
  const colonnesTable: ColumnDef<typeof features, T>[] = colonnes.map((c) => ({
    id: c.id,
    header: c.titre,
    accessorFn: (ligne: T) => c.valeur(ligne) ?? undefined,
    sortUndefined: 'last',
    sortDescFirst: false,
  }))
  const table = useTable({
    features,
    data: lignes,
    columns: colonnesTable,
    state: { sorting },
    onSortingChange: (maj) => {
      const suivant = (typeof maj === 'function' ? maj(sorting) : maj)[0]
      ;(props.surTri ?? setTriLocal)(suivant)
    },
  })
  const parId = new Map(colonnes.map((c) => [c.id, c]))

  return (
    <Table>
      <TableHeader>
        {table.getHeaderGroups().map((groupe) => (
          <TableRow key={groupe.id}>
            {groupe.headers.map((h) => {
              const sens = h.column.getIsSorted()
              return (
                <TableHead
                  key={h.id}
                  aria-sort={sens ? (sens === 'asc' ? 'ascending' : 'descending') : undefined}
                  className={cn(parId.get(h.column.id)?.nombre && 'text-right')}
                >
                  <button
                    type="button"
                    className="inline-flex cursor-pointer items-center gap-1 hover:underline"
                    onClick={h.column.getToggleSortingHandler()}
                  >
                    {parId.get(h.column.id)?.titre}
                    {sens === 'asc' && <ArrowUp className="size-3" />}
                    {sens === 'desc' && <ArrowDown className="size-3" />}
                  </button>
                </TableHead>
              )
            })}
          </TableRow>
        ))}
      </TableHeader>
      <TableBody>
        {table.getRowModel().rows.map((ligne) => (
          <TableRow key={ligne.id}>
            {colonnes.map((c) => (
              <TableCell key={c.id} className={cn(c.nombre && 'text-right tabular-nums')}>
                {c.rendu ? c.rendu(ligne.original) : (c.valeur(ligne.original) ?? '–')}
              </TableCell>
            ))}
          </TableRow>
        ))}
        {lignes.length === 0 && (
          <TableRow>
            <TableCell colSpan={colonnes.length} className="py-8 text-center text-muted-foreground">
              {vide ?? 'Aucune ligne.'}
            </TableCell>
          </TableRow>
        )}
      </TableBody>
    </Table>
  )
}
