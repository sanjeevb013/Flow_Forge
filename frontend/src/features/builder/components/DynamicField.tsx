import { Link } from 'react-router-dom'
import { useKnowledgeBases, useLibrary } from '@/api/hooks'
import { CheckList, Input, Label, Select, Textarea, Toggle } from '@/components/ui/Form'
import type { FieldSpec } from '@/types'

interface DynamicFieldProps {
  field: FieldSpec
  value: unknown
  onChange: (value: unknown) => void
  /** Template variables offered as one-click chips under text areas. */
  variables?: string[]
}

/** Renders the right control for a field described by the backend, so new node settings need no UI code. */
export function DynamicField({ field, value, onChange, variables = [] }: DynamicFieldProps) {
  const { data: knowledgeBases } = useKnowledgeBases()
  const { data: library } = useLibrary()
  const current = value ?? field.default

  if (field.type === 'boolean') {
    return (
      <div className="flex items-start justify-between gap-3">
        <div>
          <span className="block text-[13px] font-medium text-slate-700">{field.label}</span>
          {field.help && <span className="mt-0.5 block text-xs text-slate-500">{field.help}</span>}
        </div>
        <Toggle label={field.label} checked={Boolean(current)} onChange={onChange} />
      </div>
    )
  }

  if (field.type === 'multiselect' || field.type === 'tools') {
    const options =
      field.type === 'tools'
        ? (library?.tools ?? []).map((tool) => ({ value: tool.name, label: tool.label, description: tool.description }))
        : field.options
    return (
      <div>
        <span className="mb-1.5 block text-[13px] font-medium text-slate-700">{field.label}</span>
        <CheckList options={options} value={Array.isArray(current) ? (current as string[]) : []} onChange={onChange} />
        {field.help && <span className="mt-1 block text-xs text-slate-500">{field.help}</span>}
      </div>
    )
  }

  if (field.type === 'knowledge_base') {
    return (
      <Label label={field.label} help={field.help}>
        <Select value={String(current ?? '')} onChange={(event) => onChange(event.target.value || null)}>
          <option value="">Select a knowledge base</option>
          {knowledgeBases?.map((knowledgeBase) => (
            <option key={knowledgeBase.id} value={knowledgeBase.id}>
              {knowledgeBase.name}
            </option>
          ))}
        </Select>
        {knowledgeBases?.length === 0 && (
          <Link to="/knowledge" className="mt-1 block text-xs font-medium text-brand-700 hover:underline">
            Create a knowledge base first
          </Link>
        )}
      </Label>
    )
  }

  if (field.type === 'select') {
    return (
      <Label label={field.label} help={field.help}>
        <Select value={String(current ?? '')} onChange={(event) => onChange(event.target.value)}>
          {field.options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </Select>
      </Label>
    )
  }

  if (field.type === 'number') {
    return (
      <Label label={field.label} help={field.help}>
        <Input
          type="number"
          step="any"
          value={current === null || current === undefined ? '' : String(current)}
          onChange={(event) => onChange(event.target.value === '' ? null : Number(event.target.value))}
        />
      </Label>
    )
  }

  if (field.type === 'textarea') {
    const text = String(current ?? '')
    return (
      <Label label={field.label} help={field.help}>
        <Textarea
          className="font-mono text-[13px]"
          value={text}
          placeholder={field.placeholder}
          onChange={(event) => onChange(event.target.value)}
        />
        {variables.length > 0 && (
          <span className="mt-1.5 flex flex-wrap gap-1">
            {variables.map((variable) => (
              <button
                key={variable}
                type="button"
                title="Insert this variable"
                onClick={() => onChange(`${text}${text && !text.endsWith(' ') && !text.endsWith('\n') ? ' ' : ''}{{${variable}}}`)}
                className="rounded-md bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600 hover:bg-brand-100 hover:text-brand-800"
              >
                {variable}
              </button>
            ))}
          </span>
        )}
      </Label>
    )
  }

  return (
    <Label label={field.label} help={field.help}>
      <Input value={String(current ?? '')} placeholder={field.placeholder} onChange={(event) => onChange(event.target.value)} />
    </Label>
  )
}
