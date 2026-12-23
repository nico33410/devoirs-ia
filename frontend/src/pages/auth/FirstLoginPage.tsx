// Devoirs IA - First Login Page
// Page de rotation mot de passe obligatoire pour admin (first login)

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../contexts/AuthContext'
import { authApi } from '../../services/api'
import { Eye, EyeOff, Loader2, Shield, CheckCircle } from 'lucide-react'

const changePasswordSchema = z.object({
  current_password: z.string().min(8, 'Mot de passe actuel requis'),
  new_password: z.string().min(12, 'Minimum 12 caracteres'),
  confirm_password: z.string(),
}).refine((data) => data.new_password === data.confirm_password, {
  message: 'Les mots de passe ne correspondent pas',
  path: ['confirm_password'],
})

type ChangePasswordForm = z.infer<typeof changePasswordSchema>

export function FirstLoginPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [showCurrent, setShowCurrent] = useState(false)
  const [showNew, setShowNew] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<ChangePasswordForm>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      current_password: '',
      new_password: '',
      confirm_password: '',
    },
    mode: 'onSubmit',
  })

  const newPassword = watch('new_password')

  const onSubmit = async (data: ChangePasswordForm) => {
    setError('')
    setLoading(true)
    try {
      await authApi.changePassword({
        current_password: data.current_password,
        new_password: data.new_password,
        confirm_password: data.confirm_password,
      })
      setSuccess(true)
      // Redirection apres 2 secondes
      setTimeout(() => navigate('/dashboard', { replace: true }), 2000)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erreur lors du changement de mot de passe')
    } finally {
      setLoading(false)
    }
  }

  // Password strength indicator
  const getPasswordStrength = (password: string) => {
    if (!password) return { level: 0, label: '', color: 'gray' }
    let score = 0
    if (password.length >= 12) score++
    if (/[A-Z]/.test(password)) score++
    if (/[a-z]/.test(password)) score++
    if (/[0-9]/.test(password)) score++
    if (/[^A-Za-z0-9]/.test(password)) score++
    
    if (score <= 1) return { level: 1, label: 'Faible', color: 'red' }
    if (score <= 2) return { level: 2, label: 'Moyen', color: 'yellow' }
    if (score <= 3) return { level: 3, label: 'Bon', color: 'blue' }
    return { level: 4, label: 'Fort', color: 'green' }
  }

  const strength = getPasswordStrength(newPassword)

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-12">
      <div className="w-full max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <Link to="/login" className="inline-flex items-center gap-2 mb-6">
            <div className="w-14 h-14 bg-primary-600 rounded-xl flex items-center justify-center">
              <Shield className="w-8 h-8 text-white" />
            </div>
          </Link>
          <h1 className="font-display font-bold text-3xl text-gray-900">Premiere connexion</h1>
          <p className="text-gray-600 mt-2">
            Bienvenue {user?.full_name || 'Administrateur'} ! 
            Pour votre securite, veuillez definir un nouveau mot de passe.
          </p>
        </div>

        {/* Success State */}
        {success && (
          <div className="bg-green-50 border border-green-200 rounded-xl p-6 text-center mb-6 animate-fade-in">
            <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
            <h2 className="font-display font-bold text-xl text-green-800 mb-2">
              Mot de passe mis a jour !
            </h2>
            <p className="text-green-700">
              Redirection vers le tableau de bord...
            </p>
          </div>
        )}

        {/* Form */}
        {!success && (
          <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-xl shadow-sm border border-gray-100 p-8 space-y-6">
            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm" role="alert">
                {error}
              </div>
            )}

            {/* Current Password */}
            <div>
              <label htmlFor="current_password" className="label">
                Mot de passe actuel
              </label>
              <div className="relative">
                <input
                  {...register('current_password')}
                  id="current_password"
                  type={showCurrent ? 'text' : 'password'}
                  autoComplete="current-password"
                  className={`input pr-12 ${errors.current_password ? 'input-error' : ''}`}
                  placeholder="........"
                  disabled={loading}
                />
                <button
                  type="button"
                  onClick={() => setShowCurrent(!showCurrent)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  aria-label={showCurrent ? 'Masquer' : 'Afficher'}
                >
                  {showCurrent ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
              {errors.current_password && (
                <p className="mt-1 text-sm text-red-600">{errors.current_password.message}</p>
              )}
            </div>

            {/* New Password */}
            <div>
              <label htmlFor="new_password" className="label">
                Nouveau mot de passe
              </label>
              <div className="relative">
                <input
                  {...register('new_password')}
                  id="new_password"
                  type={showNew ? 'text' : 'password'}
                  autoComplete="new-password"
                  className={`input pr-12 ${errors.new_password ? 'input-error' : ''}`}
                  placeholder="........"
                  disabled={loading}
                />
                <button
                  type="button"
                  onClick={() => setShowNew(!showNew)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                >
                  {showNew ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
              {errors.new_password && (
                <p className="mt-1 text-sm text-red-600">{errors.new_password.message}</p>
              )}

              {/* Strength indicator */}
              {newPassword && (
                <div className="mt-3">
                  <div className="flex items-center gap-2">
                    <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-300"
                        style={{
                          width: `${(strength.level / 4) * 100}%`,
                          backgroundColor: strength.color,
                        }}
                      />
                    </div>
                    <span className="text-xs font-medium" style={{ color: strength.color }}>
                      {strength.label}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    Minimum 12 caracteres, majuscule, minuscule, chiffre, caractere special
                  </p>
                </div>
              )}
            </div>

            {/* Confirm Password */}
            <div>
              <label htmlFor="confirm_password" className="label">
                Confirmer le nouveau mot de passe
              </label>
              <div className="relative">
                <input
                  {...register('confirm_password')}
                  id="confirm_password"
                  type={showConfirm ? 'text' : 'password'}
                  autoComplete="new-password"
                  className={`input pr-12 ${errors.confirm_password ? 'input-error' : ''}`}
                  placeholder="........"
                  disabled={loading}
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm(!showConfirm)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                >
                  {showConfirm ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
              {errors.confirm_password && (
                <p className="mt-1 text-sm text-red-600">{errors.confirm_password.message}</p>
              )}
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full py-3 text-lg"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Mise a jour...
                </span>
              ) : (
                <span className="flex items-center justify-center gap-2">
                  <Shield className="w-5 h-5" />
                  Valider et acceder au dashboard
                </span>
              )}
            </button>
          </form>
        )}

        {/* Info */}
        <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <p className="text-sm text-blue-800 text-center">
            <strong>Securite :</strong> Votre mot de passe doit etre unique et ne pas etre utilise 
            sur d&#39;autres sites. Nous recommandons l&#39;utilisation d&#39;un gestionnaire de mots de passe.
          </p>
        </div>

        {/* Logout link */}
        <p className="text-center text-gray-600 mt-6">
          <button onClick={logout} className="text-primary-600 hover:text-primary-700 font-medium">
            Annuler et se deconnecter
          </button>
        </p>
      </div>
    </div>
  )
}