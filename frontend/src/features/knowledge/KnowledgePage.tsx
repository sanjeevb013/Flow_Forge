import clsx from 'clsx'
import { BookOpen, FileText, Plus, RefreshCw, Search, Trash2, Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import {
  useCreateKnowledgeBase,
  useDeleteDocument,
  useDeleteKnowledgeBase,
  useKnowledgeBases,
  useQueryKnowledgeBase,
  useReindexDocument,
  useUploadDocument,
} from '@/api/hooks'
import { Button, IconButton } from '@/components/ui/Button'
import { EmptyState, ErrorNote, PageHeader, Spinner } from '@/components/ui/Feedback'
import { Input, Label, Textarea } from '@/components/ui/Form'
import { Modal } from '@/components/ui/Modal'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { formatBytes, timeAgo } from '@/lib/format'
import type { KnowledgeBase } from '@/types'

function CreateKnowledgeBaseModal({ onClose, onCreated }: { onClose: () => void; onCreated: (id: string) => void }) {
  const create = useCreateKnowledgeBase()
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')

  const submit = () =>
    create.mutate(
      { name: name.trim(), description },
      {
        onSuccess: (knowledgeBase) => {
          onCreated(knowledgeBase.id)
          onClose()
        },
      },
    )

  return (
    <Modal
      title="New knowledge base"
      description="A collection of documents that RAG nodes can search."
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Cancel</Button>
          <Button variant="primary" loading={create.isPending} disabled={!name.trim()} onClick={submit}>
            Create
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Label label="Name">
          <Input autoFocus value={name} onChange={(event) => setName(event.target.value)} placeholder="Product docs" />
        </Label>
        <Label label="Description">
          <Textarea value={description} onChange={(event) => setDescription(event.target.value)} />
        </Label>
        <ErrorNote error={create.error} />
      </div>
    </Modal>
  )
}

function Documents({ knowledgeBase }: { knowledgeBase: KnowledgeBase }) {
  const upload = useUploadDocument(knowledgeBase.id)
  const reindex = useReindexDocument()
  const remove = useDeleteDocument()
  const fileInput = useRef<HTMLInputElement>(null)

  const onFiles = (files: FileList | null) => {
    Array.from(files ?? []).forEach((file) => upload.mutate(file))
    if (fileInput.current) fileInput.current.value = ''
  }

  return (
    <section className="rounded-xl border border-line bg-white">
      <header className="flex items-center justify-between gap-3 border-b border-line px-5 py-3.5">
        <div>
          <h3 className="text-sm font-semibold">Documents</h3>
          <p className="text-xs text-slate-500">Text, Markdown or PDF, up to 10 MB. Files are chunked and embedded on upload.</p>
        </div>
        <input ref={fileInput} type="file" hidden multiple accept=".txt,.md,.pdf" onChange={(event) => onFiles(event.target.files)} />
        <Button icon={<Upload className="size-4" />} loading={upload.isPending} onClick={() => fileInput.current?.click()}>
          Upload
        </Button>
      </header>
      <ErrorNote error={upload.error ?? reindex.error ?? remove.error} className="mx-5 mt-4" />
      {knowledgeBase.documents.length === 0 ? (
        <p className="px-5 py-10 text-center text-[13px] text-slate-500">No documents yet. Upload one to make this knowledge base searchable.</p>
      ) : (
        <ul className="divide-y divide-line">
          {knowledgeBase.documents.map((document) => (
            <li key={document.id} className="flex items-center gap-3 px-5 py-3">
              <FileText className="size-4 shrink-0 text-slate-400" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-[13px] font-medium">{document.filename}</p>
                <p className="truncate text-xs text-slate-500">
                  {document.error ?? `${formatBytes(document.size_bytes)} · ${document.chunk_count} chunks · added ${timeAgo(document.created_at)}`}
                </p>
              </div>
              <StatusBadge status={document.status} />
              <IconButton label={`Re-index ${document.filename}`} onClick={() => reindex.mutate(document.id)}>
                <RefreshCw className="size-4" />
              </IconButton>
              <IconButton label={`Delete ${document.filename}`} danger onClick={() => remove.mutate(document.id)}>
                <Trash2 className="size-4" />
              </IconButton>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function RetrievalTester({ knowledgeBase }: { knowledgeBase: KnowledgeBase }) {
  const query = useQueryKnowledgeBase(knowledgeBase.id)
  const [question, setQuestion] = useState('')
  const ask = () => question.trim() && query.mutate(question.trim())

  return (
    <section className="rounded-xl border border-line bg-white">
      <header className="border-b border-line px-5 py-3.5">
        <h3 className="text-sm font-semibold">Test retrieval</h3>
        <p className="text-xs text-slate-500">Hybrid search: embedding similarity and BM25 keywords, merged with Reciprocal Rank Fusion.</p>
      </header>
      <div className="space-y-4 p-5">
        <form
          className="flex gap-2"
          onSubmit={(event) => {
            event.preventDefault()
            ask()
          }}
        >
          <Input value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask something the documents can answer" />
          <Button type="submit" variant="primary" icon={<Search className="size-4" />} loading={query.isPending} disabled={!question.trim()}>
            Ask
          </Button>
        </form>
        <ErrorNote error={query.error} />
        {query.data && (
          <>
            {query.data.answer && (
              <div className="rounded-lg border border-brand-200 bg-brand-50/60 p-3.5 text-[13px] leading-relaxed whitespace-pre-wrap">
                {query.data.answer}
              </div>
            )}
            <ol className="space-y-2">
              {query.data.results.map((result, index) => (
                <li key={index} className="rounded-lg border border-line p-3">
                  <div className="mb-1 flex items-center justify-between text-xs text-slate-500">
                    <span className="font-medium text-slate-700">
                      [{index + 1}] {result.document}
                    </span>
                    <span>similarity {result.similarity.toFixed(2)}</span>
                  </div>
                  <p className="line-clamp-4 text-xs leading-relaxed text-slate-600">{result.content}</p>
                </li>
              ))}
              {query.data.results.length === 0 && <li className="text-[13px] text-slate-500">No indexed passages matched.</li>}
            </ol>
          </>
        )}
      </div>
    </section>
  )
}

export function KnowledgePage() {
  const { data: knowledgeBases, isLoading, error } = useKnowledgeBases()
  const remove = useDeleteKnowledgeBase()
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)

  const selected = knowledgeBases?.find((kb) => kb.id === selectedId) ?? knowledgeBases?.[0]

  const confirmDelete = (knowledgeBase: KnowledgeBase) => {
    if (window.confirm(`Delete "${knowledgeBase.name}" and its documents?`)) remove.mutate(knowledgeBase.id)
  }

  return (
    <>
      <PageHeader
        title="Knowledge"
        description="Upload documents once, then let RAG agents answer from them with citations."
        action={
          <Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setCreating(true)}>
            New knowledge base
          </Button>
        }
      />
      <ErrorNote error={error ?? remove.error} className="mb-4" />
      {isLoading && <Spinner />}
      {knowledgeBases?.length === 0 && (
        <EmptyState
          icon={BookOpen}
          title="No knowledge bases yet"
          description="Create one and upload a document to try retrieval-augmented generation."
          action={
            <Button variant="primary" onClick={() => setCreating(true)}>
              New knowledge base
            </Button>
          }
        />
      )}

      {selected && (
        <div className="grid gap-6 lg:grid-cols-[15rem_1fr]">
          <ul className="space-y-1">
            {knowledgeBases?.map((knowledgeBase) => (
              <li key={knowledgeBase.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(knowledgeBase.id)}
                  className={clsx(
                    'w-full rounded-lg border px-3 py-2.5 text-left transition-colors',
                    knowledgeBase.id === selected.id ? 'border-brand-300 bg-brand-50' : 'border-transparent hover:bg-slate-100',
                  )}
                >
                  <span className="block truncate text-[13px] font-medium">{knowledgeBase.name}</span>
                  <span className="text-xs text-slate-500">{knowledgeBase.documents.length} document(s)</span>
                </button>
              </li>
            ))}
          </ul>

          <div className="min-w-0 space-y-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-base font-semibold">{selected.name}</h2>
                <p className="mt-0.5 text-[13px] text-slate-500">{selected.description || 'No description'}</p>
              </div>
              <Button variant="danger" size="sm" icon={<Trash2 className="size-3.5" />} onClick={() => confirmDelete(selected)}>
                Delete
              </Button>
            </div>
            <Documents key={`documents-${selected.id}`} knowledgeBase={selected} />
            <RetrievalTester key={`tester-${selected.id}`} knowledgeBase={selected} />
          </div>
        </div>
      )}

      {creating && <CreateKnowledgeBaseModal onClose={() => setCreating(false)} onCreated={setSelectedId} />}
    </>
  )
}
