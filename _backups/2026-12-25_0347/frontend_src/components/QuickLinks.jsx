import { Link } from 'react-router-dom'

const LINKS = [
  { to: '/projects', label: 'پروژه‌ها', icon: '📁' },
  { to: '/tickets', label: 'تیکت‌ها', icon: '🎫' },
  { to: '/leads/new', label: 'سرنخ جدید', icon: '➕' },
  { to: '/team', label: 'اعضای تیم', icon: '👥' },
  { to: '/roles', label: 'نقش‌ها و دسترسی', icon: '🛡️' },
  { to: '/profile', label: 'پروفایل', icon: '👤' },
  { to: '/settings?tab=tenants', label: 'فضاهای کاری', icon: '🏢' },
  { to: '/settings?tab=audit', label: 'لاگ‌ها', icon: '📋' },
]

export default function QuickLinks() {
  return (
    <div className="rounded-2xl shadow-sm p-5" style={{ background: 'var(--surface)' }}>
      <h2 className="font-bold mb-4" style={{ color: 'var(--text)' }}>
        دسترسی سریع
      </h2>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {LINKS.map((l) => (
          <Link
            key={l.to}
            to={l.to}
            className="flex items-center gap-2 px-4 py-3 rounded-xl border hover:opacity-80 text-sm"
            style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
          >
            <span>{l.icon}</span>
            <span>{l.label}</span>
          </Link>
        ))}
      </div>
    </div>
  )
}
