import { Link } from 'react-router-dom'

const SOURCE_LABELS = { internal: 'داخلی', client: 'کارفرما' }
const SOURCE_STYLE = {
  internal: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  client: 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200',
}
const STATUS_LABELS = { open: 'باز', in_progress: 'در حال بررسی', closed: 'بسته' }
const STATUS_STYLE = {
  open: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  in_progress: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  closed: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
}

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function TicketsWidget({ tickets, totalCount }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <div
        className="px-5 py-4 flex justify-between items-center"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <div className="flex items-center gap-2">
          <h2 className="font-bold" style={{ color: 'var(--text)' }}>
            تیکت‌های اخیر
          </h2>
          <span
            className="text-xs px-2 py-0.5 rounded-full"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {totalCount} کل
          </span>
        </div>
        <Link
          to="/tickets"
          className="text-xs hover:opacity-80"
          style={{ color: 'var(--text-muted)' }}
        >
          مشاهده همه ←
        </Link>
      </div>

      {(!tickets || tickets.length === 0) ? (
        <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>
          تیکتی ثبت نشده
        </div>
      ) : (
        <div>
          {tickets.map((t) => (
            <Link
              key={t.id}
              to={`/tickets/${t.id}`}
              className="block px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/40"
              style={{ borderBottom: '1px solid var(--border)' }}
            >
              <div className="flex justify-between items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${SOURCE_STYLE[t.source] || ''}`}>
                      {SOURCE_LABELS[t.source] || t.source}
                    </span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[t.status] || ''}`}>
                      {STATUS_LABELS[t.status] || t.status}
                    </span>
                  </div>
                  <div className="font-medium text-sm truncate" style={{ color: 'var(--text)' }}>
                    {t.subject}
                  </div>
                  <div className="text-xs mt-1 truncate" style={{ color: 'var(--text-muted)' }}>
                    {t.body}
                  </div>
                </div>
                <div className="text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                  {new Date(t.created_at).toLocaleDateString('fa-IR')}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
