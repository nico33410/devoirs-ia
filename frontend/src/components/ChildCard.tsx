// Devoirs IA - Child Card Component
// Carte affichant un enfant dans le dashboard parent

import { useState } from 'react'
import { ChildWithStats } from '../types'
import { Trash2, MoreVertical, Edit, ExternalLink } from 'lucide-react'

interface ChildCardProps {
  child: ChildWithStats
  isSelected: boolean
  onSelect: () => void
  onEdit: (child: ChildWithStats) => void
  onDelete: () => void
}

export function ChildCard({ child, isSelected, onSelect, onEdit, onDelete }: ChildCardProps) {
  const [menuOpen, setMenuOpen] = useState(false)

  const getAvatar = (avatar: string | null, name: string) => {
    if (avatar) return avatar
    const emojis = ['👦', '👧', '🧒', '👶', '🧑', '🧓']
    // Edge case: empty name -> default emoji
    const index = name.length > 0 ? name.charCodeAt(0) % emojis.length : 0
    return emojis[index]
  }

  const getSchoolLevelLabel = (level: string | null) => {
    if (!level) return 'Non renseigné'
    const labels: Record<string, string> = {
      CP: 'CP',
      CE1: 'CE1',
      CE2: 'CE2',
      CM1: 'CM1',
      CM2: 'CM2',
      '6eme': '6ème',
      '5eme': '5ème',
      '4eme': '4ème',
      '3eme': '3ème',
      '2nde': '2nde',
      '1ere': '1ère',
      terminale: 'Terminale',
      autre: 'Autre',
    }
    return labels[level] ?? level
  }

  return (
    <div
      className={`card overflow-visible transition-all duration-200 cursor-pointer ${
        isSelected
          ? 'ring-2 ring-primary-500 shadow-lg border-transparent'
          : 'hover:shadow-md hover:border-primary-200'
      }`}
      onClick={onSelect}
    >
      <div className="p-4">
        {/* Header with avatar and menu */}
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-3xl">
              {getAvatar(child.avatar, child.first_name)}
            </div>
            <div className="min-w-0">
              <h3 className="font-display font-semibold text-lg text-gray-900 truncate">
                {child.first_name}
              </h3>
              <p className="text-sm text-gray-500">
                {child.age ? `${child.age} ans` : 'Âge non renseigné'}
                {child.school_level && ` • ${getSchoolLevelLabel(child.school_level)}`}
              </p>
            </div>
          </div>

          {/* Menu dropdown */}
          <div className="relative">
            <button
              onClick={(e) => {
                e.stopPropagation()
                setMenuOpen(!menuOpen)
              }}
              className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100"
              aria-label="Options"
            >
              <MoreVertical className="w-5 h-5" />
            </button>

            {menuOpen && (
              <>
                <div className="fixed inset-0 z-40" onClick={() => setMenuOpen(false)} />
                <div className="absolute right-0 mt-1 w-40 bg-white rounded-lg shadow-lg border border-gray-100 py-1 z-50">
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      setMenuOpen(false)
                      onSelect()
                    }}
                    className="flex items-center gap-2 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Sélectionner
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      setMenuOpen(false)
                      onEdit(child)
                    }}
                    className="flex items-center gap-2 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                  >
                    <Edit className="w-4 h-4" />
                    Modifier
                  </button>
                  <hr className="my-1 border-gray-100" />
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      setMenuOpen(false)
                      onDelete()
                    }}
                    className="flex items-center gap-2 w-full px-4 py-2 text-sm text-red-600 hover:bg-gray-50"
                  >
                    <Trash2 className="w-4 h-4" />
                    Supprimer
                  </button>
                </div>
              </>
            )}
          </div>
        </div>

        {/* Stats badges */}
        <div className="flex flex-wrap gap-2">
          <span className="badge-primary">{child.total_sessions} sessions</span>
          <span className="badge-success">{child.total_interactions} interactions</span>
          {child.current_streak > 0 && (
            <span className="badge-warning">🔥 {child.current_streak}j série</span>
          )}
        </div>

        {/* Last activity */}
        {child.last_active_at && (
          <p className="mt-3 text-xs text-gray-500">
            Dernière activité :{' '}
            {new Date(child.last_active_at).toLocaleDateString('fr-FR', {
              day: 'numeric',
              month: 'long',
            })}
          </p>
        )}

        {/* Selected indicator */}
        {isSelected && (
          <div className="mt-3 pt-3 border-t border-primary-100">
            <p className="text-xs text-primary-700 flex items-center gap-1">
              <span className="w-1.5 h-1.5 bg-primary-500 rounded-full animate-pulse"></span>
              Enfant sélectionné
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
