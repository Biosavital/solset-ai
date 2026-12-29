import { STATUS_LABELS } from '../constants/crm'

export function exportLeadsToCSV(leads) {
  if (!leads || leads.length === 0) {
    alert('سرنخی برای خروجی وجود ندارد')
    return
  }

  const headers = [
    'عنوان',
    'نام تماس',
    'موبایل',
    'منبع',
    'وضعیت',
    'یادداشت',
    'تاریخ ثبت',
  ]

  const escapeCSV = (val) => {
    if (val === null || val === undefined) return ''
    const str = String(val)
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
      return `"${str.replace(/"/g, '""')}"`
    }
    return str
  }

  const rows = leads.map((lead) => [
    lead.title || '',
    lead.contact_name || '',
    lead.phone || '',
    lead.source || '',
    STATUS_LABELS[lead.status] || lead.status || '',
    lead.notes || '',
    new Date(lead.created_at).toLocaleString('fa-IR'),
  ])

  const csvContent =
    '\uFEFF' +
    [
      headers.map(escapeCSV).join(','),
      ...rows.map((row) => row.map(escapeCSV).join(',')),
    ].join('\n')

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `solset-leads-${new Date().toISOString().slice(0, 10)}.csv`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}