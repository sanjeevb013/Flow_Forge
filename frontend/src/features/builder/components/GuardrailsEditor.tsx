import { Plus, ShieldCheck, Trash2 } from 'lucide-react'
import { Select, Toggle } from '@/components/ui/Form'
import { IconButton } from '@/components/ui/Button'
import type { GuardrailConfig, GuardrailSpec } from '@/types'
import { DynamicField } from './DynamicField'

interface GuardrailsEditorProps {
  specs: GuardrailSpec[]
  value: GuardrailConfig[]
  onChange: (value: GuardrailConfig[]) => void
}

const stageLabel = (stages: string[]) =>
  stages.length === 2 ? 'Input and output' : stages[0] === 'pre' ? 'Checks input' : 'Checks output'

export function GuardrailsEditor({ specs, value, onChange }: GuardrailsEditorProps) {
  const update = (index: number, patch: Partial<GuardrailConfig>) =>
    onChange(value.map((rail, position) => (position === index ? { ...rail, ...patch } : rail)))

  const add = (spec: GuardrailSpec) =>
    onChange([
      ...value,
      {
        type: spec.type,
        action: spec.actions[0],
        config: Object.fromEntries(spec.fields.map((field) => [field.key, field.default])),
        enabled: true,
      },
    ])

  const unused = specs.filter((spec) => !value.some((rail) => rail.type === spec.type))

  return (
    <div className="space-y-3">
      {value.length === 0 && (
        <p className="rounded-lg border border-dashed border-slate-300 px-3 py-6 text-center text-xs leading-relaxed text-slate-500">
          No guardrails on this node. Add one below to check its input or output on every run.
        </p>
      )}

      {value.map((rail, index) => {
        const spec = specs.find((item) => item.type === rail.type)
        if (!spec) return null
        return (
          <div key={`${rail.type}-${index}`} className="rounded-xl border border-line bg-white">
            <div className="flex items-center gap-2 border-b border-line px-3 py-2.5">
              <ShieldCheck className="size-4 shrink-0 text-brand-600" />
              <div className="min-w-0 flex-1">
                <p className="text-[13px] font-semibold">{spec.label}</p>
                <p className="text-[11px] text-slate-500">{stageLabel(spec.stages)}</p>
              </div>
              <Toggle label={`Enable ${spec.label}`} checked={rail.enabled} onChange={(enabled) => update(index, { enabled })} />
              <IconButton label={`Remove ${spec.label}`} danger onClick={() => onChange(value.filter((_, position) => position !== index))}>
                <Trash2 className="size-4" />
              </IconButton>
            </div>
            <div className="space-y-3 p-3">
              <p className="text-xs leading-relaxed text-slate-500">{spec.description}</p>
              <label className="block">
                <span className="mb-1.5 block text-[13px] font-medium text-slate-700">When it triggers</span>
                <Select value={rail.action} onChange={(event) => update(index, { action: event.target.value })}>
                  {spec.actions.map((action) => (
                    <option key={action} value={action}>
                      {action === 'block' ? 'Block: stop the run' : action === 'warn' ? 'Warn: record it and continue' : 'Redact: mask it and continue'}
                    </option>
                  ))}
                </Select>
              </label>
              {spec.fields.map((field) => (
                <DynamicField
                  key={field.key}
                  field={field}
                  value={rail.config[field.key]}
                  onChange={(fieldValue) => update(index, { config: { ...rail.config, [field.key]: fieldValue } })}
                />
              ))}
            </div>
          </div>
        )
      })}

      {unused.length > 0 && (
        <div>
          <h4 className="mb-1.5 text-[11px] font-semibold tracking-wide text-slate-500 uppercase">Add a guardrail</h4>
          <div className="space-y-1.5">
            {unused.map((spec) => (
              <button
                key={spec.type}
                type="button"
                onClick={() => add(spec)}
                className="flex w-full items-start gap-2 rounded-lg border border-line bg-white px-3 py-2 text-left hover:border-brand-300 hover:bg-brand-50/40"
              >
                <Plus className="mt-0.5 size-4 shrink-0 text-brand-600" />
                <span>
                  <span className="block text-[13px] font-medium">{spec.label}</span>
                  <span className="block text-[11px] leading-snug text-slate-500">{spec.description}</span>
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
