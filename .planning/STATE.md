# STATE: AI Homework Assistant (Devoirs IA)

## Project Memory

### Initialisation
- **Date** : 2026-12-18
- **Initiateur** : Utilisateur (besoin personnel/familial)
- **Contexte** : Projet éducatif IA pour enfants, sécurité intégrée, déploiement Docker

### Decisions Log

| Date | Decision | Rationale | Alternatives Considered |
|------|----------|-----------|------------------------|
| 2026-12-18 | LLM Provider : NVIDIA NIM (Nemotron/Llama) | Clé API NVIDIA demandée, modèles performants, OpenAI-compatible | OpenAI, Anthropic, Local (Ollama) |
| 2026-12-18 | Backend : Python FastAPI | Écosystème ML/AI, async natif, typing, productivité | Node.js, Go, Rust |
| 2026-12-18 | Frontend : React PWA (Vite + Tailwind) | Mobile-first, offline, pas d'App Store, dev rapide | React Native, Flutter, Tauri, Vue |
| 2026-12-18 | DB : SQLite (MVP) → PostgreSQL (prod) | Fichier unique, zero-config, facile backup/Docker | PostgreSQL direct, MongoDB |
| 2026-12-18 | OCR : Tesseract/PaddleOCR local | Gratuit, pas de coûts API, vie privée, GPU optionnel | Google Vision, Azure, AWS Textract |
| 2026-12-18 | STT : Whisper.cpp local | Gratuit, multilingue, modèles small/base rapides | OpenAI Whisper API, Gladia, Deepgram |
| 2026-12-18 | TTS : Piper/Coqui local (fallback Web Speech) | Gratuit, voix FR naturelles, offline | ElevenLabs, OpenAI TTS, Azure |
| 2026-12-18 | Modération : Multi-couches (regex + Llama-Guard + LLM judge) | Défense en profondeur, configurable, explicable | Perspective API only, OpenAI Moderation only |
| 2026-12-18 | Auth enfant : Code parent / QR / Magic link | Pas de mot de passe enfant, simplicité max | Compte enfant complet, OAuth |
| 2026-12-18 | Déploiement : Docker Compose sur VPS | Simple, portable, pas de K8s complexity | Kubernetes, Serverless, PaaS |

### Key Context for Future Sessions

#### Pédagogie (Non-négociable)
- **RÈGLE ABSOLUE** : L'IA ne donne JAMAIS la réponse directe
- Approche : Socratique → Questions guidantes → Indices progressifs → Validation explicite
- Mode "Récitation" : Enfant doit reformuler/expliciter à voix haute (texte uniquement en Phase 2)
- Encouragement systématique, reformulation positive des erreurs
- Fading : Moins d'aide si l'enfant réussit seul

#### Sécurité (Critique)
- 7 catégories : SEXUEL, DROGUE, ALCOOL, HARCELEMENT, VIOLENCE, AUTOMUTILATION, RADICALISATION
- 3 niveaux : LOW, MEDIUM, HIGH
- Alerte email temps réel obligatoire
- Contexte éducatif = pas d'alerte (ex: biologie reproduction, histoire alcool)
- Faux positif → feedback parent → apprentissage

#### Architecture Technique
```
Frontend (React PWA) → Backend (FastAPI) → NVIDIA NIM (LLM)
                            ↓
                    ┌───────┴───────┐
                    ▼               ▼
              OCR Service      STT Service
              (Tesseract)      (Whisper.cpp)
                    ↓               ▼
              Content Moderation Service
              (Regex + Llama-Guard + LLM Judge)
                    ↓
              Database (SQLite) + Redis Queue
                    ↓
              Alert Service (Email SMTP)
```

#### Variables d'environnement critiques (.env)
```
NVIDIA_API_KEY=           # Clé NVIDIA NIM
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=meta/llama-3.1-70b-instruct  # ou nemotron-3-ultra

DATABASE_URL=sqlite:///./data/app.db
REDIS_URL=redis://redis:6379/0

JWT_SECRET=               # Générer: openssl rand -hex 32
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=            # SendGrid API key
ALERT_FROM_EMAIL=alertes@devoirs-ia.local
ALERT_TO_EMAIL=           # Parent email (configurable par user)

MODERATION_THRESHOLD=0.7  # Seuil Llama-Guard
OCR_LANGUAGE=fra
WHISPER_MODEL=base        # tiny/base/small/medium/large
```

### Current Status
- **Phase** : 1 (Foundation & Infrastructure) - **TERMINÉE + TEST D'INTÉGRATION VALIDÉ**
- **Next** : Phase 2 - Core Pedagogical AI Loop - **EN COURS (Waves 1-4 terminées)**
- **Blockers** : Aucun
- **Sécurité** : 66 findings corrigés (2 critical, 17 high, 32 medium, 15 low)
  - Reset password sécurisé : email lié au token, token à usage unique, plus de recherche dans tous les utilisateurs
