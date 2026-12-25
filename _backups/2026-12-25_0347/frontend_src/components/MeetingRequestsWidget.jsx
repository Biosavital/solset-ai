import { Link } from 'react-router-dom'

const STATUS_LABELS = { pending: 'در انتظار', approved: 'تایید شده', rejected: 'رد شده' }
const STATUS_STYLE = {
  pending: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  approved: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}
const REQUESTER_LABELS = { user: 'داخلی', client: 'کارفرما' }

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function MeetingRequestsWidget({ meetings, pendingCount }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <div
        className="px-5 py-4 flex justify-between items-center"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <div className="flex items-center gap-2">
          <h2 className="font-bold" style={{ color: 'var(--text)' }}>
            درخواست‌های جلسه
          </h2>
          {pendingCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
              {pendingCount} در انتظار
            </span>
          )}
        </div>
        <Link
          to="/meetings"
          className="text-xs hover:opacity-80"
          style={{ color: 'var(--text-muted)' }}
        >
          مشاهده همه ←
        </Link>
      </div>

      {(!meetings || meetings.length === 0) ? (
        <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>
          درخواستی ثبت نشده
        </div>
      ) : (
        <div>
          {meetings.map((m) => (
            <Link
              key={m.id}
              to={m.project_code ? `/projects/${m.project_code}` : '/meetings'}
              className="block px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/40"
              style={{ borderBottom: '1px solid var(--border)' }}
            >
              <div className="flex justify-between items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[m.status] || ''}`}>
                      {STATUS_LABELS[m.status] || m.status}
                    </span>
                    <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      {REQUESTER_LABELS[m.requested_by_type] || m.requested_by_type}
                    </span>
                  </div>
                  <div className="font-medium text-sm truncate" style={{ color: 'var(--text)' }}>
                    {m.purpose}
                  </div>
                  <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                    {new Date(m.proposed_date).toLocaleString('fa-IR')}
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
