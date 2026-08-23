import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import type { Grievance } from '../types'
import { Empty, ErrorText, PriorityBadge, Stat, StatusBadge, formatDate } from '../components/ui'

const STATUSES = ['', 'ASSIGNED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'WAITING_FOR_INFORMATION', 'ESCALATED', 'RESOLVED', 'CLOSED']
const PRIORITIES = ['', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW']

export default function OfficerDashboard() {
  const [items, setItems] = useState<Grievance[]>([])
  const [status, setStatus] = useState('')
  const [priority, setPriority] = useState('')
  const [search, setSearch] = useState('')
  const [onlyMine, setOnlyMine] = useState(true)
  const [overdue, setOverdue] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(() => {
    const params: Record<string, string> = { only_mine: String(onlyMine), overdue: String(overdue) }
    if (status) params.status = status
    if (priority) params.priority = priority
    if (search) params.search = search
    setLoading(true)
    api
      .officerGrievances(params)
      .then(setItems)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false))
  }, [status, priority, search, onlyMine, overdue])

  useEffect(load, [load])

  const now = Date.now()
  const late = items.filter((item) => item.deadline && new Date(`${item.deadline}Z`).getTime() < now).length
  const critical = items.filter((item) => item.priority === 'CRITICAL').length

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-semibold">Work queue</h1>
      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Cases in view" value={items.length} />
        <Stat label="Critical" value={critical} tone="text-red-600" />
        <Stat label="Past SLA" value={late} tone="text-amber-600" />
      </div>

      <div className="card grid gap-3 sm:grid-cols-5">
        <select className="input" value={status} onChange={(event) => setStatus(event.target.value)}>
          {STATUSES.map((value) => (
            <option key={value} value={value}>{value ? value.replace(/_/g, ' ') : 'All statuses'}</option>
          ))}
        </select>
        <select className="input" value={priority} onChange={(event) => setPriority(event.target.value)}>
          {PRIORITIES.map((value) => (
            <option key={value} value={value}>{value || 'All priorities'}</option>
          ))}
        </select>
        <input className="input" placeholder="Search text or number" value={search} onChange={(event) => setSearch(event.target.value)} />
        <label className="flex items-center gap-2 text-sm text-slate-600">
          <input type="checkbox" checked={onlyMine} onChange={(event) => setOnlyMine(event.target.checked)} />
          Assigned to me
        </label>
        <label className="flex items-center gap-2 text-sm text-slate-600">
          <input type="checkbox" checked={overdue} onChange={(event) => setOverdue(event.target.checked)} />
          Overdue only
        </label>
      </div>

      <ErrorText message={error} />
      {loading ? <Empty>Loading…</Empty> : null}
      {!loading && items.length === 0 ? <Empty>No grievances match these filters.</Empty> : null}

      <div className="space-y-3">
        {items.map((item) => (
          <div key={item.id} className="card">
            <div className="flex flex-wrap items-center gap-2">
              <Link className="font-mono text-sm font-medium text-blue-700" to={`/grievances/${item.id}`}>
                {item.grievance_number}
              </Link>
              <StatusBadge status={item.status} />
              <PriorityBadge priority={item.priority} />
              <span className="ml-auto text-xs text-slate-500">Due {formatDate(item.deadline)}</span>
            </div>
            <p className="mt-2 text-sm text-slate-700">{item.summary ?? item.original_text}</p>
            <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
              <span>{item.category?.name ?? '—'}</span>
              <span>·</span>
              <span>{item.ward?.name ?? 'Ward unknown'}</span>
              <button
                type="button"
                className="btn-secondary ml-auto text-xs"
                onClick={async () => {
                  await api.acceptGrievance(item.id)
                  load()
                }}
              >
                Acknowledge
              </button>
              <button
                type="button"
                className="btn-secondary text-xs"
                onClick={async () => {
                  await api.updateStatus(item.id, 'IN_PROGRESS', 'Work started')
                  load()
                }}
              >
                Start work
              </button>
              <button
                type="button"
                className="btn-secondary text-xs"
                onClick={async () => {
                  await api.updateStatus(item.id, 'RESOLVED', 'Issue resolved on site')
                  load()
                }}
              >
                Resolve
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
