// Devoirs IA - Protected Route Component
// Wrapper pour routes protégées (parent + enfant)

import { Navigate, useLocation, Outlet } from 'react-router-dom'
import { ReactNode } from 'react'
import { useAuth } from '../contexts/AuthContext'

interface ProtectedRouteProps {
  requireAuth?: boolean
  childMode?: boolean
  children?: ReactNode
}

export function ProtectedRoute({ requireAuth = true, childMode = false, children }: ProtectedRouteProps) {
  const { isAuthenticated, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Vérification de l'accès...</p>
        </div>
      </div>
    )
  }

  if (childMode) {
    // Mode enfant: pas d'auth traditionnelle, accès via code enfant dans URL
    // La validation se fait dans la page enfant
    return children ? <>{children}</> : <Outlet />
  }

  // Mode parent: authentification requise
  if (requireAuth && !isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (!requireAuth && isAuthenticated && location.pathname === '/login') {
    return <Navigate to="/dashboard" replace />
  }

  return children ? <>{children}</> : <Outlet />
}