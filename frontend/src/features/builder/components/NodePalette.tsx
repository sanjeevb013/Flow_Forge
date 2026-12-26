import clsx from 'clsx'
import type { DragEvent } from 'react'
import { nodeMeta } from '@/lib/nodeMeta'
import type { NodeSpec } from '@/types'

export const DRAG_TYPE = 'application/flowforge-node'

interface NodePaletteProps {
  specs: NodeSpec[]
  hasStart: boolean
  onAdd: (spec: NodeSpec) => void
}

export function NodePalette({ specs, hasStart, onAdd }: NodePaletteProps) {
  const categories = [...new Set(specs.map((spec) => spec.category))]

  const onDragStart = (event: DragEvent, spec: NodeSpec) => {
    event.dataTransfer.setData(DRAG_TYPE, spec.type)
    event.dataTransfer.effectAllowed = 'move'
  }

  return (
    <aside className="thin-scroll w-56 shrink-0 overflow-y-auto border-r border-line bg-white p-4">
      <p className="text-xs leading-relaxed text-slate-500">Drag a node onto the canvas, or click to add it.</p>
      {categories.map((category) => (
        <div key={category} className="mt-5">
          <h3 className="mb-2 text-[11px] font-semibold tracking-wide text-slate-500 uppercase">{category}</h3>
          <div className="space-y-1.5">
            {specs
              .filter((spec) => spec.category === category)
              .map((spec) => {
                const { icon: Icon, tile } = nodeMeta(spec.type)
                // A workflow has exactly one Start node, so the tile is disabled once it exists.
                const disabled = spec.type === 'start' && hasStart
                return (
                  <button
                    key={spec.type}
                    type="button"
                    draggable={!disabled}
                    disabled={disabled}
                    onDragStart={(event) => onDragStart(event, spec)}
                    onClick={() => onAdd(spec)}
                    title={spec.description}
                    className={clsx(
                      'flex w-full items-start gap-2.5 rounded-lg border border-line bg-white p-2.5 text-left transition-colors',
                      disabled ? 'opacity-40' : 'cursor-grab hover:border-brand-300 hover:bg-brand-50/40 active:cursor-grabbing',
                    )}
                  >
                    <span className={clsx('flex size-7 shrink-0 items-center justify-center rounded-lg', tile)}>
                      <Icon className="size-3.5" />
                    </span>
                    <span className="min-w-0">
                      <span className="block text-[13px] font-medium">{spec.label}</span>
                      <span className="line-clamp-2 text-[11px] leading-snug text-slate-500">{spec.description}</span>
                    </span>
                  </button>
                )
              })}
          </div>
        </div>
      ))}
    </aside>
  )
}
