import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, authApi, restoreSession, setAccessToken } from '../services/api'
import type { User } from '../types/auth'
import { AuthContext } from './auth-context'
import { useToast } from './useToast'

export function AuthProvider({ children }: { children: ReactNode }) {
  const notify = useToast()
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    void restoreSession()
      .then((session) => {
        if (active) setUser(session?.user ?? null)
      })
      .catch((error: unknown) => {
        if (!active) return
        setUser(null)
        const message = error instanceof ApiError
          ? error.message
          : 'Unable to restore your session. Check the API connection and sign in again.'
        notify(message, 'error')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [notify])

  const signIn = useCallback(async (email: string, password: string) => {
    const session = await authApi.login({ email, password })
    setAccessToken(session.access_token)
    setUser(session.user)
  }, [])

  const signUp = useCallback(async (values: {
    full_name: string
    email: string
    password: string
    business_name: string
    industry: string
  }) => {
    const session = await authApi.register(values)
    setAccessToken(session.access_token)
    setUser(session.user)
  }, [])

  const signOut = useCallback(async () => {
    try {
      await authApi.logout()
    } finally {
      setAccessToken(null)
      setUser(null)
    }
  }, [])

  const refreshUser = useCallback(async () => {
    const refreshedUser = await authApi.me()
    setUser(refreshedUser)
  }, [])

  const value = useMemo(
    () => ({ user, loading, signIn, signUp, signOut, refreshUser }),
    [user, loading, signIn, signUp, signOut, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
