// Devoirs IA - Child Home Page
// Page d'accueil pour l'enfant (choix matière, nouvelle session)

import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Session, Subject, SessionStatus } from '../../types'
import { sessionsApi } from '../../services/api'
import { BookOpen, Calculator, Languages, Globe, FlaskConical, Clock, CheckCircle, ArrowRight } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

const SUBJECTS: { value: Subject; label: string; icon: LucideIcon; color: string; gradient: string }[] = [
  { value: 'mathematiques', label: 'Mathématiques', icon: Calculator, color: 'blue', gradient: 'from-blue-400 to-blue-600' },
  { value: 'francais', label: 'Français', icon: BookOpen, color: 'red', gradient: 'from-red-400 to-red-600' },
  { value: 'anglais', label: 'Anglais', icon: Languages, color: 'green', gradient: 'from-green-400 to-green-600' },
  { value: 'histoire', label: 'Histoire', icon: Globe, color: 'amber', gradient: 'from-amber-400 to-amber-600' },
  { value: 'geographie', label: 'Géographie', icon: Globe, color: 'teal', gradient: 'from-teal-400 to-teal-600' },
  { value: 'sciences', label: 'Sciences', icon: FlaskConical, color: 'purple', gradient: 'from-purple-400 to-purple-600' },
  { value: 'culture_generale', label: 'Culture G.', icon: BookOpen, color: 'indigo', gradient: 'from-indigo-400 to-indigo-600' },
]

