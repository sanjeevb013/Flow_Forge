import { Play } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { ErrorNote } from '@/components/ui/Feedback'
import { Label, Textarea } from '@/components/ui/Form'
import { Modal } from '@/components/ui/Modal'
import { humanize } from '@/lib/format'
import type { Json } from '@/types'

interface RunDialogProps {
  fields: string[]
  initial: Json
  running: boolean
  error: unknown
  onRun: (input: Json) => void
  onClose: () => void
}

export function RunDialog({ fields, initial, running, error, onRun, onClose }: RunDialogProps) {
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(fields.map((field) => [field, String(initial[field] ?? '')])),
  )

  return (
    <Modal
      title="Run workflow"
      description={fields.length ? 'Provide the inputs declared on the Start node.' : 'This workflow takes no inputs.'}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Cancel</Button>
          <Button variant="primary" icon={<Play className="size-4" />} loading={running} onClick={() => onRun(values)}>
            Run
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {fields.map((field, index) => (
          <Label key={field} label={humanize(field)}>
            <Textarea
              autoFocus={index === 0}
              className="min-h-20"
              value={values[field] ?? ''}
              onChange={(event) => setValues({ ...values, [field]: event.target.value })}
            />
          </Label>
        ))}
        <ErrorNote error={error} />
      </div>
    </Modal>
  )
}
