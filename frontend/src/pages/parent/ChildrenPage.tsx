// Devoirs IA - Children Page
// Liste des enfants du parent

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useChildren } from '../../contexts/ChildrenContext'
import { ChildCard } from '../../components/ChildCard'
import { Plus } from 'lucide-react'

export function ChildrenPage() {
  const {
    children,
    selectedChild,
    selectChild,
    createChild,
    deleteChild,
  } = useChildren()
  const navigate = useNavigate()
  const [showAddChild, setShowAddChild] = useState(false)
  const [newChildName, setNewChildName] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleCreateChild = async () => {
    if (!newChildName.trim()) return
    setCreating(true)
    setError(null)
    try {
      await createChild({ first_name: newChildName.trim() })
      setNewChildName('')
      setShowAddChild(false)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erreur lors de la création de l\'enfant')
      console.error('Failed to create child:', err)
    } finally {
      setCreating(false)
    }
  }

  const handleDeleteChild = async (childId: string) => {
    if (!confirm('Supprimer cet enfant ? Toutes ses données seront perdues.')) return
    try {
      await deleteChild(childId)
    } catch (error) {
      console.error('Failed to delete child:', error)
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-display font-bold text-2xl sm:text-3xl text-gray-900">
            Mes enfants
          </h1>
          <p className="text-gray-600 mt-1">Gérez les profils de vos enfants</p>
        </div>

        <button
          onClick={() => setShowAddChild(true)}
          className="btn-primary flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Ajouter un enfant
        </button>
      </div>

      {children.length === 0 ? (
        <div className="card p-12 text-center">
          <div className="w-16 h-16 text-gray-300 mx-auto mb-4">
            👶
          </div>
          <h3 className="font-display font-semibold text-lg text-gray-900 mb-2">
            Aucun enfant ajouté
          </h3>
          <p className="text-gray-600 mb-6">
            Commencez par ajouter le profil de votre enfant
          </p>
          <button
            onClick={() => setShowAddChild(true)}
            className="btn-primary"
          >
            <Plus className="w-4 h-4 mr-2" />
            Ajouter mon premier enfant
          </button>
        </div>
      ) : (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display font-bold text-xl text-gray-900">
              Profils enfants
            </h2>
            {selectedChild && (
              <button
                onClick={() => navigate(`/dashboard`)}
                className="btn-secondary text-sm"
              >
                Retour au dashboard
              </button>
            )}
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {children.map((child) => (
              <ChildCard
                key={child.id}
                child={child}
                isSelected={selectedChild?.id === child.id}
                onSelect={() => selectChild(child)}
                onEdit={() => {}}
                onDelete={() => handleDeleteChild(child.id)}
              />
            ))}
          </div>
        </div>
      )}

      {showAddChild && (
        <div className="card p-6 border-l-4 border-primary-500 mt-6">
          <h3 className="font-display font-semibold text-lg text-gray-900 mb-4">
            Ajouter un enfant
          </h3>
          <form
            onSubmit={(e) => {
              e.preventDefault()
              handleCreateChild()
            }}
            className="space-y-3"
          >
            <div>
              <label htmlFor="newChildName" className="label">
                Prénom de l'enfant
              </label>
              <input
                id="newChildName"
                value={newChildName}
                onChange={(e) => setNewChildName(e.target.value)}
                type="text"
                autoComplete="off"
                className="input"
                placeholder="Ex: Lucas"
                disabled={creating}
              />
            </div>
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={creating || !newChildName.trim()}
                className="btn-primary flex-1"
              >
                {creating ? 'Création...' : 'Créer'}
              </button>
              <button
                type="button"
                onClick={() => setShowAddChild(false)}
                className="btn-secondary flex-1"
              >
                Annuler
              </button>
            </div>
            {creating && (
              <p className="text-xs text-gray-500 mt-1">Création en cours...</p>
            )}
            {error && (
              <p className="text-xs text-red-600 mt-1">{error}</p>
            )}
          </form>
        </div>
      )}
    </div>
  )
}
