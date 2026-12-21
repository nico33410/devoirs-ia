// Devoirs IA - Auth Storage Hook
// Gestion sécurisée des tokens dans localStorage

interface AuthTokens {
  access_token: string
  refresh_token: string
}

interface JWTPayload {
  exp: number
  [key: string]: unknown
}

const TOKEN_KEY = 'devoirs_auth_tokens'

// Type guard to validate AuthTokens shape
function isAuthTokens(value: unknown): value is AuthTokens {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as AuthTokens).access_token === 'string' &&
    typeof (value as AuthTokens).refresh_token === 'string'
  )
}

export function getAuthTokens(): AuthTokens | null {
  try {
    const stored = localStorage.getItem(TOKEN_KEY)
    if (!stored) return null
    const parsed = JSON.parse(stored)
    return isAuthTokens(parsed) ? parsed : null
  } catch {
    return null
  }
}

export function setAuthTokens(tokens: AuthTokens): void {
  try {
    localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens))
  } catch (e) {
    console.error('Failed to store auth tokens:', e)
  }
}

export function clearAuthTokens(): void {
  try {
    localStorage.removeItem(TOKEN_KEY)
  } catch (e) {
    console.error('Failed to clear auth tokens:', e)
  }
}

export function isTokenExpired(token: string): boolean {
  try {
    const payloadBase64 = token.split('.')[1]
    if (!payloadBase64) return true
    const payload = JSON.parse(atob(payloadBase64)) as JWTPayload
    const exp = payload.exp
    if (typeof exp !== 'number') return true
    return Date.now() >= exp * 1000 // Convert to milliseconds
  } catch {
    return true
  }
}
