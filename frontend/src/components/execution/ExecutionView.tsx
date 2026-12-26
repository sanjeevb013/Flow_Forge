import clsx from 'clsx'
import { ChevronRight, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { ErrorNote } from '@/components/ui/Feedback'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { durationBetween, formatDuration, formatNumber, humanize } from '@/lib/format'
import { nodeMeta } from '@/lib/nodeMeta'
import type { ExecutionDetail, ExecutionStep, GuardrailResult, Json } from '@/types'

interface Source {
  index: number
  document: string
  content: string
}

interface ToolCall {
  tool: string
  args: Json
  result: Json
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h4 className="mb-1.5 text-[11px] font-semibold tracking-wide text-slate-500 uppercase">{title}</h4>
      {children}
    </div>
  )
}

function JsonBlock({ value }: { value: unknown }) {
  return (
    <pre className="thin-scroll max-h-56 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-xs leading-relaxed text-slate-100">
      {JSON.stringify(value, null, 2)}
    </pre>
  )
}

function TextBlock({ text }: { text: string }) {
  return (
    <div className="thin-scroll max-h-72 overflow-auto rounded-lg border border-line bg-white p-3 text-[13px] leading-relaxed whitespace-pre-wrap">
      {text}
    </div>
  )
}

function GuardrailRow({ result }: { result: GuardrailResult }) {
  const details = Object.entries(result.details ?? {}).filter(([, value]) => value !== null && value !== '')
  return (
    <div className="rounded-lg border border-line bg-white px-3 py-2">
      <div className="flex items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 text-[13px] font-medium">
          <ShieldCheck className="size-3.5 text-slate-400" />
          {result.label}
          <span className="font-normal text-slate-400">· {result.stage === 'pre' ? 'on input' : 'on output'}</span>
        </span>
        <StatusBadge status={result.status} />
      </div>
      {result.message && <p className="mt-1 text-xs text-slate-600">{result.message}</p>}
      {details.length > 0 && (
        <p className="mt-1 font-mono text-[11px] break-words text-slate-500">
          {details.map(([key, value]) => `${key}: ${typeof value === 'object' ? JSON.stringify(value) : value}`).join('  ·  ')}
        </p>
      )}
    </div>
  )
}

