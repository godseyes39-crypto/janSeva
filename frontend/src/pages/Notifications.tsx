import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import type { Notification } from '../types'
import { Empty, formatDate } from '../components/ui'

export default function Notifications() {
  const [items, setItems] = useState<Notification[]>([])
  const [loading, setLoading] = useState(true)

  const load = () => {
    api
      .notifications()
      .then(setItems)
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Notifications</h1>
        <button
          type="button"
          className="btn-secondary"
          onClick={async () => {
            await api.markAllRead()
            load()
          }}
        >
          Mark all read
        </button>
      </div>
      {loading ? <Empty>Loading…</Empty> : null}
      {!loading && items.length === 0 ? <Empty>Nothing here yet.</Empty> : null}
      <div className="space-y-2">
        {items.map((item) => (
          <div key={item.id} className={`card ${item.is_read ? '' : 'border-blue-300 bg-blue-50/40'}`}>
            <div className="flex items-center gap-2">
              <p className="font-medium">{item.title}</p>
              <span className="ml-auto text-xs text-slate-500">{formatDate(item.created_at)}</span>
            </div>
            <p className="text-sm text-slate-600">{item.message}</p>
            {item.grievance_id ? (
              <Link className="mt-1 inline-block text-sm font-medium text-blue-600" to={`/grievances/${item.grievance_id}`}>
                View grievance
              </Link>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  )
}
