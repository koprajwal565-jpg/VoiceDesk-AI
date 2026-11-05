import { AlertCircle, CheckCircle2, LoaderCircle, RefreshCw } from 'lucide-react'
import type { ReactNode } from 'react'

export function ModuleHeader({ eyebrow = 'Business workspace', title, description, action }: {
  eyebrow?: string
  title: string
  description: string
  action?: ReactNode
}) {
  return (
    <div className="page-title-row module-title-row">
      <div><span className="page-kicker">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>
      {action}
    </div>
  )
}

export function ModuleCard({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`workspace-card module-card ${className}`}>{children}</section>
}

export function ModuleNotice({ kind, children, onRetry }: { kind: 'error' | 'success' | 'info'; children: ReactNode; onRetry?: () => void }) {
  const Icon = kind === 'error' ? AlertCircle : CheckCircle2
  return <div className={`module-notice ${kind}`} role={kind === 'error' ? 'alert' : 'status'}><Icon size={16} /><span>{children}</span>{onRetry && <button type="button" className="notice-retry" onClick={onRetry}><RefreshCw size={14} /> Retry</button>}</div>
}

export function ModuleLoading({ label = 'Loading…' }: { label?: string }) {
  return <div className="module-loading" role="status" aria-label={label}>
    <LoaderCircle size={17} className="spin" /><span>{label}</span>
    <div className="module-skeleton" aria-hidden="true"><i /><i /><i /></div>
  </div>
}

export function ModuleEmpty({ title, description, action }: { title: string; description: string; action?: ReactNode }) {
  return <div className="module-empty"><span className="empty-icon"><AlertCircle size={21} /></span><strong>{title}</strong><p>{description}</p>{action}</div>
}

export function FormActions({ busy, onCancel, submitText, busyText }: {
  busy: boolean
  onCancel?: () => void
  submitText: string
  busyText: string
}) {
  return <div className="module-form-actions">{onCancel && <button className="button button-light" type="button" onClick={onCancel} disabled={busy}>Cancel</button>}<button className="button button-dark" type="submit" disabled={busy}>{busy ? busyText : submitText}</button></div>
}
