import { useEffect, useState } from 'react'
import api from '../api/client'
import { useDebouncedValue } from './useDebouncedValue'

export function useLeads() {
  const [leads, setLeads] = useState([])
  const [allLeads, setAllLeads] = useState([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [totalCount, setTotalCount] = useState(0)
  const [ordering, setOrdering] = useState('-created_at')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [pageSize] = useState(20)

  const debouncedSearch = useDebouncedValue(search, 300)

  async function loadLeads() {
    const params = new URLSearchParams()
    params.set('page', String(page))
    if (statusFilter !== 'all') params.set('status', statusFilter)
    if (debouncedSearch.trim()) params.set('search', debouncedSearch.trim())
    params.set('ordering', ordering)

    const res = await api.get(`/crm/leads/?${params.toString()}`)

    if (Array.isArray(res.data)) {
      setLeads(res.data)
      setTotalCount(res.data.length)
    } else {
      setLeads(res.data.results || [])
      setTotalCount(res.data.count || 0)
    }
  }

  async function loadAllLeads() {
    try {
      const res = await api.get('/crm/leads/?all=true')
      const data = Array.isArray(res.data) ? res.data : res.data.results || []
      setAllLeads(data)
    } catch (err) {
      // ignore
    }
  }

  useEffect(() => {
    async function init() {
      try {
        await Promise.all([loadAllLeads(), loadLeads()])
      } finally {
        setLoading(false)
      }
    }
    init()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    loadLeads()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, statusFilter, debouncedSearch, ordering])

  function handleSort(field) {
    if (ordering === field) {
      setOrdering(`-${field}`)
    } else if (ordering === `-${field}`) {
      setOrdering(field)
    } else {
      setOrdering(`-${field}`)
    }
    setPage(1)
  }

  function handleSearchChange(value) {
    setSearch(value)
    setPage(1)
  }

  function handleStatusChange(value) {
    setStatusFilter(value)
    setPage(1)
  }

  return {
    leads,
    allLeads,
    loading,
    page,
    setPage,
    totalCount,
    pageSize,
    ordering,
    search,
    setSearch: handleSearchChange,
    statusFilter,
    setStatusFilter: handleStatusChange,
    handleSort,
    reload: loadLeads,
    reloadAll: loadAllLeads,
  }
}