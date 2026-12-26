import { Handle, type NodeProps, Position } from '@xyflow/react'
import clsx from 'clsx'
import { ShieldCheck } from 'lucide-react'
import { memo } from 'react'
import { useLibrary } from '@/api/hooks'
import { nodeMeta } from '@/lib/nodeMeta'
import { type FlowNode as FlowNodeType, useBuilder } from '../store'

const STATUS_RING: Record<string, string> = {
  running: 'border-sky-400 ring-4 ring-sky-100 animate-pulse',
  completed: 'border-emerald-400 ring-4 ring-emerald-50',
  failed: 'border-rose-400 ring-4 ring-rose-50',
  blocked: 'border-rose-400 ring-4 ring-rose-50',
  skipped: 'border-line opacity-50',
}

function FlowNodeComponent({ id, data, selected }: NodeProps<FlowNodeType>) {
  const { data: library } = useLibrary()
  const status = useBuilder((state) => state.stepStatus[id])
  const spec = library?.nodes.find((node) => node.type === data.kind)
  const { icon: Icon, tile } = nodeMeta(data.kind)
  const handles = spec?.handles ?? []
  const activeRails = data.guardrails.filter((rail) => rail.enabled).length

  return (
    <div
      className={clsx(
        'w-52 rounded-xl border bg-white px-3 py-2.5 shadow-sm transition-shadow hover:shadow-md',
        status ? STATUS_RING[status] : selected ? 'border-brand-500 ring-4 ring-brand-100' : 'border-line',
      )}
    >
      {data.kind !== 'start' && <Handle type="target" position={Position.Left} />}

      <div className="flex items-center gap-2.5">
        <span className={clsx('flex size-8 shrink-0 items-center justify-center rounded-lg', tile)}>
          <Icon className="size-4" />
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-[13px] leading-tight font-semibold">{data.label}</p>
          <p className="truncate text-[11px] text-slate-500">{spec?.label ?? data.kind}</p>
        </div>
        {activeRails > 0 && (
          <span
            title={`${activeRails} guardrail(s)`}
            className="flex items-center gap-0.5 rounded-md bg-brand-50 px-1.5 py-0.5 text-[11px] font-semibold text-brand-700"
          >
            <ShieldCheck className="size-3" />
            {activeRails}
          </span>
        )}
      </div>

      {handles.length > 0 ? (
        // Branching nodes get one labelled output per branch, spaced down the right edge.
        handles.map((handle, index) => (
          <Handle
            key={handle}
            id={handle}
            type="source"
            position={Position.Right}
            style={{ top: `${((index + 1) / (handles.length + 1)) * 100}%` }}
          />
        ))
      ) : (
        data.kind !== 'end' && <Handle type="source" position={Position.Right} />
      )}
    </div>
  )
}

export const FlowNode = memo(FlowNodeComponent)
