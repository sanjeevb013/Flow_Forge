import clsx from 'clsx'
import { humanize } from '@/lib/format'

const TONES: Record<string, string> = {
  completed: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  passed: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  ready: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  running: 'bg-sky-50 text-sky-700 ring-sky-200',
  processing: 'bg-sky-50 text-sky-700 ring-sky-200',
  pending: 'bg-slate-100 text-slate-600 ring-slate-200',
  skipped: 'bg-slate-100 text-slate-500 ring-slate-200',
  warned: 'bg-amber-50 text-amber-700 ring-amber-200',
  redacted: 'bg-violet-50 text-violet-700 ring-violet-200',
  blocked: 'bg-rose-50 text-rose-700 ring-rose-200',
  failed: 'bg-rose-50 text-rose-700 ring-rose-200',
  error: 'bg-rose-50 text-rose-700 ring-rose-200',
}

const LIVE = new Set(['running', 'processing', 'pending'])

export function StatusBadge({ status, className }: { status: string; className?: string }) {
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium capitalize ring-1 ring-inset',
        TONES[status] ?? TONES.pending,
        className,
      )}
    >
      <span className={clsx('size-1.5 rounded-full bg-current', LIVE.has(status) && 'animate-pulse')} />
      {humanize(status)}
    </span>
  )
}
