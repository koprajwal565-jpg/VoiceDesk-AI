import { createContext } from 'react'

export type ToastKind = 'success' | 'error' | 'info'
export type Toast = { id: number; kind: ToastKind; message: string }
export type ToastContextValue = { notify: (message: string, kind?: ToastKind) => void }

export const ToastContext = createContext<ToastContextValue | null>(null)
