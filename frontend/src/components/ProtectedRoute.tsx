// Devoirs IA - Protected Route Component
// Wrapper pour routes protégées (parent + enfant)

import { Navigate, useLocation, Outlet } from 'react-router-dom'
import { ReactNode, useEffect, useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useChildren } from '../contexts/ChildrenContext'

interface ProtectedRouteProps {
  requireAuth?: boolean
  childMode?: boolean
  children?: ReactNode
}

export function ProtectedRoute({ requireAuth = true, childMode = false, children }: ProtectedRouteProps) {
  const { isAuthenticated, loading } = useAuth()
  const location = useLocation()
  const { children: childrenList, loading: childrenLoading } = useChildren()
  const [childCodeValid, setChildCodeValid] = useState(false)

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
    // Mode enfant: validation du code enfant dans l'URL
    const childCode = location.pathname.split('/child/')[1]?.split('/')[0]
    
    // Attendre que les enfants soient chargés
    if (childrenLoading) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="text-center">
            <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
            <p className="text-gray-600">Chargement de la session...</p>
          </div>
        </div>
      )
    }

    // Valider que le code enfant appartient aux enfants du parent connecté
    useEffect(() => {
      if (childCode && childrenList.length > 0) {
        const valid = childrenList.some(child => child.child_code === childCode)
        setChildCodeValid(valid)
      } else if (childCode) {
        // Pas d'enfants chargés mais code présent - laisser passer (la page enfant validera)
        setChildCodeValid(true)
      } else {
        setChildCodeValid(false)
      }
    }, [childCode, childrenList, childrenLoading])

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

  // Mode parent: authentification requise
  if (requireAuth && !isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (!requireAuth && isAuthenticated && location.pathname === '/login') {
    return <Navigate to="/dashboard" replace />
  }

  return children ? <>{children}</> : <Outlet />
}