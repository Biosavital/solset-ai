const ACTION_LABEL = { login: 'ورود', create: 'ایجاد', update: 'ویرایش', delete: 'حذف' }
const ACTION_COLOR = { login: '#2563eb', create: '#16a34a', update: '#d97706', delete: '#dc2626' }
const CLASS_LABEL = { internal: 'داخلی', confidential: 'محرمانه', public: 'عمومی' }

export default function AuditLogList({ logs }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden h-full" style={{ background: 'var(--surface)' }}>
      <div className="px-5 py-4 border-b flex justify-between items-center" style={{ borderColor: 'var(--border)' }}>
        <h2 className="font-bold" style={{ color: 'var(--text)' }}>فعالیت‌های اخیر</h2>
        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>Audit Log</span>
      </div>
      <div className="divide-y max-h-[420px] overflow-y-auto" style={{ borderColor: 'var(--border)' }}>
        {logs.map((log) => (
          <div key={log.id} className="px-5 py-3">
            <div className="flex justify-between items-start gap-2">
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded text-xs"
                      style={{ background: `${ACTION_COLOR[log.action] || '#6b7280'}20`, color: ACTION_COLOR[log.action] || '#6b7280' }}>
                  {ACTION_LABEL[log.action] || log.action}
                </span>
                <span className="px-2 py-0.5 rounded text-xs"
                      style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
                  {log.classification_display || CLASS_LABEL[log.classification] || log.classification}
                </span>
              </div>
              <span className="text-xs" style={{ color: 'var(--text-muted)' }} dir="ltr">
                {new Date(log.created_at).toLocaleTimeString('fa-IR', { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
            <div className="text-sm mt-1" style={{ color: 'var(--text)' }}>
              {log.actor_email || 'سیستم'} — {log.model_name}
              {log.object_code ? ` «${log.object_code}»` : ''}
            </div>
          </div>
        ))}
        {logs.length === 0 && <div className="px-5 py-8 text-center" style={{ color: 'var(--text-muted)' }}>فعالیتی نیست</div>}
      </div>
    </div>
  )
}