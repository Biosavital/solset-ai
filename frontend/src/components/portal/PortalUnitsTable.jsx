import { faNum, formatJalali } from '../../lib/format'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const STATUS_STYLES = {
  pending: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  installed: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  verified: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
}

const fmtDate = (value) => (value ? formatJalali(value) : '—')

export default function PortalUnitsTable({ units = [] }) {
  const rows = Array.isArray(units) ? units : []

  if (!rows.length) {
    return (
      <div
        className="rounded-xl shadow-sm p-4 text-sm"
        style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}
      >
        واحدی برای این تحویل ثبت نشده است.
      </div>
    )
  }

  return (
    <div className="rounded-xl shadow-sm overflow-x-auto" style={CARD_STYLE}>
      <table className="w-full text-sm">
        <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
          <tr>
            <th className="text-right px-4 py-3 whitespace-nowrap">نوع واحد</th>
            <th className="text-right px-4 py-3 whitespace-nowrap">تعداد</th>
            <th className="text-right px-4 py-3 whitespace-nowrap">وضعیت</th>
            <th className="text-right px-4 py-3 whitespace-nowrap">تاریخ نصب</th>
            <th className="text-right px-4 py-3 whitespace-nowrap">تاریخ تأیید</th>
            <th className="text-right px-4 py-3 whitespace-nowrap">توضیحات</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((unit) => (
            <tr key={unit.id} style={{ borderBottom: '1px solid var(--border)' }}>
              <td className="px-4 py-3 font-medium whitespace-nowrap">
                {unit.unit_type_label || unit.unit_type || '—'}
              </td>
              <td className="px-4 py-3 tabular-nums" dir="ltr">
                {faNum(unit.quantity)}
              </td>
              <td className="px-4 py-3">
                <span
                  className={`text-xs px-2 py-0.5 rounded-full whitespace-nowrap ${
                    STATUS_STYLES[unit.status] || 'bg-gray-100 text-gray-700 dark:bg-slate-700 dark:text-slate-200'
                  }`}
                >
                  {unit.status_label || unit.status || '—'}
                </span>
              </td>
              <td className="px-4 py-3 whitespace-nowrap">{fmtDate(unit.installed_at)}</td>
              <td className="px-4 py-3 whitespace-nowrap">{fmtDate(unit.verified_at)}</td>
              <td className="px-4 py-3 text-xs" style={{ color: 'var(--text-muted)' }}>
                {unit.notes || '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