function StepBody({ step }: { step: ExecutionStep }) {
  const output = step.output_data ?? {}
  const text = typeof output.text === 'string' ? output.text : null
  const sources = Array.isArray(output.sources) ? (output.sources as Source[]) : []
  const toolCalls = Array.isArray(output.tool_calls) ? (output.tool_calls as ToolCall[]) : []
  const { text: _text, sources: _sources, tool_calls: _calls, ...rest } = output
  const hasRest = Object.keys(rest).length > 0

  return (
    <div className="space-y-4 border-t border-line bg-slate-50/70 px-4 py-4">
      <ErrorNote error={step.error} />

      {step.guardrail_results.length > 0 && (
        <Section title="Guardrails">
          <div className="space-y-1.5">
            {step.guardrail_results.map((result, index) => (
              <GuardrailRow key={index} result={result} />
            ))}
          </div>
        </Section>
      )}

      {text !== null && (
        <Section title="Output">
          <TextBlock text={text || '(empty)'} />
        </Section>
      )}

      {toolCalls.length > 0 && (
        <Section title={`Tool calls (${toolCalls.length})`}>
          <div className="space-y-1.5">
            {toolCalls.map((call, index) => (
              <div key={index} className="rounded-lg border border-line bg-white px-3 py-2 font-mono text-xs">
                <p className="font-semibold text-amber-700">
                  {call.tool}({JSON.stringify(call.args)})
                </p>
                <p className="mt-1 line-clamp-4 break-words text-slate-600">→ {JSON.stringify(call.result)}</p>
              </div>
            ))}
          </div>
        </Section>
      )}

      {sources.length > 0 && (
        <Section title={`Retrieved passages (${sources.length})`}>
          <div className="space-y-1.5">
            {sources.map((source) => (
              <details key={source.index} className="rounded-lg border border-line bg-white px-3 py-2 text-xs">
                <summary className="cursor-pointer font-medium text-slate-700">
                  [{source.index}] {source.document}
                </summary>
                <p className="mt-2 leading-relaxed whitespace-pre-wrap text-slate-600">{source.content}</p>
              </details>
            ))}
          </div>
        </Section>
      )}

      {hasRest && (
        <Section title={text === null ? 'Output' : 'Other output'}>
          <JsonBlock value={rest} />
        </Section>
      )}

      {step.input_data && Object.keys(step.input_data).length > 0 && (
        <Section title="Resolved input">
          <JsonBlock value={step.input_data} />
        </Section>
      )}

      {step.logs.length > 0 && (
        <Section title="Log">
          <ul className="space-y-0.5 font-mono text-xs text-slate-600">
            {step.logs.map((line, index) => (
              <li key={index}>{line}</li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  )
}

function StepRow({ step, defaultOpen }: { step: ExecutionStep; defaultOpen: boolean }) {
  const [open, setOpen] = useState(defaultOpen)
  const { icon: Icon, tile } = nodeMeta(step.node_type)
  const tokens = step.prompt_tokens + step.completion_tokens
  const flagged = step.guardrail_results.filter((result) => result.status !== 'passed').length
  const expandable = step.status !== 'skipped'

  return (
    <li className="overflow-hidden rounded-xl border border-line bg-white">
      <button
        type="button"
        disabled={!expandable}
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-3 px-3 py-2.5 text-left hover:bg-slate-50 disabled:cursor-default disabled:hover:bg-white"
      >
        <ChevronRight className={clsx('size-4 shrink-0 text-slate-400 transition-transform', open && 'rotate-90', !expandable && 'invisible')} />
        <span className={clsx('flex size-7 shrink-0 items-center justify-center rounded-lg', tile)}>
          <Icon className="size-3.5" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13px] font-medium">{step.node_label}</span>
          <span className="block text-xs text-slate-500">
            {humanize(step.node_type)}
            {step.status !== 'skipped' && step.status !== 'running' && ` · ${formatDuration(step.duration_ms)}`}
            {tokens > 0 && ` · ${formatNumber(tokens)} tokens`}
            {flagged > 0 && ` · ${flagged} guardrail ${flagged === 1 ? 'flag' : 'flags'}`}
          </span>
        </span>
        <StatusBadge status={step.status} />
      </button>
      {open && expandable && <StepBody step={step} />}
    </li>
  )
}

/** Full read-out of one run: status, final result and an expandable trace of every step. */
export function ExecutionView({ execution }: { execution: ExecutionDetail }) {
  const result = execution.output_data
  const resultText = typeof result?.text === 'string' ? result.text : null
  const inputs = Object.entries(execution.input_data ?? {})

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
        <StatusBadge status={execution.status} />
        <span>{durationBetween(execution.started_at, execution.finished_at)}</span>
        <span>{formatNumber(execution.total_tokens)} tokens</span>
      </div>

      <ErrorNote error={execution.error} />

      {inputs.length > 0 && (
        <Section title="Run input">
          <dl className="space-y-1 rounded-lg border border-line bg-white p-3 text-[13px]">
            {inputs.map(([key, value]) => (
              <div key={key} className="flex gap-2">
                <dt className="shrink-0 font-medium text-slate-500">{key}:</dt>
                <dd className="whitespace-pre-wrap">{String(value)}</dd>
              </div>
            ))}
          </dl>
        </Section>
      )}

      {execution.status === 'completed' && (
        <Section title="Result">
          {resultText !== null ? <TextBlock text={resultText || '(empty)'} /> : <JsonBlock value={result} />}
        </Section>
      )}

      <Section title="Steps">
        <ol className="space-y-1.5">
          {execution.steps.map((step) => (
            <StepRow key={step.id} step={step} defaultOpen={step.status === 'failed' || step.status === 'blocked'} />
          ))}
          {execution.steps.length === 0 && <li className="text-[13px] text-slate-500">Waiting for the first step…</li>}
        </ol>
      </Section>
    </div>
  )
}
