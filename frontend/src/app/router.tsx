import { createBrowserRouter, Navigate } from 'react-router-dom'
import { BuilderPage } from '@/features/builder/BuilderPage'
import { KnowledgePage } from '@/features/knowledge/KnowledgePage'
import { RunDetailPage, RunsPage } from '@/features/runs/RunsPage'
import { WorkflowsPage } from '@/features/workflows/WorkflowsPage'
import { AppLayout } from '@/layout/AppLayout'

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: '/workflows', element: <WorkflowsPage /> },
      { path: '/knowledge', element: <KnowledgePage /> },
      { path: '/runs', element: <RunsPage /> },
      { path: '/runs/:id', element: <RunDetailPage /> },
    ],
  },
  // The builder takes the full window, so it sits outside the sidebar layout.
  { path: '/workflows/:id', element: <BuilderPage /> },
  { path: '*', element: <Navigate to="/workflows" replace /> },
])
