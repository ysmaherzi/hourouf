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

export type Sort = { id: string; desc: boolean }

export type Column<T> = {
  id: string
  title: string
  /** Sort value. A missing value always comes last. */
  value: (row: T) => string | number | boolean | null | undefined
  render?: (row: T) => ReactNode
  numeric?: boolean
}

type Props<T> = {
  rows: T[]
  columns: Column<T>[]
  sort?: Sort
  onSort?: (sort?: Sort) => void
  empty?: string
}

export function SortableTable<T extends object>({ rows, columns, empty, ...props }: Props<T>) {
  const [localSort, setLocalSort] = useState<Sort>()
  const sort = props.onSort ? props.sort : localSort
  const sorting = sort ? [sort] : []
  const columnDefs: ColumnDef<typeof features, T>[] = columns.map((c) => ({
    id: c.id,
    header: c.title,
    accessorFn: (row: T) => c.value(row) ?? undefined,
    sortUndefined: 'last',
    sortDescFirst: false,
  }))
  const table = useTable({
    features,
    data: rows,
    columns: columnDefs,
    state: { sorting },
    onSortingChange: (update) => {
      const next = (typeof update === 'function' ? update(sorting) : update)[0]
      ;(props.onSort ?? setLocalSort)(next)
    },
  })
  const byId = new Map(columns.map((c) => [c.id, c]))

  return (
    <Table>
      <TableHeader>
        {table.getHeaderGroups().map((group) => (
          <TableRow key={group.id}>
            {group.headers.map((h) => {
              const direction = h.column.getIsSorted()
              return (
                <TableHead
                  key={h.id}
                  aria-sort={
                    direction ? (direction === 'asc' ? 'ascending' : 'descending') : undefined
                  }
                  className={cn(byId.get(h.column.id)?.numeric && 'text-right')}
                >
                  <button
                    type="button"
                    className="inline-flex cursor-pointer items-center gap-1 hover:underline"
                    onClick={h.column.getToggleSortingHandler()}
                  >
                    {byId.get(h.column.id)?.title}
                    {direction === 'asc' && <ArrowUp className="size-3" />}
                    {direction === 'desc' && <ArrowDown className="size-3" />}
                  </button>
                </TableHead>
              )
            })}
          </TableRow>
        ))}
      </TableHeader>
      <TableBody>
        {table.getRowModel().rows.map((row) => (
          <TableRow key={row.id}>
            {columns.map((c) => (
              <TableCell key={c.id} className={cn(c.numeric && 'text-right tabular-nums')}>
                {c.render ? c.render(row.original) : (c.value(row.original) ?? '–')}
              </TableCell>
            ))}
          </TableRow>
        ))}
        {rows.length === 0 && (
          <TableRow>
            <TableCell colSpan={columns.length} className="py-8 text-center text-muted-foreground">
              {empty ?? 'Aucune ligne.'}
            </TableCell>
          </TableRow>
        )}
      </TableBody>
    </Table>
  )
}
