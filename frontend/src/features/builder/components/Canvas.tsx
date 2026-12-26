import { Background, BackgroundVariant, Controls, ReactFlow, useReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type { DragEvent } from 'react'
import type { NodeSpec } from '@/types'
import { useBuilder } from '../store'
import { FlowNode } from './FlowNode'
import { DRAG_TYPE } from './NodePalette'

// Defined once outside the component so React Flow does not re-register node types on every render.
const NODE_TYPES = { flow: FlowNode }

export function Canvas({ specs }: { specs: NodeSpec[] }) {
  const { screenToFlowPosition } = useReactFlow()
  const nodes = useBuilder((state) => state.nodes)
  const edges = useBuilder((state) => state.edges)
  const onNodesChange = useBuilder((state) => state.onNodesChange)
  const onEdgesChange = useBuilder((state) => state.onEdgesChange)
  const onConnect = useBuilder((state) => state.onConnect)
  const addNode = useBuilder((state) => state.addNode)
  const select = useBuilder((state) => state.select)
  const setStepStatus = useBuilder((state) => state.setStepStatus)

  const onDrop = (event: DragEvent) => {
    event.preventDefault()
    const spec = specs.find((item) => item.type === event.dataTransfer.getData(DRAG_TYPE))
    if (spec) addNode(spec, screenToFlowPosition({ x: event.clientX - 100, y: event.clientY - 24 }))
  }

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={NODE_TYPES}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      onConnect={onConnect}
      onNodeClick={(_, node) => select(node.id)}
      onPaneClick={() => {
        select(null)
        setStepStatus({})
      }}
      onDrop={onDrop}
      onDragOver={(event) => event.preventDefault()}
      deleteKeyCode={['Delete', 'Backspace']}
      fitView
      fitViewOptions={{ padding: 0.12, maxZoom: 1 }}
      minZoom={0.3}
      proOptions={{ hideAttribution: true }}
    >
      <Background variant={BackgroundVariant.Dots} gap={18} size={1.2} color="#cbd5e1" />
      <Controls showInteractive={false} />
    </ReactFlow>
  )
}
