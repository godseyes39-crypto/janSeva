import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api'
import type { AnalyticsOverview, Hotspot } from '../types'
import { Empty, ErrorText, Stat } from '../components/ui'

const COLORS = ['#dc2626', '#ea580c', '#ca8a04', '#2563eb', '#0891b2', '#7c3aed', '#059669']

export default function AdminDashboard() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null)
  const [hotspots, setHotspots] = useState<Hotspot[]>([])
  const [satisfaction, setSatisfaction] = useState<Record<string, number | null>>({})
  const [error, setError] = useState<string | null>(null)
  const [sweep, setSweep] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.overview(), api.hotspots(), api.satisfaction()])
      .then(([o, h, s]) => {
        setOverview(o)
        setHotspots(h)
        setSatisfaction(s)
      })
      .catch((err: Error) => setError(err.message))
  }, [])

  if (error) return <ErrorText message={error} />
  if (!overview) return <Empty>Loading analytics…</Empty>

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">Operations analytics</h1>
        <button
          type="button"
          className="btn-secondary"
          onClick={async () => {
            const result = await api.runSlaSweep()
            setSweep(`SLA sweep escalated ${result.escalated} grievance(s)`)
          }}
        >
          Run SLA sweep now
        </button>
      </div>
      {sweep ? <p className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">{sweep}</p> : null}

      <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <Stat label="Total" value={overview.total} />
        <Stat label="Pending" value={overview.pending} tone="text-amber-600" />
        <Stat label="In progress" value={overview.in_progress} tone="text-blue-600" />
        <Stat label="Resolved" value={overview.resolved} tone="text-emerald-600" />
        <Stat label="Critical" value={overview.critical} tone="text-red-600" />
        <Stat label="Overdue" value={overview.overdue} tone="text-rose-600" />
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Resolution rate" value={`${overview.resolution_rate}%`} />
        <Stat
          label="Avg resolution"
          value={overview.average_resolution_hours != null ? `${overview.average_resolution_hours} h` : '—'}
        />
        <Stat
          label="AI routing accuracy"
          value={overview.ai_accuracy != null ? `${Math.round(overview.ai_accuracy * 100)}%` : '—'}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 font-semibold">Grievances by department</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={overview.by_department}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="label" tick={{ fontSize: 11 }} interval={0} angle={-15} height={50} />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h2 className="mb-3 font-semibold">Priority mix</h2>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={overview.by_priority} dataKey="count" nameKey="label" outerRadius={90} label>
                {overview.by_priority.map((entry, index) => (
                  <Cell key={entry.label} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Legend />
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h2 className="mb-3 font-semibold">Top categories</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={overview.by_category} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" allowDecimals={false} />
              <YAxis type="category" dataKey="label" width={130} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#0891b2" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h2 className="mb-3 font-semibold">Geographic hotspots</h2>
          {hotspots.length === 0 ? (
            <Empty>No geo-tagged clusters yet.</Empty>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-1">Ward</th>
                  <th>Top category</th>
                  <th>Location</th>
                  <th className="text-right">Cases</th>
                </tr>
              </thead>
              <tbody>
                {hotspots.map((spot) => (
                  <tr key={`${spot.latitude}-${spot.longitude}`} className="border-t border-slate-100">
                    <td className="py-1.5">{spot.ward ?? '—'}</td>
                    <td>{spot.top_category ?? '—'}</td>
                    <td className="font-mono text-xs">{spot.latitude.toFixed(3)}, {spot.longitude.toFixed(3)}</td>
                    <td className="text-right font-medium">{spot.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <div className="card">
        <h2 className="mb-2 font-semibold">Citizen satisfaction</h2>
        <div className="flex flex-wrap gap-6 text-sm">
          {Object.entries(satisfaction).map(([key, value]) => (
            <span key={key}>
              <span className="text-slate-500">{key.replace(/_/g, ' ')}: </span>
              <b>{value ?? '—'}</b>
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}
