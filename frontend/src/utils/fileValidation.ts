// Devoirs IA - Validation des fichiers uploadés (session enfant)

export const MAX_IMAGE_SIZE = 10 * 1024 * 1024 // 10 MB
export const MAX_AUDIO_SIZE = 25 * 1024 * 1024 // 25 MB
export const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']
export const ALLOWED_AUDIO_TYPES = ['audio/wav', 'audio/mpeg', 'audio/ogg', 'audio/webm']

/** Valide une image (format + taille). Retourne null si OK, sinon le message d'erreur. */
export function validateImageFile(file: File): string | null {
  if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
    return "Format d'image non supporté. Utilisez JPEG, PNG ou WebP."
  }
  if (file.size > MAX_IMAGE_SIZE) {
    return `L'image est trop volumineuse (max ${MAX_IMAGE_SIZE / (1024 * 1024)} MB).`
  }
  return null
}

/** Valide un fichier audio (format + taille). Retourne null si OK, sinon le message d'erreur. */
export function validateAudioFile(file: File): string | null {
  if (!ALLOWED_AUDIO_TYPES.includes(file.type)) {
    return 'Format audio non supporté. Utilisez WAV, MP3, OGG ou WebM.'
  }
  if (file.size > MAX_AUDIO_SIZE) {
    return `Le fichier audio est trop volumineux (max ${MAX_AUDIO_SIZE / (1024 * 1024)} MB).`
  }
  return null
}