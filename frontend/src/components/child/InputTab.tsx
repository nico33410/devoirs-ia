// Devoirs IA - Input Tab (sélection texte / photo / audio)

import type { LucideIcon } from 'lucide-react'

interface InputTabProps {
  label: string
  icon: LucideIcon
  active: boolean
  onClick: () => void
}

export function InputTab({ label, icon: Icon, active, onClick }: InputTabProps) {
  return (
    <button
      onClick={onClick}
      className={`flex-1 flex flex-col items-center gap-1 py-2 px-2 rounded-xl transition-colors tap-highlight-none ${
        active
          ? 'bg-primary-100 text-primary-700'
          : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
      }`}
    >
      <Icon className="w-5 h-5" />
      <span className="text-xs font-medium">{label}</span>
    </button>
  )
}