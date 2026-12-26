// Devoirs IA - Auth Context
// Gestion état authentification parent

import { createContext, useCallback, useContext, useEffect, useState, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { User } from '../types'
import { authApi } from '../services/api'
import { getAuthTokens, clearAuthTokens, isTokenExpired, setAuthTokens } from '../hooks/useAuthStorage'

interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (data: { email: string; password: string; full_name?: string }) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  const checkAuth = useCallback(async () => {
    const tokens = getAuthTokens()
    if (!tokens?.access_token || isTokenExpired(tokens.access_token)) {
      setLoading(false)
      return
    }

    try {
      const response = await authApi.me()
      const userData = response.data as User
      setUser(userData)

      // Redirect si first-login requis (admin doit changer mot de passe)
      if (userData.must_change_password && !window.location.pathname.includes('/first-login')) {
        navigate('/first-login', { replace: true })
      }
    } catch {
      clearAuthTokens()
    } finally {
      setLoading(false)
    }
  }, [navigate])

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  const login = async (email: string, password: string) => {
    const response = await authApi.login(email, password)
    const { access_token, refresh_token } = response.data
    setAuthTokens({ access_token, refresh_token })
    const meResponse = await authApi.me()
    const userData = meResponse.data as User
    setUser(userData)
    setLoading(false)

    // Redirect si first-login requis
    if (userData.must_change_password) {
      navigate('/first-login', { replace: true })
    }
  }

  const register = async (data: { email: string; password: string; full_name?: string }) => {
    // Inscription du compte
    await authApi.register(data)
    // Auto-connexion après inscription pour récupérer les tokens
    await login(data.email, data.password)
  }

  const logout = () => {
    clearAuthTokens()
    setUser(null)
    setLoading(false)
  }

  const refreshUser = async () => {
    try {
      const response = await authApi.me()
      setUser(response.data as User)
    } catch {
      logout()
    }
  }

  return (
    <AuthContext.Provider
      value={{ user, isAuthenticated: !!user, loading, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}
