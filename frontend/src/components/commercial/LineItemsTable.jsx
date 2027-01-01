import { formatNumber, normalizeLineItems } from '../../lib/commercial'
import { faNum } from '../../lib/format'

function cellNumber(value, digits = 2) {
  if (value === null || value === undefined || value === '') return '—'
  if (Number.isNaN(Number(value))) return String(value)
  const text = digits === 0 ? faNum(Number(value)) : formatNumber(value, digits)
  return text
}

export default function LineItemsTable({ items, emptyText = 'قلمی برای این پیشنهاد ثبت نشده است.' }) {
  const rows = normalizeLineItems(items)
  if (!rows.length) {
    return (
      <p className="text-xs rounded-lg p-3 text-center" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
        {emptyText}
      </p>
    )
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs min-w-[520px]">
        <thead>
          <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
            <th className="text-right py-2 px-2 font-medium">شرح</th>
            <th className="text-right py-2 px-2 font-medium">تعداد</th>
            <th className="text-right py-2 px-2 font-medium">قیمت واحد</th>
            <th className="text-right py-2 px-2 font-medium">جمع</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
              <td className="py-2 px-2 align-top">{row.description || '—'}</td>
              <td className="py-2 px-2 align-top">{cellNumber(row.quantity, 2)}</td>
              <td className="py-2 px-2 align-top">{cellNumber(row.unit_price, 2)}</td>
              <td className="py-2 px-2 align-top font-medium">{cellNumber(row.total, 2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
