import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import type { Grievance } from '../types'
import { Empty, ErrorText, PriorityBadge, Stat, StatusBadge, formatDate } from '../components/ui'

const OPEN_STATES = ['SUBMITTED', 'ANALYZING', 'ASSIGNED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'WAITING_FOR_INFORMATION', 'REOPENED', 'ESCALATED']

export default function CitizenHome() {
  const [items, setItems] = useState<Grievance[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .myGrievances()
      .then(setItems)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  const open = items.filter((item) => OPEN_STATES.includes(item.status)).length
  const resolved = items.filter((item) => item.status === 'RESOLVED' || item.status === 'CLOSED').length

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">My grievances</h1>
        <Link className="btn-primary" to="/citizen/new">Report an issue</Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Total" value={items.length} />
        <Stat label="Open" value={open} tone="text-amber-600" />
        <Stat label="Resolved / closed" value={resolved} tone="text-emerald-600" />
      </div>

      <ErrorText message={error} />
      {loading ? <Empty>Loading…</Empty> : null}
      {!loading && items.length === 0 ? <Empty>No grievances yet. Report your first issue.</Empty> : null}

      <div className="space-y-3">
        {items.map((item) => (
          <Link key={item.id} to={`/grievances/${item.id}`} className="card block hover:border-blue-300">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm text-slate-500">{item.grievance_number}</span>
              <StatusBadge status={item.status} />
              <PriorityBadge priority={item.priority} />
              {item.duplicate_of_id ? (
                <span className="rounded-full bg-indigo-100 px-2.5 py-1 text-xs font-semibold text-indigo-700">DUPLICATE</span>
              ) : null}
              <span className="ml-auto text-xs text-slate-500">{formatDate(item.submitted_at)}</span>
            </div>
            <p className="mt-2 text-sm text-slate-700">{item.summary ?? item.original_text}</p>
            <p className="mt-1 text-xs text-slate-500">
              {item.category?.name ?? 'Awaiting analysis'} · {item.department?.name ?? 'Routing pending'}
              {item.deadline ? ` · due ${formatDate(item.deadline)}` : ''}
            </p>
          </Link>
        ))}
      </div>
    </div>
  )
}
