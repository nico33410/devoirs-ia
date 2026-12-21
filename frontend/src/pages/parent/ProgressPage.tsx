// Devoirs IA - Progress Page
// Page de progression des enfants

export function ProgressPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display font-bold text-2xl sm:text-3xl text-gray-900">
          Progression des enfants
        </h1>
        <p className="text-gray-600 mt-1">
          Suivez la progression de vos enfants par matière et par session.
        </p>
      </div>

      <div className="card p-12 text-center">
        <div className="w-16 h-16 text-blue-300 mx-auto mb-4">📊</div>
        <h3 className="font-display font-semibold text-lg text-gray-900 mb-2">
          Progression à venir
        </h3>
        <p className="text-gray-600">
          Ajoutez un enfant et lancez une première session pour voir sa progression ici.
        </p>
      </div>
    </div>
  )
}
