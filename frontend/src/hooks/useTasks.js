import { useEffect, useMemo, useState } from 'react'
import api from '../api/client'

export function useTasks() {
  const [tasks, setTasks] = useState([])

  async function loadTasks() {
    const res = await api.get('/crm/activities/?is_done=false')
    const data = Array.isArray(res.data) ? res.data : res.data.results || []
    setTasks(data)
  }

  async function completeTask(taskId) {
    try {
      await api.patch(`/crm/activities/${taskId}/`, { is_done: true })
      await loadTasks()
    } catch (err) {
      alert('خطا در بستن پیگیری')
    }
  }

  useEffect(() => {
    loadTasks()
  }, [])

  const grouped = useMemo(() => {
    const now = new Date()
    const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate())
    const todayEnd = new Date(todayStart.getTime() + 24 * 60 * 60 * 1000)
    const weekEnd = new Date(todayStart.getTime() + 7 * 24 * 60 * 60 * 1000)

    const overdue = []
    const today = []
    const thisWeek = []

    const sorted = [...tasks].sort((a, b) => {
      if (a.due_date && b.due_date) {
        return new Date(a.due_date) - new Date(b.due_date)
      }
      if (a.due_date) return -1
      if (b.due_date) return 1
      return new Date(b.created_at) - new Date(a.created_at)
    })

    for (const t of sorted) {
      if (!t.due_date) continue
      const due = new Date(t.due_date)
      if (due < now) overdue.push(t)
      else if (due < todayEnd) today.push(t)
      else if (due < weekEnd) thisWeek.push(t)
    }

    return {
      overdueTasks: overdue,
      todayTasks: today,
      thisWeekTasks: thisWeek,
      sortedTasks: sorted,
    }
  }, [tasks])

  return {
    tasks,
    ...grouped,
    completeTask,
    reload: loadTasks,
  }
}