const PERMISSION_FIELDS = [
  { key: 'can_view_all_projects', label: 'مشاهده همه پروژه‌ها', desc: 'دیدن همه پروژه‌ها' },
  { key: 'can_create_project', label: 'ساخت پروژه', desc: 'ساخت پروژه جدید' },
  { key: 'can_edit_project', label: 'ویرایش پروژه', desc: 'ویرایش اطلاعات پروژه' },
  { key: 'can_delete_project', label: 'حذف پروژه', desc: 'حذف پروژه' },
  { key: 'can_communicate_with_client', label: 'ارتباط با کارفرما', desc: 'ارسال و دریافت مکاتبات با کارفرما' },
  { key: 'can_invite_client', label: 'دعوت کارفرما', desc: 'ساخت حساب کارفرما و ارسال دعوت‌نامه' },
  { key: 'can_manage_users', label: 'مدیریت کاربران', desc: 'ساخت، ویرایش، حذف کاربران تیم' },
  { key: 'can_manage_roles', label: 'مدیریت نقش‌ها', desc: 'ساخت و ویرایش نقش‌ها' },
  { key: 'can_view_audit_log', label: 'مشاهده لاگ سیستم', desc: 'دیدن لاگ فعالیت‌ها' },
  { key: 'can_view_all_money', label: 'مشاهده اطلاعات مالی', desc: 'دیدن نرخ ارز، پرداخت‌ها و ...' },
  { key: 'can_manage_commercial', label: 'مدیریت تجاری', desc: 'مدیریت پیشنهادها، تأیید و قراردادها' },
]

export default function RoleFormModal({
  open,
  editingId,
  form,
  setForm,
  saving,
  error,
  onSubmit,
  onClose,
}) {
  if (!open) return null

  return (
    <div
      className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50"
      onClick={onClose}
    >
      <div
        className="bg-white dark:bg-slate-800 rounded-2xl shadow-2xl w-full max-w-2xl p-6 max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100 mb-4">
          {editingId ? 'ویرایش نقش' : 'نقش جدید'}
        </h3>

        <form onSubmit={onSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                نام نقش *
              </label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
                required
              />
            </div>
            <div>
              <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                کد (انگلیسی) *
              </label>
              <input
                type="text"
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                dir="ltr"
                className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)] text-left"
                placeholder="مثلاً site_manager"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
              توضیحات
            </label>
            <textarea
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              rows={2}
              className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
            />
          </div>

          <div>
            <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
              ترتیب نمایش (عدد کوچکتر = بالاتر)
            </label>
            <input
              type="number"
              value={form.order}
              onChange={(e) => setForm({ ...form, order: Number(e.target.value) || 0 })}
              className="w-32 px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
            />
          </div>

          <div>
            <div className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">
              دسترسی‌ها
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {PERMISSION_FIELDS.map((p) => (
                <label
                  key={p.key}
                  className="flex items-start gap-2 p-2 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50 cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={!!form[p.key]}
                    onChange={(e) =>
                      setForm({ ...form, [p.key]: e.target.checked })
                    }
                    className="mt-1 accent-[var(--brand)]"
                  />
                  <div className="flex-1">
                    <div className="text-sm font-medium text-slate-900 dark:text-slate-100">
                      {p.label}
                    </div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">
                      {p.desc}
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {error && (
            <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 text-sm rounded-lg p-3">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={saving}
              className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 text-slate-700 dark:text-slate-300 text-sm"
            >
              انصراف
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-2 rounded-lg text-white text-sm font-medium transition-all hover:brightness-90 disabled:opacity-50"
              style={{ backgroundColor: 'var(--brand)' }}
            >
              {saving ? 'در حال ذخیره...' : editingId ? 'ذخیره تغییرات' : 'ذخیره'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}