- **Tests backend** : 13/13 passent (auth + bootstrap_admin + pédagogique_agent)
- **Audit sécurité backend** : 49 → 29 vulnérabilités restantes (transitives uniquement, non bloquantes)
- **Audit sécurité frontend** : 14 → 4 vulnérabilités (modérées, transitives, non bloquantes)
- **Test d'intégration complet** : ✅ `docker-compose up -d` → admin créé → login → first-login → dashboard
- **Routes sessions/interactions** : ✅ Décommentées (étaient en commentaire, causaient 404)

### Décisions prises Phase 1
- Modèle NVIDIA : `meta/llama-3.1-70b-instruct` (verrouillé dans .env.example)
- Hébergement : VPS Docker Compose (non spécifié encore)
- TTS : Local (Piper/Coqui) ou Web Speech API fallback
- Auth enfant : Pas de mot de passe (code parent / QR / magic link) - Phase 6
- Base de données : SQLite pour MVP, PostgreSQL en prod (Phase 7)

### Décisions prises Phase 2
- Few-shot : Non — approche pédagogique adaptative, principes dans le prompt système
- Hors périmètre : Souple (actualité, cuisine, culture générale acceptés) ; refus seulement contenus dangereux
- Validation : Enfant recopie/photo → LLM valide (jamais réponse directe donnée)
- Mode récitation : Texte uniquement en Phase 2, pour apprendre par cœur (poésie, tables)
- Streaming SSE : Oui (déjà dans ROADMAP task 2.9)
- Architecture : Refactor modulaire `human-readable-code-extended` (Domain/Application/Infrastructure/Presentation)
- Golden-cases : Non disponibles → exercices types génériques dans les tests
- Sécurité reset password : email requis + token lié à l'utilisateur, token à usage unique
- Routes sessions/interactions : décommentées (étaient commentées, causaient 404)

### Artefacts Code Phase 1 (Implémentés et testés)
- `backend/app/models/user.py` - Champ `must_change_password` + migration Alembic
- `backend/app/bootstrap.py` - Logique bootstrap admin idempotente
- `backend/app/main.py` - `bootstrap_admin()` dans `lifespan()`
- `backend/app/api/v1/auth.py` - Endpoint `POST /change-password`
- `backend/app/config.py` - Validation JWT_SECRET (64+), ADMIN_PASSWORD (16+), bootstrap conditionnel
- `backend/tests/test_bootstrap_admin.py` - 4 tests (crée, idempotent, disabled, skipped)
- `backend/tests/test_auth.py` - 2 tests (change-password succès, mauvais mot de passe)
- `frontend/src/pages/auth/FirstLoginPage.tsx` - Écran rotation mot de passe
- `frontend/src/App.tsx` - Route `/first-login` protégée
- `frontend/src/contexts/AuthContext.tsx` - Redirect si `must_change_password`
- `.env.example` - Variables ADMIN_* + NVIDIA_MODEL

### Artefacts Code Phase 2 (Implémentés - Wave 1 terminée)
- `backend/app/domain/pedagogical/types.py` - Enums PedagogicalAction, value objects ChildMessage, PedagogicalResponse, PedagogicalContext
- `backend/app/domain/pedagogical/ports.py` - Interfaces PedagogicalPromptPort, PedagogicalActionAnalyzerPort, PedagogicalSessionStorePort, PedagogicalLLMPort
- `backend/app/application/pedagogical/process_child_message.py` - Use case ProcessChildMessageUseCase (orchestration, fading)
- `backend/app/infrastructure/pedagogical/prompt_builder.py` - Prompt système + few-shot
- `backend/app/infrastructure/pedagogical/nvidia_adapter.py` - Adaptateur NVIDIAClient → PedagogicalLLMPort
- `backend/app/infrastructure/pedagogical/action_analyzer.py` - Détection action pédagogique + is_correct
- `backend/app/infrastructure/pedagogical/session_store.py` - Contexte de session en mémoire
- `backend/app/services/pedagogical_agent.py` - Façade refactorisée (SOLID, DI)
- `backend/app/api/v1/interactions.py` - Mis à jour pour compatibilité constructeur + endpoint streaming SSE (POST /text/stream)
- `backend/app/api/v1/auth.py` - Reset password sécurisé : email lié au token, token à usage unique
- `backend/app/api/v1/__init__.py` - Routes sessions et interactions décommentées (résout 404)
- `backend/tests/test_pedagogical_agent.py` - Tests avec MockLLMPort (7 tests)
- `frontend/src/pages/auth/ResetPasswordPage.tsx` - Email extrait de l'URL et envoyé dans la requête reset

### Next Actions
1. ✅ **Exécuter tests Phase 2** : 13/13 passent (auth + bootstrap + pédagogique)
2. ✅ **Wave 2** (2.9-2.12) : Stratégies de guidage, détection réponse correcte, fading, refus hors périmètre
3. ✅ **Wave 3** (2.13-2.14) : Mode récitation (texte) - déjà dans system prompt + analyseur
4. ✅ **Wave 4** (2.15-2.17) : Endpoint streaming SSE - implémenté (POST /text/stream)
5. 🔄 **Wave 5** (2.18-2.22) : Tests unitaires faits (7 tests) ; test d'intégration SSE en attente
6. **Sécurité** : Reset password corrigé (email + token lié à l'utilisateur)
7. **Phase 3** : Multimodal Input Pipeline (OCR, STT, pipeline unifié)
