// Devoirs IA - Hook de validation de mot de passe
// Partagé entre RegisterPage, FirstLoginPage et ResetPasswordPage

import { useState } from 'react'
import { z } from 'zod'

const passwordSchema = z.string()
  .min(8, 'Le mot de passe doit contenir au moins 8 caractères')
  .regex(/[A-Z]/, 'Au moins une majuscule requise')
  .regex(/[a-z]/, 'Au moins une minuscule requise')
  .regex(/[0-9]/, 'Au moins un chiffre requis')
  .regex(/[^A-Za-z0-9]/, 'Au moins un caractère spécial requis')

export function usePasswordValidation() {
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)

  const strength = getPasswordStrength(newPassword)

  return {
    newPassword,
    setNewPassword,
    confirmPassword,
    setConfirmPassword,
    showPassword,
    setShowPassword,
    showConfirmPassword,
    setShowConfirmPassword,
    strength,
    isValid: passwordSchema.safeParse(newPassword).success,
    confirmMatch: newPassword === confirmPassword && newPassword.length > 0,
  }
}

function getPasswordStrength(password: string): { score: number; level: 'weak' | 'medium' | 'strong'; color: string } {
  const criteria = [
    password.length >= 8,
    /[A-Z]/.test(password),
    /[a-z]/.test(password),
    /[0-9]/.test(password),
    /[^A-Za-z0-9]/.test(password),
  ]

  const score = criteria.filter(Boolean).length

  if (score <= 2) {
    return { score, level: 'weak', color: 'bg-red-500' }
  }
  if (score <= 4) {
    return { score, level: 'medium', color: 'bg-amber-500' }
  }
  return { score, level: 'strong', color: 'bg-green-500' }
}

export const passwordCriteria = [
  { label: '8+ caractères', test: (p: string) => p.length >= 8 },
  { label: 'Majuscule', test: (p: string) => /[A-Z]/.test(p) },
  { label: 'Minuscule', test: (p: string) => /[a-z]/.test(p) },
  { label: 'Chiffre', test: (p: string) => /[0-9]/.test(p) },
  { label: 'Caractère spécial', test: (p: string) => /[^A-Za-z0-9]/.test(p) },
]
