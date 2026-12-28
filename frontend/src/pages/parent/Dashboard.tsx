// Devoirs IA - Parent Dashboard
// Tableau de bord principal pour parents

import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../contexts/AuthContext'
import { useChildren } from '../../contexts/ChildrenContext'
import { dashboardApi } from '../../services/api'
import { ChildCard } from '../../components/ChildCard'
import { ChildForm } from '../../components/ChildForm'
import type { ChildWithStats, DashboardOverviewResponse } from '../../types'

import {
  Plus,
  Users,
  Settings,
  LogOut,
  ChevronDown,
} from 'lucide-react'

export function ParentDashboard() {
  const { user, logout } = useAuth()
  const {
    children,
    selectedChild,
    selectChild,
    loading: childrenLoading,
    fetchChildren,
    createChild,
    deleteChild,
    updateChild,
  } = useChildren()
  const navigate = useNavigate()
  const [creating, setCreating] = useState(false)
  const [showAddChild, setShowAddChild] = useState(false)
  const [editingChild, setEditingChild] = useState<ChildWithStats | null>(null)
  const [stats, setStats] = useState<DashboardOverviewResponse | null>(null)
  const [loadingStats, setLoadingStats] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  // Fetch stats on mount
  useEffect(() => {
    const loadStats = async () => {
      try {
        const response = await dashboardApi.overview()
        setStats(response.data)
      } catch (error) {
        console.error('Failed to load stats:', error)
      } finally {
        setLoadingStats(false)
      }
    }
    loadStats()
  }, [])

  const handleCreateChild = async (data: { first_name: string; age: number | undefined }) => {
    setCreating(true)
    setError(null)
    try {
      const newChild = await createChild(data)
      setCreating(false)
      // Fermer le formulaire après création réussie (la page Enfants et la
      // branche Édition le faisaient déjà — le dashboard oubliait ce close).
      setShowAddChild(false)
      // Sélectionner le nouvel enfant créé
      selectChild(newChild)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erreur lors de la création de l\'enfant')
      console.error('Failed to create child:', err)
      setCreating(false)
    }
  }

  const handleEditChild = async (child: ChildWithStats) => {
    setEditingChild(child)
  }

  const handleSaveEditChild = async (data: { first_name: string; age: number | undefined }) => {
    if (!editingChild) return
    setCreating(true)
    try {
      // Mettre à jour l'enfant via l'API et récupérer l'enfant mis à jour
      const updatedChild = await updateChild(editingChild.id, data)
      // Rafraîchir la liste complète
      await fetchChildren()
      // Sélectionner l'enfant modifié
      selectChild(updatedChild ?? null)
      setEditingChild(null)
      setCreating(false)
    } catch (error) {
      console.error('Failed to update child:', error)
      setCreating(false)
    }
  }

  const handleCancelEditChild = () => {
    setEditingChild(null)
    setCreating(false)
  }

  const handleDeleteChild = async (childId: string) => {
    if (!confirm('Supprimer cet enfant ? Toutes ses données seront perdues.')) return
    try {
      await deleteChild(childId)
    } catch (error) {
      console.error('Failed to delete child:', error)
    }
  }

  if (childrenLoading && children.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    )
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-display font-bold text-2xl sm:text-3xl text-gray-900">
            Bienvenue, {user?.full_name || 'Parent'} 👋
          </h1>
          <p className="text-gray-600 mt-1">Suivez la progression de vos enfants</p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowAddChild(true)}
            className="btn-primary flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Ajouter un enfant
          </button>

          {/* User menu */}
          <div className="relative">
            <button
              onClick={() => setUserMenuOpen(!userMenuOpen)}
              className="flex items-center gap-2 p-2 rounded-lg hover:bg-gray-100"
            >
              <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                <span className="text-primary-700 font-medium">
                  {user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'}
                </span>
              </div>
              <ChevronDown className="w-4 h-4 text-gray-500" />
            </button>

            {userMenuOpen && (
              <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-100 py-1 z-50">
                <div className="px-4 py-2 border-b border-gray-100">
                  <p className="text-sm font-medium text-gray-900">
                    {user?.full_name || 'Utilisateur'}
                  </p>
                  <p className="text-xs text-gray-500 truncate">{user?.email}</p>
                </div>
                <Link
                  to="/settings"
                  className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                >
                  <Settings className="w-4 h-4" />
                  Paramètres
                </Link>
                <button
                  onClick={logout}
                  className="flex items-center gap-2 w-full px-4 py-2 text-sm text-red-600 hover:bg-gray-50"
                >
                  <LogOut className="w-4 h-4" />
                  Déconnexion
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Quick Stats */}
      <QuickStats stats={stats} loading={loadingStats} />

      {/* Alerts Summary */}
      {/* AlertSummary component to be implemented */}

      {/* Children Grid */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-display font-bold text-xl text-gray-900">Mes enfants</h2>
          {children.length > 0 && (
            <select
              value={selectedChild?.id || ''}
              onChange={(e) => {
                const child = children.find((c) => c.id === e.target.value)
                selectChild(child || null)
                if (child) navigate(`/dashboard`)
              }}
              className="input w-auto"
            >
              {children.map((child) => (
                <option key={child.id} value={child.id}>
                  {child.first_name} ({child.age ? `${child.age} ans` : 'âge non renseigné'})
                </option>
              ))}
            </select>
          )}
        </div>

        {children.length === 0 ? (
          <div className="card p-12 text-center">
            <Users className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <h3 className="font-display font-semibold text-lg text-gray-900 mb-2">
              Aucun enfant ajouté
            </h3>
            <p className="text-gray-600 mb-6">
              Commencez par ajouter le profil de votre enfant
            </p>
            <button onClick={() => setShowAddChild(true)} className="btn-primary">
              <Plus className="w-4 h-4 mr-2" />
              Ajouter mon premier enfant
            </button>
          </div>
        ) : (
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
        )}
      </div>

      {/* Selected Child Details */}
      {selectedChild && (
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-display font-bold text-lg text-gray-900">
              {selectedChild.first_name} - Vue d'ensemble
            </h3>
            <div className="flex items-center gap-2">
              <button
                onClick={() => navigate(`/children/${selectedChild.id}`)}
                className="btn-secondary text-sm"
              >
                Voir le détail
              </button>
              <button
                onClick={() => navigate(`/child/${selectedChild.id}`)}
                className="btn-success text-sm"
              >
                Mode enfant
              </button>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Sessions" value={selectedChild.total_sessions} icon="📚" color="blue" />
            <StatCard
              label="Interactions"
              value={selectedChild.total_interactions}
              icon="💬"
              color="green"
            />
            <StatCard label="Série" value={`${selectedChild.current_streak}j`} icon="🔥" color="orange" />
            <StatCard
              label="Matière favorite"
              value={selectedChild.favorite_subject || '—'}
              icon="⭐"
              color="purple"
            />
          </div>
        </div>
      )}

      {/* Ajouter / Modifier un enfant */}
      {editingChild && (
        <ChildForm
          key={editingChild.id}
          child={editingChild}
          onSubmit={handleSaveEditChild}
          isSubmitting={creating}
          onCancel={handleCancelEditChild}
        />
      )}
      {!editingChild && showAddChild && (
        <ChildForm
          child={undefined}
          onSubmit={handleCreateChild}
          isSubmitting={creating}
          onCancel={() => setShowAddChild(false)}
        />
      )}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-800 p-4 rounded-lg mt-4">
          {error}
          <button
            onClick={() => setError(null)}
            className="ml-2 text-xs underline hover:text-red-600"
          >
            Fermer
          </button>
        </div>
      )}
      {!editingChild && !showAddChild && children.length === 0 && (
        <button
          onClick={() => setShowAddChild(true)}
          className="btn-primary"
        >
          <Plus className="w-4 h-4 mr-2" />
          Ajouter mon premier enfant
        </button>
      )}
    </div>
  )
}

