// Devoirs IA - Layout Components
// Layout principal pour parent et enfant

import { useState } from 'react'
import { Outlet, Link, useLocation, Navigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import {
  LogOut,
  Home,
  Users,
  AlertTriangle,
  TrendingUp,
  Settings,
  ChevronDown,
  Menu,
  X,
  Camera,
  Mic,
  MessageSquare,
  ArrowLeft,
} from 'lucide-react'

type IconComponent = React.FC<React.SVGProps<SVGSVGElement>>

// Parent Layout
export function Layout({ childMode = false, requireAuth = false }: { childMode?: boolean; requireAuth?: boolean }) {
  const { user, logout, isAuthenticated } = useAuth()
  const location = useLocation()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  // Vérification d'authentification pour les routes parent
  if (requireAuth && !isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (childMode) {
    return <ChildLayout />
  }

  const navigation = [
    { path: '/dashboard', label: 'Tableau de bord', icon: Home },
    { path: '/children', label: 'Enfants', icon: Users },
    { path: '/alerts', label: 'Alertes', icon: AlertTriangle },
    { path: '/progress', label: 'Progression', icon: TrendingUp },
    { path: '/settings', label: 'Paramètres', icon: Settings },
  ] as const

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo & Navigation */}
            <div className="flex items-center gap-8">
              <Link to="/dashboard" className="flex items-center gap-2">
                <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
                  <span className="text-white font-bold text-lg">📚</span>
                </div>
                <span className="font-display font-bold text-xl text-gray-900 hidden sm:block">Devoirs IA</span>
              </Link>

              <nav className="hidden md:flex items-center gap-1">
                {navigation.map((item) => {
                  const Icon = item.icon
                  return (
                    <Link
                      key={item.path}
                      to={item.path}
                      className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                        location.pathname.startsWith(item.path)
                          ? 'bg-primary-50 text-primary-700'
                          : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                      }`}
                    >
                      <Icon className="w-5 h-5" />
                      {item.label}
                    </Link>
                  )
                })}
              </nav>
            </div>

            {/* User Menu */}
            <div className="flex items-center gap-4">
              {/* Alerts count badge */}
              <Link
                to="/alerts"
                className="relative p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-50 rounded-lg"
              >
                <AlertTriangle className="w-5 h-5" />
              </Link>

              <div className="relative">
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center gap-2 p-2 rounded-lg hover:bg-gray-100"
                >
                  <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                    <span className="text-primary-700 font-medium">
                      {user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'}
                    </span>
                  </div>
                  <span className="hidden sm:block text-sm font-medium text-gray-700">
                    {user?.full_name || user?.email}
                  </span>
                  <ChevronDown className="w-4 h-4 text-gray-500" />
                </button>

                {userMenuOpen && (
                  <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-100 py-1 z-50">
                    <div className="px-4 py-2 border-b border-gray-100">
                      <p className="text-sm font-medium text-gray-900">{user?.full_name || 'Utilisateur'}</p>
                      <p className="text-xs text-gray-500 truncate">{user?.email}</p>
                    </div>
                    <Link
                      to="/settings"
                      className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                    >
                      <Settings className="w-4 h-4" />
                      Paramètres
                    </Link>
                    <button
                      onClick={logout}
                      className="flex items-center gap-2 w-full px-4 py-2 text-sm text-red-600 hover:bg-gray-50"
                    >
                      <LogOut className="w-4 h-4" />
                      Déconnexion
                    </button>
                  </div>
                )}
              </div>

              {/* Mobile menu button */}
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="md:hidden p-2 text-gray-600 hover:text-gray-900"
              >
                {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Navigation */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-gray-200 py-4">
            <nav className="flex flex-col gap-2">
              {navigation.map((item) => {
                const Icon = item.icon
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2 rounded-lg text-base font-medium ${
                      location.pathname.startsWith(item.path)
                        ? 'bg-primary-50 text-primary-700'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                    }`}
                  >
                    <Icon className="w-5 h-5" />
                    {item.label}
                  </Link>
                )
              })}
            </nav>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Outlet />
      </main>
    </div>
  )
}

// Child Layout (simplified, full-screen, colorful)
function ChildLayout() {
  const location = useLocation()
  const inSession = location.pathname.includes('/session/')

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 to-purple-50">
      {!inSession && (
        <header className="bg-white border-b border-gray-200 px-4 py-3 sticky top-0 z-40">
          <div className="max-w-md md:max-w-3xl lg:max-w-4xl xl:max-w-5xl 2xl:max-w-6xl mx-auto flex items-center justify-between">
            <h1 className="font-display font-bold text-2xl bg-gradient-to-r from-primary-600 to-purple-600 bg-clip-text text-transparent">
              Devoirs IA
            </h1>
          </div>
        </header>
      )}

      <main className="max-w-md md:max-w-3xl lg:max-w-4xl xl:max-w-5xl 2xl:max-w-6xl mx-auto px-4 py-6 pb-24">
        {inSession && (
          <Link
            to={location.pathname.replace(/\/session\/.*/, '')}
            className="inline-flex items-center gap-1 text-sm text-gray-600 hover:text-primary-600 mb-4 tap-highlight-none"
          >
            <ArrowLeft className="w-4 h-4" />
            Retour
          </Link>
        )}
        <Outlet />
      </main>

      {/* Bottom Navigation for Child Home */}
      {!inSession && (
        <nav className="fixed bottom-0 left-0 right-0 max-w-md md:max-w-3xl lg:max-w-4xl xl:max-w-5xl 2xl:max-w-6xl mx-auto bg-white border-t border-gray-200 px-4 py-2 safe-area-bottom">
          <div className="grid grid-cols-3 gap-2">
            <ChildNavButton
              icon={Camera}
              label="Photo"
              href="/child/NEW_CODE/session/new?type=image"
            />
            <ChildNavButton
              icon={Mic}
              label="Micro"
              href="/child/NEW_CODE/session/new?type=audio"
            />
            <ChildNavButton
              icon={MessageSquare}
              label="Chat"
              href="/child/NEW_CODE/session/new?type=text"
            />
          </div>
        </nav>
      )}
    </div>
  )
}

function ChildNavButton({ icon: Icon, label, href }: { icon: IconComponent; label: string; href: string }) {
  return (
    <Link
      to={href}
      className="flex flex-col items-center gap-1 p-3 rounded-xl bg-gray-50 hover:bg-primary-50 transition-colors tap-highlight-none"
    >
      <Icon className="w-6 h-6 text-primary-600" />
      <span className="text-xs font-medium text-gray-700">{label}</span>
    </Link>
  )
}
