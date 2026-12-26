import { ReactFlowProvider } from '@xyflow/react'
import clsx from 'clsx'
import { ArrowLeft, Play, Save } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useExecution, useLibrary, useRunWorkflow, useSaveWorkflow, useWorkflow } from '@/api/hooks'
import { ExecutionView } from '@/components/execution/ExecutionView'
import { Button } from '@/components/ui/Button'
import { ErrorNote, Spinner } from '@/components/ui/Feedback'
import type { Json, NodeSpec, StepStatus } from '@/types'
import { Canvas } from './components/Canvas'
import { ConfigPanel, inputFieldNames } from './components/ConfigPanel'
import { NodePalette } from './components/NodePalette'
import { RunDialog } from './components/RunDialog'
import { useBuilder } from './store'

type PanelTab = 'configure' | 'run'

export function BuilderPage() {
  const { id = '' } = useParams()
  const { data: workflow, error: loadError } = useWorkflow(id)
  const { data: library } = useLibrary()
  const save = useSaveWorkflow(id)
  const run = useRunWorkflow(id)

  const { name, nodes, dirty, selectedId, load, setMeta, addNode, markSaved, setStepStatus, toPayload } = useBuilder()
  const [tab, setTab] = useState<PanelTab>('configure')
  const [runDialogOpen, setRunDialogOpen] = useState(false)
  const [lastInput, setLastInput] = useState<Json>({})
  const [executionId, setExecutionId] = useState<string | null>(null)
  const { data: execution } = useExecution(executionId)

  // The store is filled once per workflow; later refetches must not overwrite edits in progress.
  const loadedId = useRef<string | null>(null)
  useEffect(() => {
    if (workflow && loadedId.current !== workflow.id) {
      loadedId.current = workflow.id
      load(workflow)
      setExecutionId(null)
      setTab('configure')
    }
  }, [workflow, load])

  useEffect(() => {
    if (selectedId) setTab('configure')
  }, [selectedId])

  // Mirror the polled run onto the canvas so each node shows its own status.
  useEffect(() => {
    if (!execution) return
    setStepStatus(Object.fromEntries(execution.steps.map((step) => [step.node_id, step.status as StepStatus])))
  }, [execution, setStepStatus])

  useEffect(() => {
    if (!dirty) return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])

  const saveNow = async () => {
    await save.mutateAsync(toPayload())
    markSaved()
  }

  const startRun = async (input: Json) => {
    setLastInput(input)
    try {
      if (useBuilder.getState().dirty) await saveNow()
      const started = await run.mutateAsync(input)
      setExecutionId(started.id)
      setTab('run')
      setRunDialogOpen(false)
    } catch {
      // The failed mutation keeps its error, which the dialog shows.
    }
  }

  const addFromPalette = (spec: NodeSpec) => {
    const rightmost = nodes.reduce((best, node) => (node.position.x > best.position.x ? node : best), nodes[0])
    addNode(spec, rightmost ? { x: rightmost.position.x + 280, y: rightmost.position.y } : { x: 80, y: 200 })
  }

  if (loadError) {
    return (
      <div className="mx-auto max-w-md p-10">
        <ErrorNote error={loadError} />
        <Link to="/workflows" className="mt-4 inline-block text-[13px] font-medium text-brand-700 hover:underline">
          Back to workflows
        </Link>
      </div>
    )
  }
  if (!workflow || !library) return <Spinner label="Loading workflow" />

  return (
    <div className="flex h-full flex-col bg-white">
      <header className="flex h-14 shrink-0 items-center gap-3 border-b border-line px-4">
        <Link to="/workflows" aria-label="Back to workflows" className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100">
          <ArrowLeft className="size-4" />
        </Link>
        <input
          aria-label="Workflow name"
          value={name}
          onChange={(event) => setMeta({ name: event.target.value })}
          className="min-w-0 flex-1 rounded-md px-2 py-1 text-[15px] font-semibold hover:bg-slate-50 focus:bg-slate-50 focus:outline-none"
        />
        <span className={clsx('text-xs', dirty ? 'text-amber-600' : 'text-slate-400')}>
          {dirty ? 'Unsaved changes' : 'All changes saved'}
        </span>
        <Button icon={<Save className="size-4" />} loading={save.isPending} disabled={!dirty} onClick={() => saveNow().catch(() => undefined)}>
          Save
        </Button>
        <Button
          variant="primary"
          icon={<Play className="size-4" />}
          onClick={() => {
            run.reset()
            save.reset()
            setRunDialogOpen(true)
          }}
        >
          Run
        </Button>
      </header>
      {save.error && !runDialogOpen && <ErrorNote error={save.error} className="m-3" />}

      <div className="flex min-h-0 flex-1">
        <NodePalette specs={library.nodes} hasStart={nodes.some((node) => node.data.kind === 'start')} onAdd={addFromPalette} />

        <div className="min-w-0 flex-1 bg-canvas">
          <ReactFlowProvider>
            <Canvas specs={library.nodes} />
          </ReactFlowProvider>
        </div>

        <aside className="flex w-[360px] shrink-0 flex-col border-l border-line bg-white">
          <div className="flex shrink-0 gap-1 border-b border-line p-2">
            {(['configure', 'run'] as const).map((name) => (
              <button
                key={name}
                type="button"
                onClick={() => setTab(name)}
                className={clsx(
                  'flex-1 rounded-lg py-1.5 text-[13px] font-medium transition-colors',
                  tab === name ? 'bg-brand-50 text-brand-800' : 'text-slate-500 hover:bg-slate-100',
                )}
              >
                {name === 'run' ? 'Last run' : 'Configure'}
              </button>
            ))}
          </div>
          <div className="min-h-0 flex-1">
            {tab === 'configure' ? (
              <ConfigPanel library={library} />
            ) : (
              <div className="thin-scroll h-full overflow-y-auto p-4">
                {execution ? (
                  <ExecutionView execution={execution} />
                ) : (
                  <p className="px-6 py-16 text-center text-[13px] leading-relaxed text-slate-500">
                    {executionId ? 'Starting the run…' : 'Press Run to execute this workflow and watch each step here.'}
                  </p>
                )}
              </div>
            )}
          </div>
        </aside>
      </div>

      {runDialogOpen && (
        <RunDialog
          fields={inputFieldNames(nodes)}
          initial={lastInput}
          running={save.isPending || run.isPending}
          error={save.error ?? run.error}
          onRun={startRun}
          onClose={() => setRunDialogOpen(false)}
        />
      )}
    </div>
  )
}
