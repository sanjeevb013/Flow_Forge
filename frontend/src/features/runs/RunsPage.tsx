import { ArrowLeft, History } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useExecution, useExecutions } from '@/api/hooks'
import { ExecutionView } from '@/components/execution/ExecutionView'
import { EmptyState, ErrorNote, PageHeader, Spinner } from '@/components/ui/Feedback'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { durationBetween, formatNumber, timeAgo } from '@/lib/format'

export function RunsPage() {
  const navigate = useNavigate()
  const { data: runs, isLoading, error } = useExecutions()

  return (
    <>
      <PageHeader title="Runs" description="Every execution, with a step-by-step trace of prompts, outputs and guardrail verdicts." />
      <ErrorNote error={error} className="mb-4" />
      {isLoading && <Spinner />}
      {runs?.length === 0 && (
        <EmptyState icon={History} title="No runs yet" description="Open a workflow and press Run to see its trace here." />
      )}
      {runs && runs.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-line bg-white">
          <table className="w-full text-left text-[13px]">
            <thead className="border-b border-line bg-slate-50 text-xs text-slate-500">
              <tr>
                <th className="px-4 py-2.5 font-medium">Workflow</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Duration</th>
                <th className="px-4 py-2.5 font-medium">Tokens</th>
                <th className="px-4 py-2.5 font-medium">Started</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {runs.map((run) => (
                <tr key={run.id} onClick={() => navigate(`/runs/${run.id}`)} className="cursor-pointer hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <Link to={`/runs/${run.id}`} className="font-medium hover:text-brand-700">
                      {run.workflow_name}
                    </Link>
                    {run.error && <p className="mt-0.5 line-clamp-1 max-w-md text-xs text-rose-600">{run.error}</p>}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={run.status} />
                  </td>
                  <td className="px-4 py-3 text-slate-600">{durationBetween(run.started_at, run.finished_at)}</td>
                  <td className="px-4 py-3 text-slate-600">{formatNumber(run.total_tokens)}</td>
                  <td className="px-4 py-3 text-slate-600">{timeAgo(run.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}

export function RunDetailPage() {
  const { id = '' } = useParams()
  const { data: execution, isLoading, error } = useExecution(id)

  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/runs" className="mb-4 inline-flex items-center gap-1.5 text-[13px] text-slate-500 hover:text-brand-700">
        <ArrowLeft className="size-4" /> All runs
      </Link>
      <PageHeader
        title={execution?.workflow_name ?? 'Run'}
        description={execution ? `Started ${timeAgo(execution.created_at)}` : 'Loading run'}
        action={
          execution && (
            <Link to={`/workflows/${execution.workflow_id}`} className="text-[13px] font-medium text-brand-700 hover:underline">
              Open workflow
            </Link>
          )
        }
      />
      <ErrorNote error={error} />
      {isLoading && <Spinner />}
      {execution && <ExecutionView execution={execution} />}
    </div>
  )
}
