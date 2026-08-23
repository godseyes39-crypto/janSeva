import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import type { GrievanceDetail } from '../types'
import { Empty, ErrorText, PriorityBadge, StatusBadge, formatDate } from '../components/ui'

const OFFICER_STATUSES = [
  'ACKNOWLEDGED',
  'IN_PROGRESS',
  'WAITING_FOR_INFORMATION',
  'RESOLVED',
  'REJECTED',
  'CLOSED',
]

export default function GrievanceDetailPage() {
  const { id = '' } = useParams()
  const { user } = useAuth()
  const [grievance, setGrievance] = useState<GrievanceDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState('IN_PROGRESS')
  const [remarks, setRemarks] = useState('')
  const [rating, setRating] = useState(5)
  const [comment, setComment] = useState('')
  const [reopenReason, setReopenReason] = useState('')
  const [message, setMessage] = useState<string | null>(null)

  const load = useCallback(() => {
    api
      .grievance(id)
      .then(setGrievance)
      .catch((err: Error) => setError(err.message))
  }, [id])

  useEffect(load, [load])

  if (error) return <ErrorText message={error} />
  if (!grievance) return <Empty>Loading…</Empty>

  const analysis = grievance.analyses[0]
  const isStaff = user?.role !== 'CITIZEN'
  const canGiveFeedback = user?.role === 'CITIZEN' && ['RESOLVED', 'CLOSED'].includes(grievance.status)

  const act = async (fn: () => Promise<unknown>, note: string) => {
    setError(null)
    try {
      await fn()
      setMessage(note)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Action failed')
    }
  }

  return (
    <div className="space-y-5">
      <div className="card space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="font-mono text-lg font-semibold">{grievance.grievance_number}</h1>
          <StatusBadge status={grievance.status} />
          <PriorityBadge priority={grievance.priority} />
          {grievance.escalation_level > 0 ? (
            <span className="rounded-full bg-red-100 px-2.5 py-1 text-xs font-semibold text-red-700">
              ESCALATED L{grievance.escalation_level}
            </span>
          ) : null}
        </div>
        <p className="text-slate-800">{grievance.original_text}</p>
        {grievance.translated_text && grievance.translated_text !== grievance.original_text ? (
          <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
            <span className="font-medium">Translated ({grievance.original_language} → en): </span>
            {grievance.translated_text}
          </p>
        ) : null}
        <dl className="grid gap-3 text-sm sm:grid-cols-3">
          <div><dt className="text-slate-500">Category</dt><dd>{grievance.category?.name ?? '—'}{grievance.subcategory ? ` · ${grievance.subcategory.name}` : ''}</dd></div>
          <div><dt className="text-slate-500">Department</dt><dd>{grievance.department?.name ?? '—'}</dd></div>
          <div><dt className="text-slate-500">Ward</dt><dd>{grievance.ward?.name ?? '—'}</dd></div>
          <div><dt className="text-slate-500">Officer</dt><dd>{grievance.assigned_officer_name ?? 'Unassigned'}</dd></div>
          <div><dt className="text-slate-500">Submitted</dt><dd>{formatDate(grievance.submitted_at)}</dd></div>
          <div><dt className="text-slate-500">SLA deadline</dt><dd>{formatDate(grievance.deadline)}</dd></div>
          <div><dt className="text-slate-500">Location</dt><dd>{grievance.address_text ?? '—'}</dd></div>
          <div><dt className="text-slate-500">Sentiment</dt><dd>{grievance.sentiment ?? '—'}</dd></div>
          <div><dt className="text-slate-500">AI confidence</dt><dd>{grievance.ai_confidence != null ? `${Math.round(grievance.ai_confidence * 100)}%` : '—'}</dd></div>
        </dl>
        {grievance.duplicate_of_id ? (
          <p className="rounded-lg bg-indigo-50 p-3 text-sm text-indigo-700">
            Merged as a duplicate (similarity {Math.round((grievance.duplicate_score ?? 0) * 100)}%). Updates follow the
            master grievance.
          </p>
        ) : null}
        {grievance.related_grievances.length > 0 ? (
          <p className="text-sm text-slate-600">Linked duplicates: {grievance.related_grievances.join(', ')}</p>
        ) : null}
      </div>

      {grievance.ai_routing_reason ? (
        <div className="card">
          <h2 className="mb-2 font-semibold">Why the AI routed it this way</h2>
          <pre className="whitespace-pre-wrap font-sans text-sm text-slate-700">{grievance.ai_routing_reason}</pre>
          {analysis ? (
            <div className="mt-3 grid gap-2 text-sm sm:grid-cols-4">
              <span>Severity: <b>{analysis.severity ?? '—'}</b></span>
              <span>Urgency: <b>{analysis.urgency_score ?? '—'}</b></span>
              <span>Affected: <b>{analysis.affected_population ?? '—'}</b></span>
              <span>Score: <b>{analysis.priority_score ?? '—'}</b></span>
            </div>
          ) : null}
        </div>
      ) : null}

      {grievance.attachments.length > 0 ? (
        <div className="card">
          <h2 className="mb-2 font-semibold">Attachments</h2>
          <div className="flex flex-wrap gap-3">
            {grievance.attachments.map((attachment) => (
              <a key={attachment.id} href={attachment.file_url} target="_blank" rel="noreferrer" className="text-sm text-blue-600 underline">
                {attachment.file_name ?? attachment.file_type}
              </a>
            ))}
          </div>
        </div>
      ) : null}

      <div className="card">
        <h2 className="mb-3 font-semibold">Status timeline</h2>
        <ol className="space-y-3">
          {grievance.history.map((entry, index) => (
            <li key={`${entry.new_status}-${index}`} className="flex gap-3">
              <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-blue-500" />
              <div>
                <p className="text-sm font-medium">{entry.new_status.replace(/_/g, ' ')}</p>
                <p className="text-xs text-slate-500">{formatDate(entry.created_at)}</p>
                {entry.remarks ? <p className="text-sm text-slate-600">{entry.remarks}</p> : null}
              </div>
            </li>
          ))}
        </ol>
      </div>

      {message ? <p className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">{message}</p> : null}
      <ErrorText message={error} />

      {isStaff ? (
        <div className="card space-y-3">
          <h2 className="font-semibold">Officer action</h2>
          <div className="grid gap-3 sm:grid-cols-3">
            <select className="input" value={status} onChange={(event) => setStatus(event.target.value)}>
              {OFFICER_STATUSES.map((option) => (
                <option key={option} value={option}>{option.replace(/_/g, ' ')}</option>
              ))}
            </select>
            <input className="input sm:col-span-2" placeholder="Remarks for the citizen" value={remarks} onChange={(event) => setRemarks(event.target.value)} />
          </div>
          <button
            type="button"
            className="btn-primary"
            onClick={() => act(() => api.updateStatus(grievance.id, status, remarks), 'Status updated')}
          >
            Update status
          </button>
        </div>
      ) : null}

      {canGiveFeedback ? (
        <div className="card space-y-3">
          <h2 className="font-semibold">Your feedback</h2>
          <div className="flex items-center gap-2">
            {[1, 2, 3, 4, 5].map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => setRating(value)}
                className={`h-9 w-9 rounded-full text-sm font-semibold ${
                  rating >= value ? 'bg-amber-400 text-white' : 'bg-slate-100 text-slate-500'
                }`}
              >
                {value}
              </button>
            ))}
          </div>
          <input className="input" placeholder="Comments (optional)" value={comment} onChange={(event) => setComment(event.target.value)} />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className="btn-primary"
              onClick={() => act(() => api.feedback(grievance.id, rating, comment, true), 'Thanks for the feedback')}
            >
              Submit feedback
            </button>
          </div>
          <div className="border-t border-slate-200 pt-3">
            <label className="label" htmlFor="reopen">Not actually fixed? Reopen it</label>
            <div className="flex gap-2">
              <input id="reopen" className="input" placeholder="Why are you reopening?" value={reopenReason} onChange={(event) => setReopenReason(event.target.value)} />
              <button
                type="button"
                className="btn-secondary whitespace-nowrap"
                onClick={() => act(() => api.reopen(grievance.id, reopenReason), 'Grievance reopened')}
              >
                Reopen
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}
