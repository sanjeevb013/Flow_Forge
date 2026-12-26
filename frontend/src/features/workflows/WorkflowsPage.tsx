import { Boxes, History, Plus, Trash2, Workflow } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useCreateWorkflow, useDeleteWorkflow, useStats, useWorkflows } from '@/api/hooks'
import { Button, IconButton } from '@/components/ui/Button'
import { EmptyState, ErrorNote, PageHeader, Spinner } from '@/components/ui/Feedback'
import { Input, Label, Textarea } from '@/components/ui/Form'
import { Modal } from '@/components/ui/Modal'
import { formatNumber, timeAgo } from '@/lib/format'

function StatCard({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-xl border border-line bg-white px-4 py-3.5">
      <p className="text-xs font-medium text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold tracking-tight">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-slate-500">{hint}</p>}
    </div>
  )
}

function StatsRow() {
  const { data } = useStats()
  if (!data) return null
  const finished = data.completed_runs + data.failed_runs
  const successRate = finished ? `${Math.round((data.completed_runs / finished) * 100)}% succeeded` : 'No finished runs yet'
  return (
    <div className="mb-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
      <StatCard label="Workflows" value={formatNumber(data.workflows)} />
      <StatCard label="Runs" value={formatNumber(data.runs)} hint={successRate} />
      <StatCard label="Documents indexed" value={formatNumber(data.documents)} hint={`${data.knowledge_bases} knowledge base(s)`} />
      <StatCard label="Tokens used" value={formatNumber(data.total_tokens)} />
    </div>
  )
}

function CreateWorkflowModal({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate()
  const create = useCreateWorkflow()
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')

  const submit = () =>
    create.mutate({ name: name.trim(), description }, { onSuccess: (workflow) => navigate(`/workflows/${workflow.id}`) })

  return (
    <Modal
      title="New workflow"
      description="You can add and connect nodes on the canvas next."
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Cancel</Button>
          <Button variant="primary" loading={create.isPending} disabled={!name.trim()} onClick={submit}>
            Create workflow
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Label label="Name">
          <Input autoFocus value={name} onChange={(event) => setName(event.target.value)} placeholder="Refund assistant" />
        </Label>
        <Label label="Description">
          <Textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="What does this workflow do?" />
        </Label>
        <ErrorNote error={create.error} />
      </div>
    </Modal>
  )
}

export function WorkflowsPage() {
  const { data: workflows, isLoading, error } = useWorkflows()
  const remove = useDeleteWorkflow()
  const [creating, setCreating] = useState(false)

  const confirmDelete = (id: string, name: string) => {
    if (window.confirm(`Delete "${name}" and all of its runs?`)) remove.mutate(id)
  }

  return (
    <>
      <PageHeader
        title="Workflows"
        description="Build LLM pipelines visually: chain agents, ground them with RAG and protect them with guardrails."
        action={
          <Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setCreating(true)}>
            New workflow
          </Button>
        }
      />
      <StatsRow />
      <ErrorNote error={error ?? remove.error} className="mb-4" />

      {isLoading && <Spinner />}
      {workflows?.length === 0 && (
        <EmptyState
          icon={Workflow}
          title="No workflows yet"
          description="Create your first workflow and drag nodes onto the canvas."
          action={
            <Button variant="primary" onClick={() => setCreating(true)}>
              New workflow
            </Button>
          }
        />
      )}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {workflows?.map((workflow) => (
          <Link
            key={workflow.id}
            to={`/workflows/${workflow.id}`}
            className="group flex flex-col rounded-xl border border-line bg-white p-5 transition-shadow hover:border-brand-300 hover:shadow-md"
          >
            <div className="flex items-start justify-between gap-2">
              <span className="flex size-9 items-center justify-center rounded-lg bg-brand-50 text-brand-700">
                <Workflow className="size-4.5" />
              </span>
              <IconButton
                label={`Delete ${workflow.name}`}
                danger
                className="opacity-0 group-hover:opacity-100 focus:opacity-100"
                onClick={(event) => {
                  event.preventDefault()
                  confirmDelete(workflow.id, workflow.name)
                }}
              >
                <Trash2 className="size-4" />
              </IconButton>
            </div>
            <h3 className="mt-3 text-[15px] font-semibold">{workflow.name}</h3>
            <p className="mt-1 line-clamp-3 flex-1 text-[13px] leading-relaxed text-slate-500">
              {workflow.description || 'No description'}
            </p>
            <div className="mt-4 flex items-center gap-4 border-t border-line pt-3 text-xs text-slate-500">
              <span className="flex items-center gap-1">
                <Boxes className="size-3.5" /> {workflow.node_count} nodes
              </span>
              <span className="flex items-center gap-1">
                <History className="size-3.5" /> {workflow.run_count} runs
              </span>
              <span className="ml-auto">Edited {timeAgo(workflow.updated_at)}</span>
            </div>
          </Link>
        ))}
      </div>

      {creating && <CreateWorkflowModal onClose={() => setCreating(false)} />}
    </>
  )
}
