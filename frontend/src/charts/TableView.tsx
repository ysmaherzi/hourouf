import type { Result, ResultOf } from '@/api/client'
import { SortableTable, type Column } from '@/components/SortableTable'
import { formatNumber } from '@/lib/format'

type Data = ResultOf<'table'>['data']
type Row = Data['rows'][number]

export function TableView({ data }: { data: Data }) {
  return (
    <div className="max-h-[32rem] overflow-y-auto">
      <SortableTable
        rows={data.rows}
        columns={data.columns.map((title, i): Column<Row> => {
          return {
            id: `${i}`,
            title,
            numeric: data.rows.some((r) => typeof r[i] === 'number'),
            value: (r) => r[i],
            render: (r) => {
              const v = r[i]
              if (typeof v === 'number') return formatNumber(v)
              return typeof v === 'boolean' ? (v ? 'oui' : 'non') : (v ?? '–')
            },
          }
        })}
      />
    </div>
  )
}

/** Any result can also be read as a table. */
export function toTable(r: Result): Data {
  switch (r.format) {
    case 'series':
      return {
        columns: ['', ...r.data.series.map((s) => s.name)],
        rows: r.data.x.map((x, i) => [x, ...r.data.series.map((s) => s.y[i])]),
      }
    case 'distribution':
      return {
        columns: ['De', 'À', 'Effectif'],
        rows: r.data.counts.map((n, i) => [r.data.edges[i], r.data.edges[i + 1], n]),
      }
    case 'matrix':
      return {
        columns: ['', ...r.data.columns],
        rows: r.data.rows.map((name, i) => [name, ...r.data.values[i]]),
      }
    case 'points':
      return {
        columns: ['Étiquette', 'Groupe', 'x', 'y'],
        rows: r.data.points.map((p) => [p.label, p.group, p.x, p.y]),
      }
    case 'network':
      return {
        columns: ['De', 'À', 'Poids'],
        rows: r.data.links.map((l) => [l.source, l.target, l.weight]),
      }
    case 'links':
      return {
        columns: ['Groupe', 'Propriété', 'Sourates', 'Score', 'p seule', 'p corrigée'],
        rows: r.data.links.map((l) => [
          l.group_label,
          l.feature_label,
          l.surahs.length,
          l.score,
          l.p_value,
          l.p_corrected,
        ]),
      }
    case 'table':
      return r.data
    case 'passages':
      return {
        columns: ['Texte', 'Sourate', 'Verset', 'Mots surlignés'],
        rows: r.data.passages.map((p) => [p.text, p.surah, p.verse, p.words.length]),
      }
  }
}
