// Devoirs IA - Register Page
// Page d'inscription parent

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../contexts/AuthContext'
import { Eye, EyeOff, Loader2, Shield, Users, Bell, ChevronRight } from 'lucide-react'
import { extractErrorMessage } from '../../services/api'

const registerSchema = z.object({
  email: z.string().email('Email invalide'),
  password: z.string()
    .min(8, 'Le mot de passe doit contenir au moins 8 caractères')
    .regex(/[A-Z]/, 'Au moins une majuscule requise')
    .regex(/[a-z]/, 'Au moins une minuscule requise')
    .regex(/[0-9]/, 'Au moins un chiffre requis')
    .regex(/[^A-Za-z0-9]/, 'Au moins un caractère spécial requis'),
  confirmPassword: z.string(),
  full_name: z.string().min(2, 'Le nom doit contenir au moins 2 caractères').optional(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Les mots de passe ne correspondent pas',
  path: ['confirmPassword'],
})

type RegisterForm = z.infer<typeof registerSchema>

interface StrengthCriteria {
  label: string
  test: (p: string) => boolean
  icon: React.ReactNode
}

const STRENGTH_CRITERIA: StrengthCriteria[] = [
  { label: '8+ caractères', test: (p) => p.length >= 8, icon: <ChevronRight className="w-3 h-3" /> },
  { label: 'Majuscule', test: (p) => /[A-Z]/.test(p), icon: <ChevronRight className="w-3 h-3" /> },
  { label: 'Minuscule', test: (p) => /[a-z]/.test(p), icon: <ChevronRight className="w-3 h-3" /> },
  { label: 'Chiffre', test: (p) => /[0-9]/.test(p), icon: <ChevronRight className="w-3 h-3" /> },
  { label: 'Caractère spécial', test: (p) => /[^A-Za-z0-9]/.test(p), icon: <ChevronRight className="w-3 h-3" /> },
]

function getPasswordStrength(password: string): {
  score: number
  level: 'weak' | 'medium' | 'strong'
  color: string
  bgColor: string
} {
  const score = STRENGTH_CRITERIA.reduce((acc, c) => acc + (c.test(password) ? 1 : 0), 0)

  if (score <= 2) {
    return { score, level: 'weak', color: 'bg-red-500', bgColor: 'text-red-600' }
  }
  if (score <= 4) {
    return { score, level: 'medium', color: 'bg-amber-500', bgColor: 'text-amber-600' }
  }
  return { score, level: 'strong', color: 'bg-green-500', bgColor: 'text-green-600' }
}

export function RegisterPage() {
  const { register: registerUser } = useAuth()
  const navigate = useNavigate()
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isValid },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { email: '', password: '', confirmPassword: '', full_name: '' },
  })

  const password = watch('password')
  const strength = getPasswordStrength(password)

  const onSubmit = async (data: RegisterForm) => {
    setError('')
    setLoading(true)
    try {
      await registerUser({ email: data.email, password: data.password, full_name: data.full_name })
      navigate('/dashboard', { replace: true })
    } catch (err: unknown) {
      const errorMessage = extractErrorMessage(err)
      setError(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-12">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link to="/register" className="inline-flex items-center gap-2 mb-6">
            <div className="w-14 h-14 bg-primary-600 rounded-xl flex items-center justify-center">
              <span className="text-white font-bold text-2xl">📚</span>
            </div>
          </Link>
          <h1 className="font-display font-bold text-3xl text-gray-900">Créer un compte</h1>
          <p className="text-gray-600 mt-2">Rejoignez Devoirs IA pour accompagner vos enfants</p>
        </div>

        {/* Features */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          <div className="text-center p-4 bg-white rounded-xl border border-gray-100">
            <Shield className="w-8 h-8 text-primary-600 mx-auto mb-2" />
            <p className="text-xs text-gray-600">Sécurité enfants</p>
          </div>
          <div className="text-center p-4 bg-white rounded-xl border border-gray-100">
            <Users className="w-8 h-8 text-primary-600 mx-auto mb-2" />
            <p className="text-xs text-gray-600">Multi-enfants</p>
          </div>
          <div className="text-center p-4 bg-white rounded-xl border border-gray-100">
            <Bell className="w-8 h-8 text-primary-600 mx-auto mb-2" />
            <p className="text-xs text-gray-600">Alertes temps réel</p>
          </div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-xl shadow-sm border border-gray-100 p-8 space-y-5">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm" role="alert">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="full_name" className="label">Nom complet (optionnel)</label>
            <input
              {...register('full_name')}
              id="full_name"
              type="text"
              autoComplete="name"
              className="input"
              placeholder="Jean Dupont"
              disabled={loading}
            />
          </div>

          <div>
            <label htmlFor="email" className="label">Email</label>
            <input
              {...register('email')}
              id="email"
              type="email"
              autoComplete="email"
              className={`input ${errors.email ? 'input-error' : ''}`}
              placeholder="parent@email.com"
              disabled={loading}
            />
            {errors.email && (
              <p className="mt-1 text-sm text-red-600">{errors.email.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="password" className="label">Mot de passe</label>
            <div className="relative">
              <input
                {...register('password')}
                id="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                className={`input pr-12 ${errors.password ? 'input-error' : ''}`}
                placeholder="••••••••"
                disabled={loading}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
              >
                {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
              </button>
            </div>
            {errors.password && (
              <p className="mt-1 text-sm text-red-600">{errors.password.message}</p>
            )}
            {/* Password strength indicator */}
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
                  style={{ width: `${(strength.score / STRENGTH_CRITERIA.length) * 100}%` }}
                />
              </div>
              <div className="grid grid-cols-2 gap-1 mt-1">
                {STRENGTH_CRITERIA.map((criterion, i) => {
                  const met = criterion.test(password)
                  return (
                    <div key={i} className="flex items-center gap-1.5 px-1.5 py-0.5 rounded bg-gray-50">
                      <span
                        className={`w-1.5 h-1.5 rounded-full ${met ? 'bg-green-500' : 'bg-gray-300'}`}
                      />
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
            <label htmlFor="confirmPassword" className="label">Confirmer le mot de passe</label>
            <input
              {...register('confirmPassword')}
              id="confirmPassword"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              className={`input ${errors.confirmPassword ? 'input-error' : ''}`}
              placeholder="••••••••"
              disabled={loading}
            />
            {errors.confirmPassword && (
              <p className="mt-1 text-sm text-red-600">{errors.confirmPassword.message}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={loading || !isValid}
            className="btn-primary w-full py-3 text-lg"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <Loader2 className="w-5 h-5 animate-spin" />
                Création du compte...
              </span>
            ) : (
              <span className="flex items-center justify-center gap-2">
                <Shield className="w-5 h-5" />
                Créer mon compte
              </span>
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

        {/* Legal */}
        <p className="text-center text-xs text-gray-500 mt-6">
          En créant un compte, vous acceptez nos{' '}
          <a href="#" className="text-primary-600 hover:underline">Conditions d'utilisation</a>{' '}
          et notre{' '}
          <a href="#" className="text-primary-600 hover:underline">Politique de confidentialité</a>.
        </p>
      </div>
    </div>
  )
}
