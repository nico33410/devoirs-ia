// Devoirs IA - Children Page
// Liste des enfants du parent
// Ajout/modification via le composant partagé ChildForm (même contrôle
// que le dashboard principal — factorisation DRY, avec champ âge)

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useChildren } from '../../contexts/ChildrenContext'
import { ChildCard } from '../../components/ChildCard'
import { ChildForm } from '../../components/ChildForm'
import type { ChildWithStats } from '../../types'
import { Plus } from 'lucide-react'

export function ChildrenPage() {
  const {
    children,
    selectedChild,
    selectChild,
    createChild,
    updateChild,
    deleteChild,
    fetchChildren,
  } = useChildren()
  const navigate = useNavigate()
  const [showAddChild, setShowAddChild] = useState(false)
  const [editingChild, setEditingChild] = useState<ChildWithStats | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleCreateChild = async (data: { first_name: string; age: number | undefined }) => {
    setSaving(true)
    setError(null)
    try {
      const newChild = await createChild(data)
      selectChild(newChild)
      setShowAddChild(false)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Erreur lors de la création de l'enfant")
      console.error('Failed to create child:', err)
    } finally {
      setSaving(false)
    }
  }

  const handleEditChild = (child: ChildWithStats) => {
    setEditingChild(child)
    setShowAddChild(false)
  }

  const handleSaveEditChild = async (data: { first_name: string; age: number | undefined }) => {
    if (!editingChild) return
    setSaving(true)
    setError(null)
    try {
      await updateChild(editingChild.id, data)
      await fetchChildren()
      setEditingChild(null)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Erreur lors de la modification de l'enfant")
      console.error('Failed to update child:', err)
    } finally {
      setSaving(false)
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
          onClick={() => {
            setEditingChild(null)
            setShowAddChild(true)
          }}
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
                onEdit={handleEditChild}
                onDelete={() => handleDeleteChild(child.id)}
              />
            ))}
          </div>
        </div>
      )}

      {/* Ajouter / Modifier un enfant — composant partagé avec le dashboard */}
      {editingChild && (
        <ChildForm
          key={editingChild.id}
          child={editingChild}
          onSubmit={handleSaveEditChild}
          isSubmitting={saving}
          onCancel={() => setEditingChild(null)}
        />
      )}
      {!editingChild && showAddChild && (
        <ChildForm
          onSubmit={handleCreateChild}
          isSubmitting={saving}
          onCancel={() => setShowAddChild(false)}
        />
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-800 p-4 rounded-lg">
          {error}
          <button
            onClick={() => setError(null)}
            className="ml-2 text-xs underline hover:text-red-600"
          >
            Fermer
          </button>
        </div>
      )}
    </div>
  )
}