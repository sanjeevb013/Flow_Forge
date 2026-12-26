export type Json = Record<string, unknown>

export type FieldType =
  | 'text'
  | 'textarea'
  | 'number'
  | 'boolean'
  | 'select'
  | 'multiselect'
  | 'knowledge_base'
  | 'tools'

export interface FieldSpec {
  key: string
  label: string
  type: FieldType
  default: unknown
  options: { value: string; label: string }[]
  help: string
  placeholder: string
}

export interface NodeSpec {
  type: string
  label: string
  category: string
  description: string
  fields: FieldSpec[]
  handles: string[]
  outputs: string[]
}

export interface GuardrailSpec {
  type: string
  label: string
  description: string
  stages: string[]
  actions: string[]
  fields: FieldSpec[]
}

export interface ToolSpec {
  name: string
  label: string
  description: string
}

export interface Library {
  nodes: NodeSpec[]
  guardrails: GuardrailSpec[]
  tools: ToolSpec[]
}

export interface GuardrailConfig {
  type: string
  action: string
  config: Json
  enabled: boolean
}

export interface WorkflowNode {
  id: string
  type: string
  label: string
  config: Json
  position_x: number
  position_y: number
  guardrails: GuardrailConfig[]
}

export interface WorkflowEdge {
  id: string
  source_node_id: string
  target_node_id: string
  source_handle: string | null
}

export interface WorkflowSummary {
  id: string
  name: string
  description: string
  node_count: number
  run_count: number
  created_at: string
  updated_at: string
}

export interface WorkflowDetail {
  id: string
  name: string
  description: string
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
  updated_at: string
}

export interface WorkflowSave {
  name: string
  description: string
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
}

export type ExecutionStatus = 'pending' | 'running' | 'completed' | 'failed'
export type StepStatus = 'running' | 'completed' | 'failed' | 'blocked' | 'skipped'
export type GuardrailStatus = 'passed' | 'warned' | 'redacted' | 'blocked' | 'error'

export interface GuardrailResult {
  type: string
  label: string
  stage: 'pre' | 'post'
  action: string
  status: GuardrailStatus
  message: string | null
  details: Json
}

export interface ExecutionStep {
  id: string
  sequence: number
  node_id: string
  node_label: string
  node_type: string
  status: StepStatus
  input_data: Json | null
  output_data: Json | null
  error: string | null
  guardrail_results: GuardrailResult[]
  logs: string[]
  prompt_tokens: number
  completion_tokens: number
  duration_ms: number
}

export interface ExecutionSummary {
  id: string
  workflow_id: string
  workflow_name: string
  status: ExecutionStatus
  error: string | null
  total_tokens: number
  created_at: string
  started_at: string | null
  finished_at: string | null
}

export interface ExecutionDetail extends ExecutionSummary {
  input_data: Json
  output_data: Json | null
  steps: ExecutionStep[]
}

export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed'

export interface KnowledgeDocument {
  id: string
  knowledge_base_id: string
  filename: string
  size_bytes: number
  status: DocumentStatus
  error: string | null
  chunk_count: number
  created_at: string
}

export interface KnowledgeBase {
  id: string
  name: string
  description: string
  created_at: string
  documents: KnowledgeDocument[]
}

export interface QueryResult {
  document: string
  chunk_index: number
  content: string
  score: number
  similarity: number
}

export interface QueryResponse {
  answer: string | null
  results: QueryResult[]
}

export interface Health {
  status: string
  llm_provider: string
  model: string
  embedding_model: string
}

export interface Stats {
  workflows: number
  knowledge_bases: number
  documents: number
  runs: number
  completed_runs: number
  failed_runs: number
  total_tokens: number
}
