import { Link } from 'react-router-dom'

const STATUS_LABEL = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_STYLE = {
  new: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  contacted: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  qualified: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  lost: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function LeadsTable({ leads }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <div
        className="px-5 py-4 flex justify-between items-center"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <h2 className="font-bold" style={{ color: 'var(--text)' }}>
          سرنخ‌های اخیر
        </h2>
        <Link
          to="/"
          className="text-xs hover:opacity-80"
          style={{ color: 'var(--text-muted)' }}
        >
          مشاهده همه
        </Link>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead style={{ background: 'var(--surface-alt)' }}>
            <tr>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>کد</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>عنوان</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>تماس</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>وضعیت</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>پیشرفت</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>تاریخ</th>
            </tr>
          </thead>
          <tbody>
            {leads.map((l) => (
              <tr
                key={l.id}
                className="hover:bg-slate-50 dark:hover:bg-slate-800/40"
                style={{ borderBottom: '1px solid var(--border)' }}
              >
                <td className="px-4 py-3 text-xs font-mono" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                  {l.code}
                </td>
                <td className="px-4 py-3">
                  <Link
                    to={`/leads/${l.id}`}
                    className="font-medium hover:underline"
                    style={{ color: 'var(--text)' }}
                  >
                    {l.title}
                  </Link>
                </td>
                <td className="px-4 py-3" style={{ color: 'var(--text)' }}>
                  {l.contact_name}
                  <span className="block text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {l.phone}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <span className={`px-2 py-1 rounded text-xs ${STATUS_STYLE[l.status] || 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'}`}>
                    {STATUS_LABEL[l.status] || l.status}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--surface-alt)' }}>
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${l.progress_percent}%`, background: 'var(--brand)' }}
                      />
                    </div>
                    <span className="text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                      {l.progress_percent}%
                    </span>
                  </div>
                </td>
                <td className="px-4 py-3 text-xs whitespace-nowrap" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                  {new Date(l.created_at).toLocaleDateString('fa-IR')}
                </td>
              </tr>
            ))}
            {leads.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center" style={{ color: 'var(--text-muted)' }}>
                  سرنخی نیست
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
