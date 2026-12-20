// Devoirs IA - Test E2E First Login
// Flux : login admin → redirect /first-login → changer MDP → redirect /dashboard

import { test, expect } from '@playwright/test'

test('first login flow: login admin → /first-login → change password → /dashboard', async ({ page }) => {
  // 1. Aller sur la page de login
  await page.goto('/login')

  // 2. Remplir les identifiants admin (crée par le bootstrap au démarrage)
  await page.fill('#email', 'admin@devoirs-ia.com')
  await page.fill('#password', 'Chang3MeN0w!SecurePassword123')

  // 3. Soumettre le formulaire de connexion
  await page.click('button[type="submit"]')

  // 4. Redirection vers /first-login car must_change_password=true
  await expect(page).toHaveURL('/first-login')

  // 5. Remplir le formulaire de changement de mot de passe
  await page.fill('#current_password', 'Chang3MeN0w!SecurePassword123')
  await page.fill('#new_password', 'NewSecurePass456!New')
  await page.fill('#confirm_password', 'NewSecurePass456!New')

  // 6. Soumettre le changement de mot de passe
  await page.click('button[type="submit"]')

  // 7. Redirection vers /dashboard après succès
  await expect(page).toHaveURL('/dashboard')
})
