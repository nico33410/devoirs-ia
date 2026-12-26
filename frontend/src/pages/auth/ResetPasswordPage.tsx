// Devoirs IA - Page de réinitialisation de mot de passe

import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { STRENGTH_CRITERIA, getPasswordStrength, passwordWithConfirmSchema } from '../../utils/passwordStrength'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const resetPasswordSchema = passwordWithConfirmSchema()

// L'email vient de l'URL (search param), pas du formulaire : il n'est pas
// dans le schéma zod ni dans le type du form (typage strict resolvers v7).
type ResetPasswordForm = z.infer<typeof resetPasswordSchema>

export function ResetPasswordPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)

  const token = searchParams.get('token')
  const email = searchParams.get('email') || ''

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<ResetPasswordForm>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: { new_password: '', confirm_password: '' },
    mode: 'onBlur',
  })

  // Récupérer le mot de passe en temps réel via watch
  const password = watch('new_password')
  const strength = getPasswordStrength(password)

  // Le lien doit porter token ET email (généré par le backend). Les anciens
  // liens (ou construits à la main depuis les logs) sans email sont refusés
  // ici avec un message clair, plutôt qu'un 422 cryptique du backend.
  if (!token || !email) {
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
            <p className="text-gray-600 mt-2">Lien invalide</p>
          </div>
          <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-center">
            <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-red-600 font-bold text-2xl">⚠️</span>
            </div>
            <h3 className="font-display font-bold text-lg text-red-900 mb-2">
              Lien invalide ou expiré
            </h3>
            <p className="text-red-600 mb-6">
              Ce lien de réinitialisation n'est pas valide ou a expiré.
            </p>
            <button
              onClick={() => navigate('/forgot-password')}
              className="btn-primary w-full py-3 text-lg"
            >
              Faire une nouvelle demande
            </button>
          </div>
        </div>
      </div>
    )
  }

  const onSubmit = async (data: ResetPasswordForm) => {
    setError('')
    setLoading(true)
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/auth/reset-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token: token!,
          email, // récupéré depuis l'URL (search param)
          new_password: data.new_password,
          confirm_password: data.confirm_password,
        }),
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        // Extraire le message d'erreur (FastAPI retourne detail comme string ou array)
        let errorMessage = 'Erreur lors de la réinitialisation'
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
      const errorMessage = err instanceof Error ? err.message : 'Erreur lors de la réinitialisation'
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
            <h1 className="font-display font-bold text-3xl text-gray-900">Mot de passe mis à jour</h1>
            <p className="text-gray-600 mt-2">Vous pouvez maintenant vous connecter</p>
          </div>

          <div className="bg-green-50 border border-green-200 rounded-xl p-6 text-center">
            <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-green-600 font-bold text-2xl">✅</span>
            </div>
            <h2 className="font-display font-bold text-lg text-gray-900 mb-2">
              Mot de passe mis à jour
            </h2>
            <p className="text-gray-600 mb-6">
              Votre nouveau mot de passe est maintenant actif.
            </p>
            <button
              onClick={() => navigate('/login')}
              className="btn-primary w-full py-3 text-lg"
            >
              Se connecter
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
          <p className="text-gray-600 mt-2">Créez votre nouveau mot de passe</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-xl shadow-sm border border-gray-100 p-8 space-y-6">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm" role="alert">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="new_password" className="label">Nouveau mot de passe</label>
            <div className="relative">
              <input
                {...register('new_password')}
                id="new_password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                className={`input pr-12 ${errors.new_password ? 'input-error' : ''}`}
                placeholder="••••••••"
                disabled={loading}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
              >
                {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
              </button>
            </div>
            {errors.new_password && (
              <p className="mt-1 text-sm text-red-600">{errors.new_password.message}</p>
            )}
            {/* Strength indicator */}
            <div className="mt-3">
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>Force du mot de passe</span>
                <span className={`font-medium ${strength.bgColor}`}>
                  {strength.level.charAt(0).toUpperCase() + strength.level.slice(1)}
                </span>
              </div>
              <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-300 ${strength.color}`}
                  style={{ width: `${strength.score / STRENGTH_CRITERIA.length * 100}%` }}
                />
              </div>
              <div className="grid grid-cols-2 gap-1 mt-1">
                {STRENGTH_CRITERIA.map((criterion, i) => {
                  const met = criterion.test(password)
                  return (
                    <div key={i} className="flex items-center gap-1.5 px-1.5 py-0.5 rounded bg-gray-50">
                      <span className={`w-1.5 h-1.5 rounded-full ${met ? 'bg-green-500' : 'bg-gray-300'}`} />
                      <span className={`text-[10px] ${met ? 'text-green-600 font-bold' : 'text-gray-400'}`}>
                        {criterion.label}
                      </span>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          <div>
            <label htmlFor="confirm_password" className="label">Confirmer le mot de passe</label>
            <div className="relative">
              <input
                {...register('confirm_password')}
                id="confirm_password"
                type={showConfirmPassword ? 'text' : 'password'}
                autoComplete="new-password"
                className={`input pr-12 ${errors.confirm_password ? 'input-error' : ''}`}
                placeholder="••••••••"
                disabled={loading}
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                aria-label={showConfirmPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
              >
                {showConfirmPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
              </button>
            </div>
            {errors.confirm_password && (
              <p className="mt-1 text-sm text-red-600">{errors.confirm_password.message}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full py-3 text-lg"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <Loader2 className="w-5 h-5 animate-spin" />
                Réinitialisation...
              </span>
            ) : (
              'Réinitialiser le mot de passe'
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