export function ChildHomePage() {
  const { childCode } = useParams<{ childCode: string }>()
  const navigate = useNavigate()
  const [recentSessions, setRecentSessions] = useState<Session[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedSubject, setSelectedSubject] = useState<Subject | null>(null)
  const [topic, setTopic] = useState('')
  const [creating, setCreating] = useState(false)

  const loadRecentSessions = useCallback(async () => {
    if (!childCode) return
    try {
      const response = await sessionsApi.list({ child_id: childCode, limit: 5 })
      setRecentSessions(response.data)
    } catch (error) {
      console.error('Failed to load sessions:', error)
    } finally {
      setLoading(false)
    }
  }, [childCode])

  useEffect(() => {
    loadRecentSessions()
  }, [loadRecentSessions])

  const handleCreateSession = async () => {
    if (!selectedSubject || !childCode) return
    setCreating(true)
    try {
      const response = await sessionsApi.create({
        child_id: childCode,
        subject: selectedSubject,
        topic: topic || undefined,
      })
      navigate(`/child/${childCode}/session/${response.data.id}`)
    } catch (error) {
      console.error('Failed to create session:', error)
    } finally {
      setCreating(false)
    }
  }

  // Clic sur une matière = simple SÉLECTION (surlignage) ; la session ne
  // démarre que via le bouton « C'est parti ! ».
  // (Avant : handleQuickStart appelait handleCreateSession() juste après
  // setSelectedSubject() → closure avec l'État React périmé : le 1er clic
  // ne démarrait rien, le 2e clic démarrait une session avec la matière
  // PRÉCÉDENTE — bug « choisir une matière puis une autre démarre la
  // conversation ».)
  const handleSelectSubject = (subject: Subject) => {
    setSelectedSubject(subject)
  }

  const getStatusLabel = (status: SessionStatus) => {
    const labels: Record<SessionStatus, string> = {
      active: 'En cours',
      completed: 'Terminée',
      abandoned: 'Abandonnée',
      paused: 'En pause',
    }
    return labels[status]
  }

  const getStatusColor = (status: SessionStatus) => {
    const colors: Record<SessionStatus, string> = {
      active: 'bg-blue-100 text-blue-700',
      completed: 'bg-green-100 text-green-700',
      abandoned: 'bg-gray-100 text-gray-700',
      paused: 'bg-yellow-100 text-yellow-700',
    }
    return colors[status]
  }

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div className="text-center">
        <h1 className="font-display font-bold text-3xl bg-gradient-to-r from-primary-600 to-purple-600 bg-clip-text text-transparent">
          Bonjour ! 👋
        </h1>
        <p className="text-gray-600 mt-1">Qu'est-ce qu'on travaille aujourd'hui ?</p>
      </div>

      {/* Subject Grid */}
      <div>
        <h2 className="font-display font-semibold text-lg text-gray-900 mb-4 flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-primary-600" />
          Choisis une matière
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
          {SUBJECTS.map((subject) => (
            <button
              key={subject.value}
              onClick={() => handleSelectSubject(subject.value)}
              disabled={creating}
              className={`relative p-4 rounded-xl border-2 transition-all duration-200 tap-highlight-none ${
                selectedSubject === subject.value
                  ? `border-${subject.color}-500 bg-${subject.color}-50 ring-2 ring-${subject.color}-200`
                  : 'border-gray-200 hover:border-primary-300 hover:bg-gray-50'
              }`}
            >
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-3 bg-gradient-to-br ${subject.gradient}`}>
                <subject.icon className="w-6 h-6 text-white" />
              </div>
              <p className="font-display font-semibold text-gray-900 text-center">{subject.label}</p>
              {selectedSubject === subject.value && (
                <div className="absolute top-2 right-2 w-5 h-5 bg-primary-500 rounded-full flex items-center justify-center">
                  <CheckCircle className="w-3 h-3 text-white" />
                </div>
              )}
            </button>
          ))}
        </div>

        {/* Topic input */}
        <div className="mt-6">
          <label className="label">Sujet précis (optionnel)</label>
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder=""
            className="input text-left"
            maxLength={100}
          />
        </div>

        {/* Start button */}
        <button
          onClick={handleCreateSession}
          disabled={!selectedSubject || creating}
          className="btn-primary w-full py-4 text-lg mt-6"
        >
          {creating ? (
            <span className="flex items-center justify-center gap-2">
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"/></svg>
              Création...
            </span>
          ) : (
            <span className="flex items-center justify-center gap-2">
              <span className="text-2xl">🚀</span>
              C'est parti !
              <ArrowRight className="w-5 h-5" />
            </span>
          )}
        </button>
      </div>

      {/* Recent Sessions */}
      {recentSessions.length > 0 && (
        <div>
          <h2 className="font-display font-semibold text-lg text-gray-900 mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-primary-600" />
            Sessions récentes
          </h2>
          <div className="space-y-3">
            {recentSessions.map((session) => (
              <button
                key={session.id}
                onClick={() => navigate(`/child/${childCode}/session/${session.id}`)}
                className="w-full p-4 rounded-xl border border-gray-200 hover:border-primary-300 hover:bg-gray-50 transition-colors text-left tap-highlight-none"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                      <span className="text-xl">📚</span>
                    </div>
                    <div>
                      <p className="font-medium text-gray-900">{session.topic || session.subject}</p>
                      <p className="text-xs text-gray-500">
                        {new Date(session.started_at).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })}
                        • {session.duration_seconds ? `${Math.round(session.duration_seconds / 60)} min` : 'En cours'}
                      </p>
                    </div>
                  </div>
                  <span className={`badge ${getStatusColor(session.status)}`}>
                    {getStatusLabel(session.status)}
                  </span>
                </div>
                {session.status === 'active' && (
                  <p className="mt-2 text-sm text-primary-600 flex items-center gap-1">
                    <span className="w-2 h-2 bg-primary-500 rounded-full animate-pulse"></span>
                    Continuer cette session
                  </p>
                )}
              </button>
            ))}
          </div>
        </div>
      )}

      {recentSessions.length === 0 && !loading && (
        <div className="text-center py-12">
          <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-3xl">📝</span>
          </div>
          <p className="text-gray-600">Aucune session pour l'instant</p>
          <p className="text-sm text-gray-500 mt-1">Choisis une matière ci-dessus pour commencer !</p>
        </div>
      )}
    </div>
  )
}