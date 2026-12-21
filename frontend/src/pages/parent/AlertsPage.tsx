// Devoirs IA - Alerts Page
// Page d'alertes de sécurité pour parents

export function AlertsPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display font-bold text-2xl sm:text-3xl text-gray-900">
          Alertes de sécurité
        </h1>
        <p className="text-gray-600 mt-1">
          Les alertes de sécurité apparaissent ici quand du contenu sensible est détecté.
        </p>
      </div>

      <div className="card p-12 text-center">
        <div className="w-16 h-16 text-green-300 mx-auto mb-4">✅</div>
        <h3 className="font-display font-semibold text-lg text-gray-900 mb-2">
          Aucune alerte
        </h3>
        <p className="text-gray-600">
          Aucune alerte de sécurité n'a été déclenchée pour le moment.
        </p>
      </div>
    </div>
  )
}
