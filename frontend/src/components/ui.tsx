import type { ReactNode } from 'react'

const STATUS_STYLES: Record<string, string> = {
  SUBMITTED: 'bg-slate-100 text-slate-700',
  ANALYZING: 'bg-purple-100 text-purple-700',
  ASSIGNED: 'bg-blue-100 text-blue-700',
  ACKNOWLEDGED: 'bg-sky-100 text-sky-700',
  IN_PROGRESS: 'bg-amber-100 text-amber-700',
  WAITING_FOR_INFORMATION: 'bg-orange-100 text-orange-700',
  RESOLVED: 'bg-emerald-100 text-emerald-700',
  REJECTED: 'bg-rose-100 text-rose-700',
  REOPENED: 'bg-fuchsia-100 text-fuchsia-700',
  ESCALATED: 'bg-red-100 text-red-700',
  CLOSED: 'bg-slate-200 text-slate-600',
}

const PRIORITY_STYLES: Record<string, string> = {
  LOW: 'bg-slate-100 text-slate-600',
  MEDIUM: 'bg-yellow-100 text-yellow-800',
  HIGH: 'bg-orange-100 text-orange-800',
  CRITICAL: 'bg-red-600 text-white',
}

function Pill({ text, className }: { text: string; className: string }) {
  return (
    <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${className}`}>
      {text.replace(/_/g, ' ')}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  return <Pill text={status} className={STATUS_STYLES[status] ?? 'bg-slate-100 text-slate-700'} />
}

export function PriorityBadge({ priority }: { priority: string | null }) {
  if (!priority) return null
  return <Pill text={priority} className={PRIORITY_STYLES[priority] ?? 'bg-slate-100'} />
}

export function Stat({ label, value, tone = 'text-slate-900' }: { label: string; value: ReactNode; tone?: string }) {
  return (
    <div className="card">
      <p className="text-xs uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 text-2xl font-semibold ${tone}`}>{value}</p>
    </div>
  )
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">{children}</p>
}

export function ErrorText({ message }: { message: string | null }) {
  if (!message) return null
  return <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{message}</p>
}

export function formatDate(value: string | null): string {
  if (!value) return '—'
  const iso = value.endsWith('Z') ? value : `${value}Z`
  return new Date(iso).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}
