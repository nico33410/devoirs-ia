// Devoirs IA - Pédagogie : emojis d'actions + formatage d'affichage

const ACTION_EMOJIS: Record<string, string> = {
  question: '❓',
  hint: '💡',
  validation: '✅',
  recitation: '🎤',
  encouragement: '💪',
  reformulation: '🔄',
  redirect: '🚫',
  clarification: '🤔',
}

/** Retourne l'emoji associé à une action pédagogique (💬 par défaut). */
export function getActionEmoji(action: string | null): string {
  return ACTION_EMOJIS[action || ''] || '💬'
}

/** Formate un timestamp ISO en HH:MM (locale fr-FR). */
export function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
}