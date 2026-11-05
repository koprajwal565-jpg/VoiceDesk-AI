import { useCallback, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { CheckCircle2, CircleAlert, Info, X } from 'lucide-react'
import { ToastContext } from '../contexts/toast-context'
import type { Toast, ToastKind } from '../contexts/toast-context'

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const nextId = useRef(0)
  const timers = useRef(new Map<number, number>())

  const dismiss = useCallback((id: number) => {
    const timer = timers.current.get(id)
    if (timer !== undefined) window.clearTimeout(timer)
    timers.current.delete(id)
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }, [])

  const notify = useCallback((message: string, kind: ToastKind = 'success') => {
    const id = ++nextId.current
    setToasts((current) => [...current, { id, kind, message }])
    timers.current.set(id, window.setTimeout(() => dismiss(id), 5000))
  }, [dismiss])

  const value = { notify }

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-region" aria-live="polite" aria-label="Notifications">
        {toasts.map(({ id, kind, message }) => {
          const Icon = kind === 'success' ? CheckCircle2 : kind === 'error' ? CircleAlert : Info
          return (
            <div className={`toast toast-${kind}`} role={kind === 'error' ? 'alert' : 'status'} key={id}>
              <Icon size={18} aria-hidden="true" />
              <span>{message}</span>
              <button type="button" className="toast-dismiss" onClick={() => dismiss(id)} aria-label="Dismiss notification"><X size={16} /></button>
            </div>
          )
        })}
      </div>
    </ToastContext.Provider>
  )
}
