// Devoirs IA - Utilitaire de force du mot de passe
// Partagé entre RegisterPage, ResetPasswordPage, FirstLoginPage

import { z } from 'zod'

export interface StrengthCriteria {
  label: string
  test: (password: string) => boolean
}

export interface PasswordStrength {
  score: number
  level: 'weak' | 'medium' | 'strong'
  color: string
  bgColor: string
}

export const STRENGTH_CRITERIA: ReadonlyArray<StrengthCriteria> = [
  { label: '8+ caractères', test: (p: string) => p.length >= 8 },
  { label: 'Majuscule', test: (p: string) => /[A-Z]/.test(p) },
  { label: 'Minuscule', test: (p: string) => /[a-z]/.test(p) },
  { label: 'Chiffre', test: (p: string) => /[0-9]/.test(p) },
  { label: 'Caractère spécial', test: (p: string) => /[^A-Za-z0-9]/.test(p) },
] as const

export function getPasswordStrength(password: string) {
  const score = STRENGTH_CRITERIA.reduce((acc, c) => acc + (c.test(password) ? 1 : 0), 0)

  if (score <= 2) {
    return { score, level: 'weak' as const, color: 'bg-red-500', bgColor: 'text-red-600' }
  }
  if (score <= 4) {
    return { score, level: 'medium' as const, color: 'bg-amber-500', bgColor: 'text-amber-600' }
  }
  return { score, level: 'strong' as const, color: 'bg-green-500', bgColor: 'text-green-600' }
}

export function getPasswordStrengthPercent(password: string): number {
  const strength = getPasswordStrength(password)
  return (strength.score / STRENGTH_CRITERIA.length) * 100
}

// Schémas Zod réutilisables
export const passwordSchema = z.string()
  .min(8, 'Le mot de passe doit contenir au moins 8 caractères')
  .max(128, 'Le mot de passe est trop long')
  .regex(/[A-Z]/, 'Au moins une majuscule requise')
  .regex(/[a-z]/, 'Au moins une minuscule requise')
  .regex(/[0-9]/, 'Au moins un chiffre requis')
  .regex(/[^A-Za-z0-9]/, 'Au moins un caractère spécial requis')

export const confirmPasswordSchema = z.string()

export function passwordWithConfirmSchema(message = 'Les mots de passe ne correspondent pas') {
  return z.object({
    new_password: passwordSchema,
    confirm_password: confirmPasswordSchema,
  }).refine((data) => data.new_password === data.confirm_password, {
    message,
    path: ['confirm_password'],
  })
}

export type PasswordForm = z.infer<typeof passwordSchema>
export type ConfirmPasswordForm = z.infer<typeof confirmPasswordSchema>
export type PasswordWithConfirmForm = z.infer<ReturnType<typeof passwordWithConfirmSchema>>