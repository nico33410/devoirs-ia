// Devoirs IA - Settings Page
// Page de paramètres du compte parent

import { useAuth } from '../../contexts/AuthContext'

export function SettingsPage() {
  const { user, logout } = useAuth()

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display font-bold text-2xl sm:text-3xl text-gray-900">
          Paramètres
        </h1>
        <p className="text-gray-600 mt-1">
          Gérez votre compte et vos préférences.
        </p>
      </div>

      <div className="card p-6">
        <h3 className="font-display font-semibold text-lg text-gray-900 mb-4">
          Compte
        </h3>
        <div className="space-y-4">
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <p className="font-medium text-gray-900">
                {user?.full_name || 'Utilisateur'}
              </p>
              <p className="text-sm text-gray-500">{user?.email}</p>
            </div>
            <button
              onClick={logout}
              className="text-sm text-red-600 hover:text-red-800 font-medium"
            >
              Déconnexion
            </button>
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h3 className="font-display font-semibold text-lg text-gray-900 mb-4">
          Préférences de notification
        </h3>
        <div className="space-y-3">
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <p className="font-medium text-gray-900">Alertes de sécurité</p>
              <p className="text-sm text-gray-500">
                Recevez des alertes en cas de contenu sensible détecté
              </p>
            </div>
            <div className="flex items-center gap-2">
              <input type="checkbox" className="rounded text-primary-600 focus:ring-primary-500" />
              <span className="text-sm text-gray-600">Activé</span>
            </div>
          </div>
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <p className="font-medium text-gray-900">Résumé quotidien</p>
              <p className="text-sm text-gray-500">
                Recevez un résumé de l'activité de vos enfants chaque soir
              </p>
            </div>
            <div className="flex items-center gap-2">
              <input type="checkbox" className="rounded text-primary-600 focus:ring-primary-500" />
              <span className="text-sm text-gray-600">Désactivé</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
