import { Bot, FileText, Flag, GitBranch, type LucideIcon, Play, Search, Square, Wrench } from 'lucide-react'

interface NodeMeta {
  icon: LucideIcon
  /** Classes for the icon tile; written out in full so Tailwind can see them. */
  tile: string
}

const META: Record<string, NodeMeta> = {
  start: { icon: Play, tile: 'bg-emerald-50 text-emerald-600' },
  llm_agent: { icon: Bot, tile: 'bg-sky-50 text-sky-600' },
  rag_agent: { icon: Search, tile: 'bg-brand-50 text-brand-700' },
  tool_agent: { icon: Wrench, tile: 'bg-amber-50 text-amber-600' },
  condition: { icon: GitBranch, tile: 'bg-rose-50 text-rose-600' },
  template: { icon: FileText, tile: 'bg-slate-100 text-slate-600' },
  end: { icon: Flag, tile: 'bg-indigo-50 text-indigo-600' },
}

export const nodeMeta = (type: string): NodeMeta => META[type] ?? { icon: Square, tile: 'bg-slate-100 text-slate-600' }
