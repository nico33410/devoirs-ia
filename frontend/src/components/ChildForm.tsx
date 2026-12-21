// Devoirs IA - Child Form Component
// Formulaire réutilisable pour créer ou modifier un enfant

import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import type { ChildWithStats } from '../types'

interface ChildFormProps {
  child?: ChildWithStats
  onSubmit: (data: { first_name: string; age: number | undefined }) => Promise<void>
  isSubmitting: boolean
  onCancel: () => void
}

export function ChildForm({ child, onSubmit, isSubmitting, onCancel }: ChildFormProps) {
  const isEditing = !!child
  const [firstName, setFirstName] = useState(child?.first_name ?? '')
  const [age, setAge] = useState(child?.age ? String(child.age) : '')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    await onSubmit({
      first_name: firstName.trim(),
      age: age ? parseInt(age, 10) : undefined,
    })
  }

  return (
    <div className="card p-6 border-l-4 border-primary-500 mt-6">
      <h3 className="font-display font-bold text-lg text-gray-900 mb-4">
        {isEditing ? `Modifier ${child?.first_name}` : 'Ajouter un enfant'}
      </h3>
      <form onSubmit={handleSubmit} className="space-y-3">
        <div>
          <label htmlFor="childFirstName" className="label">
            Prénom de l'enfant
          </label>
          <input
            id="childFirstName"
            value={firstName}
            onChange={(e) => setFirstName(e.target.value)}
            type="text"
            autoComplete="off"
            className="input"
            placeholder="Ex: Lucas"
            disabled={isSubmitting}
          />
        </div>
        <div>
          <label htmlFor="childAge" className="label">
            Âge de l'enfant (optionnel)
          </label>
          <input
            id="childAge"
            value={age}
            onChange={(e) => setAge(e.target.value)}
            type="number"
            min="3"
            max="18"
            className="input"
            placeholder="Ex: 8"
            disabled={isSubmitting}
          />
        </div>
        <div className="flex gap-2">
          <button
            type="submit"
            disabled={isSubmitting || !firstName.trim()}
            className="btn-primary flex-1"
          >
            {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
            {isEditing ? 'Enregistrer' : 'Créer'}
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="btn-secondary flex-1"
          >
            Annuler
          </button>
        </div>
        {isSubmitting && (
          <p className="text-xs text-gray-500 mt-1">
            {isEditing ? 'Mise à jour en cours...' : 'Création en cours...'}
          </p>
        )}
      </form>
    </div>
  )
}
