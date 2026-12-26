import {
  addEdge,
  applyEdgeChanges,
  applyNodeChanges,
  type Connection,
  type Edge,
  type EdgeChange,
  MarkerType,
  type Node,
  type NodeChange,
} from '@xyflow/react'
import { create } from 'zustand'
import { newId } from '@/lib/format'
import type { GuardrailConfig, Json, NodeSpec, StepStatus, WorkflowDetail, WorkflowSave } from '@/types'

export interface FlowNodeData extends Record<string, unknown> {
  kind: string
  label: string
  config: Json
  guardrails: GuardrailConfig[]
}

export type FlowNode = Node<FlowNodeData, 'flow'>

const EDGE_STYLE = { markerEnd: { type: MarkerType.ArrowClosed, color: '#94a3b8' } }

const toEdge = (id: string, source: string, target: string, handle: string | null): Edge => ({
  id,
  source,
  target,
  sourceHandle: handle,
  label: handle ?? undefined,
  ...EDGE_STYLE,
})

interface BuilderState {
  name: string
  description: string
  nodes: FlowNode[]
  edges: Edge[]
  selectedId: string | null
  dirty: boolean
  /** Status of each node in the run being shown, keyed by node id. */
  stepStatus: Record<string, StepStatus>

  load: (workflow: WorkflowDetail) => void
  setMeta: (patch: { name?: string; description?: string }) => void
  onNodesChange: (changes: NodeChange<FlowNode>[]) => void
  onEdgesChange: (changes: EdgeChange[]) => void
  onConnect: (connection: Connection) => void
  addNode: (spec: NodeSpec, position: { x: number; y: number }) => void
  updateNode: (id: string, patch: Partial<FlowNodeData>) => void
  removeNode: (id: string) => void
  select: (id: string | null) => void
  markSaved: () => void
  setStepStatus: (status: Record<string, StepStatus>) => void
  toPayload: () => WorkflowSave
}

export const useBuilder = create<BuilderState>((set, get) => ({
  name: '',
  description: '',
  nodes: [],
  edges: [],
  selectedId: null,
  dirty: false,
  stepStatus: {},

  load: (workflow) =>
    set({
      name: workflow.name,
      description: workflow.description,
      nodes: workflow.nodes.map((node) => ({
        id: node.id,
        type: 'flow',
        position: { x: node.position_x, y: node.position_y },
        data: { kind: node.type, label: node.label, config: node.config, guardrails: node.guardrails },
      })),
      edges: workflow.edges.map((edge) => toEdge(edge.id, edge.source_node_id, edge.target_node_id, edge.source_handle)),
      selectedId: null,
      dirty: false,
      stepStatus: {},
    }),

  setMeta: (patch) => set({ ...patch, dirty: true }),

  onNodesChange: (changes) =>
    set((state) => ({
      nodes: applyNodeChanges(changes, state.nodes),
      // Selecting or measuring a node is not an edit, so only moves and removals mark the graph unsaved.
      dirty: state.dirty || changes.some((change) => change.type === 'position' || change.type === 'remove'),
      selectedId: changes.some((change) => change.type === 'remove' && change.id === state.selectedId) ? null : state.selectedId,
    })),

  onEdgesChange: (changes) =>
    set((state) => ({
      edges: applyEdgeChanges(changes, state.edges),
      dirty: state.dirty || changes.some((change) => change.type === 'remove'),
    })),

  onConnect: (connection) =>
    set((state) => {
      if (connection.source === connection.target) return state
      const edge = toEdge(newId(), connection.source, connection.target, connection.sourceHandle ?? null)
      return { edges: addEdge(edge, state.edges), dirty: true }
    }),

  addNode: (spec, position) =>
    set((state) => {
      const labels = new Set(state.nodes.map((node) => node.data.label))
      let label = spec.label
      for (let suffix = 2; labels.has(label); suffix += 1) label = `${spec.label} ${suffix}`
      const config = Object.fromEntries(spec.fields.map((field) => [field.key, field.default]))
      const node: FlowNode = { id: newId(), type: 'flow', position, data: { kind: spec.type, label, config, guardrails: [] } }
      return { nodes: [...state.nodes, node], selectedId: node.id, dirty: true }
    }),

  updateNode: (id, patch) =>
    set((state) => ({
      nodes: state.nodes.map((node) => (node.id === id ? { ...node, data: { ...node.data, ...patch } } : node)),
      dirty: true,
    })),

  removeNode: (id) =>
    set((state) => ({
      nodes: state.nodes.filter((node) => node.id !== id),
      edges: state.edges.filter((edge) => edge.source !== id && edge.target !== id),
      selectedId: state.selectedId === id ? null : state.selectedId,
      dirty: true,
    })),

  select: (id) => set({ selectedId: id }),
  markSaved: () => set({ dirty: false }),
  setStepStatus: (stepStatus) => set({ stepStatus }),

  toPayload: () => {
    const { name, description, nodes, edges } = get()
    return {
      name: name.trim() || 'Untitled workflow',
      description,
      nodes: nodes.map((node) => ({
        id: node.id,
        type: node.data.kind,
        label: node.data.label.trim() || node.data.kind,
        config: node.data.config,
        position_x: node.position.x,
        position_y: node.position.y,
        guardrails: node.data.guardrails,
      })),
      edges: edges.map((edge) => ({
        id: edge.id,
        source_node_id: edge.source,
        target_node_id: edge.target,
        source_handle: edge.sourceHandle ?? null,
      })),
    }
  },
}))
