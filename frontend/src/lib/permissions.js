/** Client-side permission helpers. Backend remains the source of truth. */

export function can(user, perm) {
  if (!user) return false
  if (user.is_superuser) return true
  return user.role_permissions?.[perm] === true
}

export function canAny(user, perms = []) {
  return perms.some((p) => can(user, p))
}

/**
 * Sidebar navigation registry. Each item is visible only when the user has
 * the matching capability — no dead links, no 403 noise.
 */
export const NAV_SECTIONS = [
  {
    title: 'فضای کاری',
    items: [
      { to: '/', label: 'داشبورد', icon: 'dashboard', end: true },
      { to: '/projects', label: 'پروژه‌ها', icon: 'projects', perm: 'can_view_all_projects' },
      { to: '/sites', label: 'نقشه سایت‌ها', icon: 'sites', perm: 'can_view_all_projects' },
      { to: '/programs', label: 'برنامه‌ها', icon: 'programs', perm: 'can_view_all_projects' },
      { to: '/tickets', label: 'تیکت‌ها', icon: 'tickets' },
      { to: '/meetings', label: 'جلسات', icon: 'meetings' },
      { to: '/tasks', label: 'پیگیری‌های من', icon: 'tasks' },
    ],
  },
  {
    title: 'کسب‌وکار',
    items: [
      { to: '/leads', label: 'سرنخ‌ها', icon: 'leads', anyOf: ['can_create_project', 'can_edit_project'] },
      { to: '/inquiries', label: 'درخواست‌ها و ارزیابی', icon: 'inquiries', anyOf: ['can_create_project', 'can_edit_project'] },
      { to: '/engineering', label: 'ارزیابی‌های مهندسی', icon: 'engineering', perm: 'can_view_all_projects' },
      { to: '/commercial', label: 'تجاری', icon: 'briefcase', perm: 'can_manage_commercial' },
      { to: '/clients', label: 'کارفرماها', icon: 'clients', perm: 'can_invite_client' },
    ],
  },
  {
    title: 'مدیریت',
    items: [
      { to: '/team', label: 'تیم', icon: 'team', perm: 'can_manage_users' },
      { to: '/roles', label: 'نقش‌ها و دسترسی', icon: 'roles', perm: 'can_manage_roles' },
      { to: '/settings', label: 'تنظیمات', icon: 'settings', perm: 'can_manage_roles' },
      { to: '/audit-logs', label: 'لاگ ممیزی', icon: 'audit', perm: 'can_view_audit_log' },
    ],
  },
]

export function visibleNav(user) {
  return NAV_SECTIONS
    .map((section) => ({
      ...section,
      items: section.items.filter((item) => {
        if (item.perm) return can(user, item.perm)
        if (item.anyOf) return canAny(user, item.anyOf)
        return true
      }),
    }))
    .filter((section) => section.items.length > 0)
}
