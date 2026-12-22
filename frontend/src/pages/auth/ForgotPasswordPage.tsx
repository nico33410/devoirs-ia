// Devoirs IA - Page de demande de réinitialisation de mot de passe

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Loader2 } from 'lucide-react'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export function ForgotPasswordPage() {
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    const form = event.target as HTMLFormElement
    const email = (form.elements.namedItem('email') as HTMLInputElement).value

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/auth/forgot-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        // Extraire le message d'erreur (FastAPI retourne detail comme string ou array)
        let errorMessage = 'Erreur lors de la demande de réinitialisation'
        if (errorData.detail) {
          if (Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map((e: Record<string, unknown>) => String(e.msg ?? e.message ?? JSON.stringify(e))).join(', ')
          } else if (typeof errorData.detail === 'string') {
            errorMessage = errorData.detail
          } else {
            errorMessage = JSON.stringify(errorData.detail)
          }
        }
        throw new Error(errorMessage)
      }

      setLoading(false)
      setSuccess(true)
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Erreur lors de la demande de réinitialisation'
      setError(errorMessage)
      setLoading(false)
    }
  }

  if (success) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-12">
        <div className="w-full max-w-md">
          <div className="text-center mb-8">
            <Link to="/login" className="inline-flex items-center gap-2 mb-6">
              <div className="w-14 h-14 bg-primary-600 rounded-xl flex items-center justify-center">
                <span className="text-white font-bold text-2xl">📚</span>
              </div>
            </Link>
            <h1 className="font-display font-bold text-3xl text-gray-900">Réinitialiser le mot de passe</h1>
            <p className="text-gray-600 mt-2">Un email a été envoyé</p>
          </div>

          <div className="bg-green-50 border border-green-200 rounded-xl p-6 text-center">
            <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-green-600 font-bold text-2xl">✅</span>
            </div>
            <h2 className="font-display font-bold text-lg text-gray-900 mb-2">
              Email envoyé
            </h2>
            <p className="text-gray-600 mb-6">
              Consultez votre boîte mail pour réinitialiser votre mot de passe.
            </p>
            <button
              onClick={() => navigate('/login')}
              className="btn-primary w-full py-3 text-lg"
            >
              Retour à la connexion
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-12">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link to="/login" className="inline-flex items-center gap-2 mb-6">
            <div className="w-14 h-14 bg-primary-600 rounded-xl flex items-center justify-center">
              <span className="text-white font-bold text-2xl">📚</span>
            </div>
          </Link>
          <h1 className="font-display font-bold text-3xl text-gray-900">Réinitialiser le mot de passe</h1>
          <p className="text-gray-600 mt-2">Entrez votre email pour recevoir le lien de réinitialisation</p>
        </div>

        {/* Form */}
        <form onSubmit={onSubmit} className="bg-white rounded-xl shadow-sm border border-gray-100 p-8 space-y-6">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm" role="alert">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="email" className="label">Email</label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              className="input"
              placeholder="parent@email.com"
              disabled={loading}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full py-3 text-lg"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <Loader2 className="w-5 h-5 animate-spin" />
                Envoi...
              </span>
            ) : (
              'Envoyer le lien'
            )}
          </button>
        </form>

        {/* Login link */}
        <p className="text-center text-gray-600 mt-6">
          Déjà un compte ?{' '}
          <Link to="/login" className="text-primary-600 hover:text-primary-700 font-medium">
            Se connecter
          </Link>
        </p>
      </div>
    </div>
  )
}
