import clsx from 'clsx'
import { MousePointerClick, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { Input, Label } from '@/components/ui/Form'
import type { Library } from '@/types'
import { type FlowNode, useBuilder } from '../store'
import { DynamicField } from './DynamicField'
import { GuardrailsEditor } from './GuardrailsEditor'

/** Names of the run inputs declared on the Start node. */
export function inputFieldNames(nodes: FlowNode[]): string[] {
  const start = nodes.find((node) => node.data.kind === 'start')
  return String(start?.data.config.input_fields ?? '')
    .split(',')
    .map((name) => name.trim())
    .filter(Boolean)
}

/** Template variables a node can reference: run inputs plus the outputs of every other node. */
function availableVariables(nodes: FlowNode[], library: Library, currentId: string): string[] {
  const variables = inputFieldNames(nodes).map((name) => `input.${name}`)
  for (const node of nodes) {
    if (node.id === currentId || node.data.kind === 'start' || node.data.kind === 'end') continue
    const outputs = library.nodes.find((spec) => spec.type === node.data.kind)?.outputs ?? []
    const usable = outputs.filter((output) => output !== 'json' || node.data.config.json_output)
    variables.push(...usable.map((output) => `${node.data.label}.${output}`))
  }
  return variables
}

export function ConfigPanel({ library }: { library: Library }) {
  const nodes = useBuilder((state) => state.nodes)
  const selectedId = useBuilder((state) => state.selectedId)
  const updateNode = useBuilder((state) => state.updateNode)
  const removeNode = useBuilder((state) => state.removeNode)
  const [tab, setTab] = useState<'settings' | 'guardrails'>('settings')

  const node = nodes.find((item) => item.id === selectedId)
  const spec = node && library.nodes.find((item) => item.type === node.data.kind)

  if (!node || !spec) {
    return (
      <div className="flex h-full flex-col items-center justify-center px-8 text-center">
        <MousePointerClick className="size-6 text-slate-300" />
        <p className="mt-3 text-[13px] font-medium text-slate-600">Select a node to configure it</p>
        <p className="mt-1 text-xs leading-relaxed text-slate-500">
          Connect nodes by dragging from the dot on the right of one to the dot on the left of the next.
        </p>
      </div>
    )
  }

  const supportsGuardrails = spec.category === 'Agents'
  const activeTab = supportsGuardrails ? tab : 'settings'
  const variables = availableVariables(nodes, library, node.id)
  const duplicateName = nodes.some((item) => item.id !== node.id && item.data.label.trim() === node.data.label.trim())

  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-line px-4 pt-4">
        <p className="text-xs leading-relaxed text-slate-500">{spec.description}</p>
        {supportsGuardrails && (
          <div className="mt-3 flex gap-4">
            {(['settings', 'guardrails'] as const).map((name) => (
              <button
                key={name}
                type="button"
                onClick={() => setTab(name)}
                className={clsx(
                  '-mb-px border-b-2 pb-2 text-[13px] font-medium capitalize',
                  activeTab === name ? 'border-brand-600 text-brand-700' : 'border-transparent text-slate-500 hover:text-slate-700',
                )}
              >
                {name}
                {name === 'guardrails' && node.data.guardrails.length > 0 && ` (${node.data.guardrails.length})`}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="thin-scroll flex-1 space-y-4 overflow-y-auto p-4">
        {activeTab === 'settings' ? (
          <>
            <Label
              label="Name"
              help={
                duplicateName
                  ? undefined
                  : 'Other nodes refer to this one by name, for example {{' + node.data.label + '.text}}.'
              }
            >
              <Input value={node.data.label} onChange={(event) => updateNode(node.id, { label: event.target.value })} />
              {duplicateName && <span className="mt-1 block text-xs text-rose-600">Another node already has this name.</span>}
            </Label>
            {spec.fields.map((field) => (
              <DynamicField
                key={field.key}
                field={field}
                value={node.data.config[field.key]}
                variables={variables}
                onChange={(value) => updateNode(node.id, { config: { ...node.data.config, [field.key]: value } })}
              />
            ))}
          </>
        ) : (
          <GuardrailsEditor
            specs={library.guardrails}
            value={node.data.guardrails}
            onChange={(guardrails) => updateNode(node.id, { guardrails })}
          />
        )}
      </div>

      <div className="border-t border-line p-3">
        <Button variant="danger" size="sm" icon={<Trash2 className="size-3.5" />} onClick={() => removeNode(node.id)}>
          Delete node
        </Button>
      </div>
    </div>
  )
}
