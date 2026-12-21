import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './contexts/AuthContext'
import { Layout } from './components/Layout'
import { LoginPage } from './pages/auth/LoginPage'
import { RegisterPage } from './pages/auth/RegisterPage'
import { FirstLoginPage } from './pages/auth/FirstLoginPage'
import { ParentDashboard } from './pages/parent/Dashboard'
import { ChildrenPage } from './pages/parent/ChildrenPage'
import { AlertsPage } from './pages/parent/AlertsPage'
import { ProgressPage } from './pages/parent/ProgressPage'
import { SettingsPage } from './pages/parent/SettingsPage'
import { ForgotPasswordPage } from './pages/auth/ForgotPasswordPage'
import { ResetPasswordPage } from './pages/auth/ResetPasswordPage'
import { ChildHomePage } from './pages/child/HomePage'
import { ChildSessionPage } from './pages/child/SessionPage'

function App() {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Chargement...</p>
        </div>
      </div>
    )
  }

  return (
    <Routes>
      {/* Auth routes */}
      <Route path="/login" element={isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route path="/register" element={isAuthenticated ? <Navigate to="/" replace /> : <RegisterPage />} />
      <Route path="/first-login" element={isAuthenticated ? <FirstLoginPage /> : <Navigate to="/login" replace />} />
      <Route path="/forgot-password" element={isAuthenticated ? <Navigate to="/" replace /> : <ForgotPasswordPage />} />
      <Route path="/reset-password" element={isAuthenticated ? <Navigate to="/" replace /> : <ResetPasswordPage />} />

      {/* Parent routes (protected via Layout) */}
      <Route element={<Layout requireAuth={true} />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<ParentDashboard />} />
        <Route path="children" element={<ChildrenPage />} />
        <Route path="alerts" element={<AlertsPage />} />
        <Route path="progress" element={<ProgressPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>

      {/* Child routes (simplified auth via code/link) */}
      <Route element={<Layout childMode={true} />}>
        <Route path="child/:childCode" element={<ChildHomePage />} />
        <Route path="child/:childCode/session/:sessionId" element={<ChildSessionPage />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
