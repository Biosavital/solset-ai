import { Link } from 'react-router-dom'
import { STATUS_LABELS, STATUS_COLORS } from '../../constants/crm'

export default function LeadsTable({
  leads,
  allLeadsCount,
  totalCount,
  page,
  pageSize,
  ordering,
  onSort,
  onEdit,
  onDelete,
  onPageChange,
}) {
  if (leads.length === 0) {
    return (
      <p className="text-slate-500 dark:text-slate-400 text-center py-8">
        {allLeadsCount === 0
          ? 'هنوز سرنخی ثبت نشده است.'
          : 'سرنخی با این فیلتر/جستجو پیدا نشد.'}
      </p>
    )
  }

  return (
    <>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400">
              <th
                className="text-right py-2 px-2 cursor-pointer hover:text-slate-700 dark:hover:text-slate-200"
                onClick={() => onSort('title')}
              >
                عنوان{' '}
                {ordering === 'title'
                  ? '▲'
                  : ordering === '-title'
                  ? '▼'
                  : ''}
              </th>
              <th
                className="text-right py-2 px-2 cursor-pointer hover:text-slate-700 dark:hover:text-slate-200"
                onClick={() => onSort('contact_name')}
              >
                نام تماس{' '}
                {ordering === 'contact_name'
                  ? '▲'
                  : ordering === '-contact_name'
                  ? '▼'
                  : ''}
              </th>
              <th className="text-right py-2 px-2">موبایل</th>
              <th className="text-right py-2 px-2">منبع</th>
              <th
                className="text-right py-2 px-2 cursor-pointer hover:text-slate-700 dark:hover:text-slate-200"
                onClick={() => onSort('status')}
              >
                وضعیت{' '}
                {ordering === 'status'
                  ? '▲'
                  : ordering === '-status'
                  ? '▼'
                  : ''}
              </th>
              <th className="text-right py-2 px-2">عملیات</th>
            </tr>
          </thead>
          <tbody>
            {leads.map((lead) => (
              <tr
                key={lead.id}
                className="border-b border-slate-100 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50"
              >
                <td className="py-2 px-2 font-medium">
                  <Link
                    to={`/leads/${lead.id}`}
                    className="text-blue-600 dark:text-blue-400 hover:underline"
                  >
                    {lead.title}
                  </Link>
                </td>
                <td className="py-2 px-2 text-slate-900 dark:text-slate-100">
                  {lead.contact_name}
                </td>
                <td
                  className="py-2 px-2 text-slate-900 dark:text-slate-100"
                  dir="ltr"
                >
                  {lead.phone}
                </td>
                <td className="py-2 px-2 text-slate-900 dark:text-slate-100">
                  {lead.source || '—'}
                </td>
                <td className="py-2 px-2">
                  <span
                    className={`inline-block px-2 py-0.5 rounded-full text-xs ${
                      STATUS_COLORS[lead.status] ||
                      'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300'
                    }`}
                  >
                    {STATUS_LABELS[lead.status] || lead.status}
                  </span>
                </td>
                <td className="py-2 px-2 whitespace-nowrap">
                  <button
                    onClick={() => onEdit(lead)}
                    className="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 text-xs ml-3"
                  >
                    ویرایش
                  </button>
                  <button
                    onClick={() => onDelete(lead.id)}
                    className="text-red-600 dark:text-red-400 hover:text-red-800 dark:hover:text-red-300 text-xs"
                  >
                    حذف
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalCount > pageSize && (
        <div className="flex items-center justify-between mt-4 text-sm">
          <div className="text-slate-500 dark:text-slate-400">
            صفحه {page} از {Math.ceil(totalCount / pageSize)}
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => onPageChange(Math.max(1, page - 1))}
              disabled={page === 1}
              className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed text-slate-900 dark:text-slate-100"
            >
              قبلی
            </button>
            <button
              onClick={() => onPageChange(page + 1)}
              disabled={page * pageSize >= totalCount}
              className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed text-slate-900 dark:text-slate-100"
            >
              بعدی
            </button>
          </div>
        </div>
      )}
    </>
  )
}