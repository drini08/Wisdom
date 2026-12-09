import { AlertCircle, CheckCircle2, LoaderCircle } from 'lucide-react'
import type { ReactNode } from 'react'

export function PageHeader({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <div className="page-header"><div><p className="eyebrow dark">{eyebrow}</p><h1>{title}</h1><p>{description}</p></div>{action}</div>
}

export function Loading({ label = 'Loading Wisdom' }: { label?: string }) {
  return <div className="state-panel"><LoaderCircle className="spin" /><p>{label}</p></div>
}

export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return <div className="state-panel"><h3>{title}</h3><p>{children}</p></div>
}

export function ErrorState({ message }: { message: string }) {
  return <div className="state-panel error"><AlertCircle /><h3>Something went wrong</h3><p>{message}</p></div>
}

export function Status({ value, label }: { value: string; label?: string }) {
  const positive = ['verified', 'active', 'met'].includes(value)
  return <span className={`status status-${value}`}>{positive && <CheckCircle2 size={13} />}{label ?? value.replaceAll('_', ' ')}</span>
}

