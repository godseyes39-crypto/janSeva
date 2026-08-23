import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, clearTokens, loadTokens, saveTokens } from './api'
import type { TokenResponse, User } from './types'

interface AuthValue {
  user: User | null
  loading: boolean
  login: (identifier: string, password: string) => Promise<User>
  loginWithOtp: (mobile: string, otp: string) => Promise<User>
  register: (payload: Record<string, string>) => Promise<User>
  logout: () => void
}

const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!loadTokens()) {
      setLoading(false)
      return
    }
    api
      .me()
      .then(setUser)
      .catch(() => clearTokens())
      .finally(() => setLoading(false))
  }, [])

  const accept = useCallback((tokens: TokenResponse) => {
    saveTokens(tokens)
    setUser(tokens.user)
    return tokens.user
  }, [])

  const value = useMemo<AuthValue>(
    () => ({
      user,
      loading,
      login: async (identifier, password) => accept(await api.login(identifier, password)),
      loginWithOtp: async (mobile, otp) => accept(await api.verifyOtp(mobile, otp)),
      register: async (payload) => accept(await api.register(payload)),
      logout: () => {
        clearTokens()
        setUser(null)
      },
    }),
    [user, loading, accept],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
