import clsx from 'clsx'
import { BookOpen, History, type LucideIcon, Workflow } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { useHealth } from '@/api/hooks'

const LINKS: { to: string; label: string; icon: LucideIcon }[] = [
  { to: '/workflows', label: 'Workflows', icon: Workflow },
  { to: '/knowledge', label: 'Knowledge', icon: BookOpen },
  { to: '/runs', label: 'Runs', icon: History },
]

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="size-7" />
      <span className="text-[15px] font-semibold tracking-tight">FlowForge</span>
    </span>
  )
}

function ModelStatus() {
  const { data, isError } = useHealth()
  if (isError) {
    return <p className="text-xs leading-relaxed text-rose-600">API offline. Start the backend on port 8000.</p>
  }
  if (!data) return null
  const mock = data.llm_provider === 'mock'
  return (
    <div className="text-xs leading-relaxed">
      <div className="flex items-center gap-1.5 font-medium text-slate-700">
        <span className={clsx('size-2 rounded-full', mock ? 'bg-amber-400' : 'bg-emerald-500')} />
        {mock ? 'Offline mock model' : 'Gemini connected'}
      </div>
      <p className="mt-0.5 text-slate-500">
        {mock ? 'Add GEMINI_API_KEY to backend/.env for real answers.' : data.model}
      </p>
    </div>
  )
}

export function AppLayout() {
  return (
    <div className="flex h-full">
      <aside className="flex w-56 shrink-0 flex-col border-r border-line bg-white">
        <div className="px-5 py-5">
          <Logo />
        </div>
        <nav className="flex-1 space-y-0.5 px-3">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                  isActive ? 'bg-brand-50 text-brand-800' : 'text-slate-600 hover:bg-slate-100',
                )
              }
            >
              <Icon className="size-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-line px-5 py-4">
          <ModelStatus />
        </div>
      </aside>
      <main className="thin-scroll min-w-0 flex-1 overflow-y-auto">
        <div className="mx-auto max-w-6xl px-8 py-8">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