// Sub-components
function StatCard({
  label,
  value,
  icon,
  color,
}: {
  label: string
  value: number | string
  icon: string
  color: 'blue' | 'green' | 'orange' | 'purple'
}) {
  const colors: Record<string, string> = {
    blue: 'bg-blue-50 text-blue-600 border-blue-200',
    green: 'bg-green-50 text-green-600 border-green-200',
    orange: 'bg-orange-50 text-orange-600 border-orange-200',
    purple: 'bg-purple-50 text-purple-600 border-purple-200',
  }

  return (
    <div
      className={`p-4 rounded-xl border ${
        colors[color] || colors.blue
      }`}
    >
      <div className="flex items-center gap-3">
        <span className="text-2xl">{icon}</span>
        <div>
          <p className="text-2xl font-bold">{value}</p>
          <p className="text-xs font-medium">{label}</p>
        </div>
      </div>
    </div>
  )
}

function QuickStats({
  stats,
  loading,
}: {
  stats: DashboardOverviewResponse | null
  loading: boolean
}) {
  if (loading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="card p-6 animate-pulse">
            <div className="h-4 bg-gray-200 rounded w-3/4 mb-2"></div>
            <div className="h-8 bg-gray-200 rounded w-1/2"></div>
          </div>
        ))}
      </div>
    )
  }

  if (!stats) return null

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <QuickStatCard label="Aujourd'hui" value={stats.total_sessions_today} icon="📅" color="blue" />
      <QuickStatCard label="Cette semaine" value={stats.total_sessions_week} icon="📊" color="green" />
      <QuickStatCard label="Ce mois" value={stats.total_sessions_month} icon="📈" color="purple" />
      <QuickStatCard
        label="Alertes non lues"
        value={stats.alerts_unread}
        icon="⚠️"
        color={stats.alerts_unread > 0 ? 'red' : 'gray'}
      />
    </div>
  )
}

function QuickStatCard({
  label,
  value,
  icon,
  color,
}: {
  label: string
  value: number
  icon: string
  color: 'blue' | 'green' | 'purple' | 'red' | 'gray'
}) {
  const colors: Record<string, string> = {
    blue: 'bg-blue-50 border-blue-200',
    green: 'bg-green-50 border-green-200',
    purple: 'bg-purple-50 border-purple-200',
    red: 'bg-red-50 border-red-200',
    gray: 'bg-gray-50 border-gray-200',
  }

  return (
    <div className={`card p-6 border ${colors[color] || colors.gray}`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-600">{label}</p>
          <p className="text-3xl font-bold text-gray-900 mt-1">{value}</p>
        </div>
        <span className="text-3xl">{icon}</span>
      </div>
    </div>
  )
}
