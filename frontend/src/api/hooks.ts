import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type {
  ExecutionDetail,
  ExecutionSummary,
  Health,
  Json,
  KnowledgeBase,
  KnowledgeDocument,
  Library,
  QueryResponse,
  Stats,
  WorkflowDetail,
  WorkflowSave,
  WorkflowSummary,
} from '@/types'

const isActive = (status?: string) => status === 'pending' || status === 'running' || status === 'processing'

// ── System ────────────────────────────────────────────────────────────────

export const useHealth = () => useQuery({ queryKey: ['health'], queryFn: () => api.get<Health>('/health'), retry: false })

export const useStats = () => useQuery({ queryKey: ['stats'], queryFn: () => api.get<Stats>('/stats') })

export const useLibrary = () =>
  useQuery({ queryKey: ['library'], queryFn: () => api.get<Library>('/library'), staleTime: Infinity })

// ── Workflows ─────────────────────────────────────────────────────────────

export const useWorkflows = () =>
  useQuery({ queryKey: ['workflows'], queryFn: () => api.get<WorkflowSummary[]>('/workflows') })

export const useWorkflow = (id: string) =>
  useQuery({ queryKey: ['workflow', id], queryFn: () => api.get<WorkflowDetail>(`/workflows/${id}`) })

export function useCreateWorkflow() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: { name: string; description: string }) => api.post<WorkflowDetail>('/workflows', body),
    onSuccess: () => client.invalidateQueries({ queryKey: ['workflows'] }),
  })
}

export function useSaveWorkflow(id: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: WorkflowSave) => api.put<WorkflowDetail>(`/workflows/${id}`, body),
    onSuccess: (workflow) => {
      client.setQueryData(['workflow', id], workflow)
      client.invalidateQueries({ queryKey: ['workflows'] })
    },
  })
}

export function useDeleteWorkflow() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => api.delete(`/workflows/${id}`),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['workflows'] })
      client.invalidateQueries({ queryKey: ['stats'] })
    },
  })
}

// ── Executions ────────────────────────────────────────────────────────────

export function useRunWorkflow(id: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (input: Json) => api.post<ExecutionSummary>(`/workflows/${id}/run`, { input_data: input }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['executions'] }),
  })
}

export const useExecutions = () =>
  useQuery({
    queryKey: ['executions'],
    queryFn: () => api.get<ExecutionSummary[]>('/executions'),
    refetchInterval: (query) => (query.state.data?.some((run) => isActive(run.status)) ? 1500 : false),
  })

/** Polls while the run is in progress and stops by itself once it finishes. */
export const useExecution = (id: string | null) =>
  useQuery({
    queryKey: ['execution', id],
    queryFn: () => api.get<ExecutionDetail>(`/executions/${id}`),
    enabled: Boolean(id),
    refetchInterval: (query) => (!query.state.data || isActive(query.state.data.status) ? 700 : false),
  })

// ── Knowledge bases ───────────────────────────────────────────────────────

export const useKnowledgeBases = () =>
  useQuery({
    queryKey: ['knowledge-bases'],
    queryFn: () => api.get<KnowledgeBase[]>('/knowledge-bases'),
    refetchInterval: (query) =>
      query.state.data?.some((kb) => kb.documents.some((document) => isActive(document.status))) ? 1200 : false,
  })

function useKnowledgeMutation<TInput, TOutput>(mutationFn: (input: TInput) => Promise<TOutput>) {
  const client = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['knowledge-bases'] })
      client.invalidateQueries({ queryKey: ['stats'] })
    },
  })
}

export const useCreateKnowledgeBase = () =>
  useKnowledgeMutation((body: { name: string; description: string }) =>
    api.post<KnowledgeBase>('/knowledge-bases', body),
  )

export const useDeleteKnowledgeBase = () => useKnowledgeMutation((id: string) => api.delete(`/knowledge-bases/${id}`))

export const useUploadDocument = (knowledgeBaseId: string) =>
  useKnowledgeMutation((file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post<KnowledgeDocument>(`/knowledge-bases/${knowledgeBaseId}/documents`, form)
  })

export const useReindexDocument = () =>
  useKnowledgeMutation((id: string) => api.post<KnowledgeDocument>(`/knowledge-bases/documents/${id}/reindex`))

export const useDeleteDocument = () =>
  useKnowledgeMutation((id: string) => api.delete(`/knowledge-bases/documents/${id}`))

export const useQueryKnowledgeBase = (knowledgeBaseId: string) =>
  useMutation({
    mutationFn: (question: string) =>
      api.post<QueryResponse>(`/knowledge-bases/${knowledgeBaseId}/query`, { question, top_k: 4 }),
  })
