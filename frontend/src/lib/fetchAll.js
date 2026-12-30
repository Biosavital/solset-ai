import api from '../api/client'

/**
 * Fetch every page of a DRF list endpoint (default page size is 20).
 * Falls back to the first response when the endpoint is not paginated.
 */
export async function fetchAll(path, params = {}) {
  const items = []
  let page = 1
  // Safety bound: 100 pages * 20 rows = 2000 rows for selector/table needs.
  while (page <= 100) {
    const { data } = await api.get(path, { params: { ...params, page } })
    if (Array.isArray(data)) return data
    items.push(...(data.results || []))
    if (!data.next) break
    page += 1
  }
  return items
}
