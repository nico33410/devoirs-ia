// Devoirs IA - Protected Route Component
// Wrapper pour routes protégées (parent + enfant)

import { useMemo, type ReactNode } from 'react'
import { Navigate, useLocation, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useChildren } from '../contexts/ChildrenContext'

interface ProtectedRouteProps {
  requireAuth?: boolean
  childMode?: boolean
  children?: ReactNode
}

function LoadingScreen({ message }: { message: string }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-gray-600">{message}</p>
      </div>
    </div>
  )
}

export function ProtectedRoute({ requireAuth = true, childMode = false, children }: ProtectedRouteProps) {
  const { isAuthenticated, loading } = useAuth()
  const location = useLocation()
  const { children: childrenList, loading: childrenLoading } = useChildren()

  // NB : tous les hooks sont appelés avant tout return conditionnel
  // (Rules of Hooks — un hook après un early return casse React au rendu suivant).

  // Code enfant présent dans l'URL (mode enfant uniquement)
  const childCode = useMemo(() => {
    if (!childMode) return undefined
    return location.pathname.split('/child/')[1]?.split('/')[0]
  }, [childMode, location.pathname])

  // Validation : le code enfant appartient-il aux enfants du parent connecté ?
  // Dérivation pure — pas besoin d'effet + état.
  const childCodeValid = useMemo(() => {
    if (!childCode) return false
    if (childrenLoading) return false
    if (childrenList.length > 0) {
      return childrenList.some((child) => child.child_code === childCode)
    }
    // Pas d'enfants chargés mais code présent : laisser passer (la page enfant validera)
    return true
  }, [childCode, childrenList, childrenLoading])

  if (loading) {
    return <LoadingScreen message="Vérification de l'accès..." />
  }

  if (childMode) {
    if (childrenLoading) {
      return <LoadingScreen message="Chargement de la session..." />
    }

    if (!childCode || !childCodeValid) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-blue-50 to-purple-50 p-4">
          <div className="max-w-md text-center">
            <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-3xl">🔒</span>
            </div>
            <h1 className="text-2xl font-bold text-gray-900 mb-2">Accès refusé</h1>
            <p className="text-gray-600 mb-6">
              Code d'accès enfant invalide ou non autorisé.
            </p>
            <p className="text-sm text-gray-500 mb-6">
              Veuillez scanner le QR code ou utiliser le lien fourni par le parent.
            </p>
            <a href="/" className="btn-primary">Retour à l'accueil</a>
          </div>
        </div>
      )
    }

    return children ? <>{children}</> : <Outlet />
  }

  // Mode parent : authentification requise
  if (requireAuth && !isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (!requireAuth && isAuthenticated && location.pathname === '/login') {
    return <Navigate to="/dashboard" replace />
  }

  return children ? <>{children}</> : <Outlet />
}