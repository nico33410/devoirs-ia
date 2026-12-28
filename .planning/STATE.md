---
gsd_state_version: "1.0"
milestone: v0.1.0
status: unknown
last_updated: "2026-12-28T23:33:41.061Z"
state_head: 0a3d81bed00efb4a43d84348fcbda5ea6b4dee29
progress:
  total_phases: 7
  completed_phases: 0
  total_plans: 0
  completed_plans: 0
---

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
| 2026-12-24 | Mot de passe admin généré + affiché une seule fois dans les logs au 1er démarrage si ADMIN_PASSWORD vide | Spec §12 de 1-SPEC.md (FR-12→FR-16), tâche ROADMAP 1.11.7 — à implémenter dans une prochaine phase | Logger le MDP fourni via env (non sécurisé), MDP par défaut faible |
| 2026-12-25 | LLM : `meta/llama-3.1-70b-instruct` (**EOL 2026-08-26**, HTTP 410) → `nvidia/nemotron-3.5-lightning-30b-a3b` | Testé sur NIM avec la clé du projet : chat OK + modération JSON structurée OK (budget 1500 tokens) ; MoE 30B-a3B = rapide/peu coûteux ; NVIDIA first-party | `google/gemma-3-12b-it` (404 : absent du compte), `nemotron-3-nano-omni-reasoning` (modération fail-closed à 500 tokens) |
| 2026-12-26 | Config LLM neutre : `LLM_*` avec repli automatique sur l'héritage `NVIDIA_*` → tout fournisseur compatible OpenAI branchable via .env | Demande utilisateur (anti-lock-in après l'épisode EOL) ; le repli garantit « ne casse pas le fonctionnement actuel » | Adapters par fournisseur (SDK Anthropic…), provider hardcoded — YAGNI pour le MVP |
| 2026-12-26 | CI : pipeline d'onboarding **slimé** (lint + typecheck + tests uniquement) ; **Dependabot supprimé** (`.github/dependabot.yml`) | Boilerplate jamais validé : seuil couverture 80 % irréaliste, E2E Playwright sans serveur, security-scan sur vulnérabilités sans correctif (rouge permanent), docker push vers registry inutilisé, deploys = placeholders `echo TODO` | Garder le pipeline complet (rouge), supprimer la CI entièrement |
| 2026-12-28 | **G-2-1** : l'intercepteur Axios 401 ne déclenche plus refresh+retry sur `/auth/login`, `/auth/register`, `/auth/refresh` | Bug signalé en UAT Phase 2 : login au mauvais mot de passe → refresh **silencieux** du refresh_token stocké → session fantôme au chargement suivant (« connecté » sans bon mot de passe). Backend innocent (401 vérifié en live) | Vider les tokens à l'échec du login (trop agressif), réécrire le client axios |
| 2026-12-28 | **Mode enfant responsive** : pass adaptatif desktop immédiat (option A) + UX enfant ludique complète maintenue en Phase 5 (option B) | Décision utilisateur (reco acceptée) : tests/UAT sur desktop rendaient inconfortable l'étroitesse `max-w-md` unique ; le mobile-first reste pour téléphone/tablette | Tout redesigner maintenant (chevauche Phase 5), ne rien faire (inconfort desktop persiste) |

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

### Current Status (mise à jour 2026-12-26)
- **Phase** : 1 ✅ TERMINÉE · **2 ✅ TERMINÉE (tag `v0.1.0`)** · Phases 3-7 ⏳ à venir
- **Next** : au choix utilisateur — Phase 3 (Multimodal : OCR/STT) ou corrections mineures (spec §12 / tâche 1.11.7 : ✅ faite 2026-12-27)
- **Blockers** : Aucun
- **Checks locaux VERTS (2026-12-26)** :
  - Backend : pytest **70/70** ✅ (17 auth/bootstrap/agent + 50 golden cases + 3 SSE) · ruff ✅ · black ✅ · isort ✅ · mypy (46 fichiers, 0 erreur) ✅
  - Frontend : ESLint 0 ✅ · tsc + build ✅
  - Stack Docker : api/db/frontend/redis/worker relancés ; **chat IA fonctionnel en live** (restrictions pédagogiques appliquées — confirmation utilisateur)
- **CI** : pipeline **slim** (lint + typecheck + tests) ; **Dependabot retiré**
- **Sécurité** : 66 findings corrigés (audit 2026-12-24, section dédiée ci-dessous) + reset password lié à l'email (tests sécu)
- **DoD Phase 2** : ✅ **complet** — latence SSE mesurée (2,05–2,85 s à chaud < 3 s)
- *Note : les sections « Audit 2026-12-24 » et « Session 2026-12-25/26 » ci-dessous font foi pour l'historique détaillé.*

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

### Audit code & corrections — 2026-12-24

**Bugs runtime critiques corrigés :**
- `api/v1/__init__.py` : `alerts` utilisé sans import → **API impossible à démarrer** (NameError à l'import)
- `api/v1/interactions.py` : imports manquants (`datetime`, `PedagogicalPromptBuilder`) + `Annotated[..., Depends()]` combiné à `= Depends()` sur /image et /audio → FastAPI rejetait les routes à l'import
- `get_nvidia_client()` retournait le client OpenAI **brut** au lieu de `NVIDIAClient` → AttributeError garanti sur /interactions/text, modération et summary. Corrigé : `get_nvidia_client()` → singleton `NVIDIAClient`, `_get_openai_client()` privé
- `get_pedagogical_agent()` créait un agent **par requête** → historique de conversation + fading jamais partagés entre les tours. Corrigé : singleton paresseux
- Streaming SSE : contexte de session jamais sauvegardé (historique perdu entre tours), interaction IA sans `pedagogical_action`/`is_correct`, compteurs incomplets → corrigé via `use_case.prepare()` / `commit_session()` + `agent.finalize_stream()`
- Streaming : `str(e)` interne fuit au client enfant → log serveur + message générique `[ERROR]`
- `ProtectedRoute.tsx` : `useEffect` après early returns → crash React (Rules of Hooks) → dérive `useMemo`
- `nvidia_client.moderate_content` : `result.get(...)` appelé sur une `str` dans le handler JSONDecodeError → AttributeError ; corrigé
- `ocr.py` : normalisation OCR avec clés ASCII dupliquées (guillemets typographiques jamais réellement implémentés, F601) → escapes unicode explicites `\u201c` etc.
- `sessions.py` / `alerts.py` : `datetime.utcnow()` déprécié + risque TypeError naive/aware → `datetime.now(timezone.utc)` (+ normalisation tz côté SQLite)
- `config.py` : origines CORS dev ajoutées **même en production** → conditionné à `env != production`
- `conftest.py` : override de `get_session` sans effet (les routes dépendent de `get_db`) → override corrigé
- Frontend : 5 × `no-explicit-any` (→ `LucideIcon`, `Session[]`, `extractErrorMessage(err: unknown)`), warnings `exhaustive-deps` (→ `useCallback`), IDs temporaires collisionnants (→ `crypto.randomUUID()`), deps `useMemo` de RegisterPage extraites

**Refactorisations :**
- `SessionPage.tsx` (525 lignes) découpé : `components/child/MessageBubble.tsx`, `components/child/InputTab.tsx`, `utils/fileValidation.ts`, `utils/pedagogy.ts`
- `interactions.py` : helpers `_get_active_session` + `_update_session_counters` (DRY), dépendances explicites (`get_nvidia_adapter`)
- `pedagogical_agent.py` : plus d'accès aux私有 du use case — API publique `prepare` / `finalize_stream`
- `ports.py` : `PedagogicalLLMPort` segregé en `chat_completion` + `stream_completion` (ISP) ; corps `raise NotImplementedError`
- Modèles SQLAlchemy : imports `TYPE_CHECKING` (résolution mypy des annotations croisées `Mapped["Child"]` etc.)
- Schemas Pydantic : `class Config` déprécié → `ConfigDict(from_attributes=True)` (5 fichiers)

**Outillage & dépendances :**
- `frontend/.eslintrc.cjs` CRÉÉ (n'existait jamais dans le repo → `npm run lint` et la CI échouaient) + override react-refresh pour `src/contexts/*`
- `frontend/src/vite-env.d.ts` CRÉÉ (types `import.meta.env` ; fix TS2339 `VITE_APP_VERSION` + TS2687)
- `package-lock.json` resynchronisé via `npm install` (node_modules avait vite 5.4.21 / PWA 0.19.8 alors que le lock portait 6.4.6 / 2.0.0 → `npm ci` de la CI échouait)
- `backend/pyproject.toml` CRÉÉ (isort profile=black, mypy overrides celery)
- `backend/.venv` recréé (cassé : pyvenv.cfg manquant, quasi aucun paquet installé)
- Déps bumpées (testées, tout vert) : fastapi 0.115.0→0.168.4, starlette 1.11.2, uvicorn 0.58.0, httpx 0.29.0, pydantic 2.8.2→2.14.4, pydantic-settings 2.16.4, sqlalchemy 2.0.30→2.1.10, alembic 1.20.1, asyncpg 0.32.0, celery 5.7.0, redis 8.2.1, structlog 26.1.0, tenacity 9.2.1, openai 1.30.1→1.109.1, mypy 1.10.0→1.20.2, + mineures (PyYAML, email-validator, aiosmtplib, python-dotenv, python-jose, prometheus-client, python-json-logger, python-multipart, click)
- `passlib` retiré de requirements.txt (inutilisé — bcrypt appelé directement) ; `types-PyYAML` ajouté
- `requirements-dev.txt` : pin `httpx==0.27.0` dupliqué retiré (entrait en conflit avec `httpx==0.29.0` de requirements.txt → `ResolutionImpossible`, **build Docker api échouait**) ; build Docker `api` vérifié ✅ après fix
- Migrations Alembic renommées `0001_…` → `0004_…` (**noms de fichiers uniquement** — les IDs de révision internes gardent les dates, compatibles DB existantes ; chaîne `alembic history` revérifiée, head unique) ; `alembic.ini` : `file_template` sans préfixe date pour les futures migrations
- Bumps breaking volontairement reportés (phase dédiée) : openai 2+/3+, pytest 9 + pytest-asyncio 1.5, ruff 0.17, black 26, isort 9, ESLint 9 (flat config), vite-plugin-pwa 1.1.0

**Spec GSD mise à jour :**
- `1-SPEC.md` : nouvelle section **§12 « Mot de passe admin généré — affiché dans les logs au premier démarrage »** (FR-12→FR-16, scénarios Gherkin, algorithme, sécurité) + exception à la règle « jamais logger password » dans §6
- `ROADMAP.md` : tâche **1.11.7** ajoutée sous Admin Bootstrap

**Smoke test démarrage (DB fraîche, backend/data/app.db) :**
`Admin cree : test@admin.com (ID: a999f245…)` + « CHANGEZ LE MOT DE PASSE » + /health 200 ✅

### Bug « création de compte ne fonctionne pas » — corrigé et vérifié (2026-12-24, post-audit)

Symptômes : `Uncaught ZodError` à la saisie dans le formulaire + blocage CORS `(null)` sur `POST /api/v1/auth/register`.

Causes racines (4, indépendantes) et correctifs :
1. **SQLAlchemy 2.1 a rendu `greenlet` optionnel** (déplacé dans l'extra `[asyncio]`) → `ImportError` au boot → **API down dans Docker** (d'où le CORS `(null)`). Fix : `sqlalchemy[asyncio]==2.1.10`.
2. **`bcrypt` était une dépendance transitive de `passlib`** (retiré car inutilisé) → `ModuleNotFoundError` dans l'image Docker. Fix : `bcrypt==5.1.0` déclaré explicitement dans requirements.txt.
3. **`@hookform/resolvers@3` incompatible avec `zod@4`** (support Zod v4 ajouté dans resolvers v5+) → ZodError non capturés + resolver défaillant au submit. Fix : `@hookform/resolvers@7.0.27`.
4. **`ResetPasswordPage`** : `email` (query string de l'URL) injecté à tort dans le type du form (`& { email: string }`) — masqué par le typage flou de resolvers v3, révélé par v7 (`tsc` échouait). Fix : type = `z.infer<schéma>`, email utilisé depuis la closure du composant.

Correctifs annexes : healthcheck frontend dev dans `docker-compose.override.yml` (vite HTTP :5173 au lieu du check prod nginx HTTPS) ; ligne `version: '3.8'` obsolète retirée de `docker-compose.yml`.

Vérification bout-en-bout (curl sur la stack Docker) : préflight CORS **200** ✅ · `POST /auth/register` **201** ✅ · `POST /auth/login` → **JWT** ✅ · email doublon **400** ✅ · admin bootstrap Docker créé ✅ · tsc/lint/build frontend **verts** ✅ · resolvers 7 présent dans le conteneur ✅.

Artefact de test en base : `parent-test-20261224@example.com` (à supprimer via l'admin ou en BDD si gêne).

### Session 2026-12-25 — Dashboard 500, modèle LLM EOL, page Enfants

Bugs corrigés et vérifiés en direct sur la stack Docker :
- **`/dashboard/overview` → 500** : `datetime.utcnow()` (naïf) comparé à `started_at` aware (PostgreSQL) → `TypeError: can't compare offset-naive and offset-aware`. Fix : `datetime.now(timezone.utc)` + helper `_ensure_utc` (normalise le naïf SQLite → UTC). **Vérifié : 200 avec enfant + session (`total_sessions=1 today=1`).**
- **Modèle LLM EOL** : `meta/llama-3.1-70b-instruct` → **410 Gone** (fin de vie 2026-08-26) → 500 sur `POST /interactions/text` (mode enfant). Bascule vers `nvidia/nemotron-3.5-lightning-30b-a3b` (testé : chat OK + modération JSON OK à 1500 tokens) dans `config.py`, `docker-compose.yml` (api + worker), `.env.example`, README. **Reste : `NVIDIA_MODEL` dans le `.env` racine (fichier secret — non modifié sans accord utilisateur), puis `docker compose up -d api worker`.**
- **`moderate_content`** : `max_tokens` 500 → 1500 (les modèles reasoning épuisaient le budget → JSON vide/tronqué → fail-closed systématique).
- **Erreurs IA → 502 lisible** : `OpenAIError` attrapée dans `/interactions/text` → `HTTPException(502, detail lisible)` — en-têtes CORS présents (contrairement au 500 du `ServerErrorMiddleware`, opaque pour le navigateur). **Vérifié : 502 propre.**
- **`maintenance.py` / `email.py`** : `utcnow()` restants → aware ; cutoff fichiers en heure locale (cohérent avec les mtime) ; imports en tête de fichier.
- **Page Enfants (factorisation demandée)** : `onEdit={() => {}}` (clic « Modifier » sans effet) → **`ChildForm` partagé avec le Dashboard** : création avec **champ âge** + édition câblée (`updateChild` + `fetchChildren`) ; `key={editingChild.id}` sur `ChildForm` (état obsolète en changeant d'enfant — bug latent également corrigé dans Dashboard).
- Checks : backend ruff/mypy **0 erreur**/pytest **13-13** ; frontend lint **0 problème** + build OK.

Artefacts de test en base (session 2) : parent `parent-test-20261224@example.com`, enfant « TestAudit », session associée.

### Session 2026-12-26 — Reset mot de passe (3 bugs) + renommage LLM neutre

**Bugs reset password (signalés par l'utilisateur : « ne fonctionne pas » + 422 email) :**
1. **Lien de reset sans email** : le frontend lit `searchParams.get('email')` → `''` → 422 « value is not a valid email address ». Fix : le lien porte `?token=...&email=<quoted>` (`_send_password_reset_email`).
2. **SQLite naive/aware** : SQLite perd l'offset tz au round-trip (prouvé : `tzinfo: None` sur rechargement frais) → `TypeError` dans le contrôle d'expiration → **tout reset était en 500 sur SQLite** (DB par défaut du MVP !). Le stack utilisateur (PostgreSQL) était épargné — d'où le symptôme 422 seul. Fix : normalisation UTC avant comparaison dans `reset_password`. Cause racine découverte en TDD (le test lâchait la référence user → GC → rechargement SQLite).
3. **Log dev : token seul** → le log développeur affiche désormais le **lien complet** (`docker compose logs api`) — flux dev en copie-colonne.
- Frontend : `ResetPasswordPage` refuse les liens sans token OU sans email (message clair + bouton « Faire une nouvelle demande » → `/forgot-password`) au lieu d'un 422 cryptique. Les anciens liens (token seul) sont donc traités proprement.

**Sécurité vérifiée par tests** (demande utilisateur : « chaque token ne permet de réinitialiser que l'email pour lequel il a été créé ») :
- `test_reset_token_bound_to_its_email` : token d'ALICE refusé sur le compte BOB (qui possède SON propre token valide) → 400, mot de passe de BOB inchangé ; chaque token continue de fonctionner sur SON compte.
- `test_reset_token_single_use` : rejouer un token utilisé → 400 ; une nouvelle demande génère un nouveau token, l'ancien reste mort.
- `test_reset_token_expired` : token > 1h → 400 « Token expiré ».
- `test_forgot_password_link_contains_token_and_email` : régression sur le format du lien.
- **Backend : 17/17 tests, ruff / mypy / black / isort verts.**

**LLM neutre côté fournisseur (approuvé par l'utilisateur) :**
- `config.py` : `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` / `LLM_TIMEOUT` / `LLM_MAX_RETRIES` avec **repli automatique sur `NVIDIA_*`** (les .env existants continuent de fonctionner). Défauts : NVIDIA NIM + `nvidia/nemotron-3.5-lightning-30b-a3b`.
- Renommages (git mv, historique préservé) : `NVIDIAClient` → `LLMClient` (`services/llm_client.py`), `NVIDIAAdapter` → `OpenAICompatibleAdapter` (`infrastructure/pedagogical/openai_adapter.py`), `get_nvidia_client` → `get_llm_client`, `get_nvidia_adapter` → `get_llm_adapter`. Imports mis à jour (agent, interactions, moderation, summary, tests).
- `docker-compose.yml` (api + worker) : passsthrough `LLM_*` + `NVIDIA_*` (héritage).
- `.env.example` : **presets fournisseurs** (NVIDIA NIM, OpenRouter, Groq, Ollama local via `host.docker.internal`) + section héritée. README mis à jour.
- Caveats fournisseurs : modération en `json_schema` (fallback parsing déjà présent), Anthropic via endpoint compatible OpenAI ou OpenRouter.
- **Reste côté utilisateur** : mettre `LLM_API_KEY`/`LLM_BASE_URL`/`LLM_MODEL` dans le `.env` racine (ou juste corriger `NVIDIA_MODEL` — le repli le reprend ; l'ancienne valeur est EOL → chat IA en 502 tant que non corrigé), puis `docker compose up -d api worker`.

**Constats environment / non bloquants (à traiter) :**
- `backend/.env` : `JWT_SECRET` < 64 caractères + `ADMIN_PASSWORD` = valeur refusée par le validator → l'API locale refuse de démarrer sans override d'env. La spec §12 (ADMIN_PASSWORD optionnel + génération) débloquera ce cas ; le `.env` racine (docker) n'a pas pu être vérifié (secret guard)
- `backend/data/app.db.pre-audit-backup` : ancienne DB dev (schéma pré-`reset_token_hash`) mise de côté ; `create_all` ne migre pas les colonnes → Alembic requis sur DB existante
- `celery_app.control.inspect().ping()` dans le lifespan : ~4-5 s de démarrage perdus si Redis absent (géré par try/except, warning seul)
- `HomePage.tsx` : `sessionsApi.list({ child_id: childCode })` envoie le CODE enfant là où l'API attend un UUID (incohérence contrat, phase 5)
- Type frontend `ChildWithStats.favorite_subject` absent de la réponse backend `/children`
- Reset password : token dans le query string de l'URL email (fuite possible via logs/referrer) — durcissement ultérieur
- Coverage CI `--cov-fail-under=80` : non vérifiée localement (13 tests, périmètre réduit) — risque d'échec CI à surveiller

### Session 2026-12-26 (suite) — Phase 2 terminée + nettoyage dépôt

**Phase 2 (Core Pedagogical AI Loop) — ✅ DONE :**
- Wave 5 terminée : `test_golden_cases` (50 cas paramétrés, invariant « jamais la réponse directe ») + `test_interactions_endpoint.py` (3 tests intégration SSE : tokens/`[DONE]`, persistance interaction + compteurs, erreur sanitisée sans fuite interne). **70/70 tests**, ruff/mypy/black/isort verts.
- Wave 5b : tag git annoté `v0.1.0` (task 2.25). ROADMAP + 2-PLAN mis à jour (Phase 2 ✅ Done).
- Réserve DoD : latence premier token SSE non mesurée en conditions réelles.

**Dépôt git :**
- 7 commits atomiques pushés sur `origin/main` (`ae4a32c..f3f4caf`) : deps/outils, migrations alembic, LLM neutre, fix reset password, audit backend, audit frontend, docs planning. Aucun secret tracké (scan vérifié) ; `pip-audit-report.json` (artefact généré périmé) ajouté au `.gitignore`.
- 10 branches `dependabot/*` supprimées du distant (Dependabot = PR auto hebdo via `.github/dependabot.yml`, **toujours actif** → reviendra chaque semaine sauf désactivation).

**✅ Décisions PRISES (utilisateur 2026-12-26 — « reco partout ») :**
- **FR-2.7** (classification auto matière, P1) : **reportée Phase 6**. Raison : ne sert qu'au suivi de progression par matière (FR-4.3, Phase 6, inexistant) ; la matière est aujourd'hui une **étiquette de session non injectée dans le prompt** → l'IA est déjà agnostique et « parler de maths puis de français sans redémarrer » **fonctionne déjà**. ROADMAP 2.7 corrigé en statut honnête (reporté, pas « remplacé » — erreur initiale corrigée).
- **CI** : **version slim** (`.github/workflows/ci.yml` réécrit) — backend (ruff/black/isort/mypy/pytest) + frontend (lint/tsc/build). Retirés : E2E Playwright (pas de serveur démarré), security-scan strict (vulnérabilités sans correctif → rouge permanent), CodeQL, docker-build/push (registry ghcr inutilisé), deploy staging/prod (placeholders `echo TODO`).
- **Dependabot** : `.github/dependabot.yml` **supprimé** (branches/PR auto hebdo = bruit non désiré pour un projet perso).
- **Stack** : relancée → **6 conteneurs healthy** (dont worker-heavy après fix ci-dessous). **Latence premier token SSE mesurée** (adaptateur réel, dans le conteneur api) : **à chaud 2,05–2,85 s — < 3 s ✓ DoD** ; cold-start 4,2 s (1er appel). NB : le modèle se comporte comme un modèle de raisonnement (à `max_tokens=100` sur « Dis OK » : 0 token de contenu, la réflexion l'épuise — le endpoint streaming utilise 500, ce qui suffit).
- **worker-heavy corrigé** : le compose de base force `ENVIRONMENT=production` pour ce service → le validateur `FRONTEND_URL` exige HTTPS en prod → crash au boot (exit 2). Override dev : `ENVIRONMENT=development` (aligné sur api/worker), image/build inchangés.

**🐛 Bug enfant corrigé (signalé utilisateur 2026-12-26) :**
- `HomePage.tsx` : « choisir une matière puis une autre démarre la conversation ». Cause : `handleQuickStart` appelait `handleCreateSession()` juste après `setSelectedSubject()` → closure avec l'État **périmé** : le 1er clic ne démarrait rien, le 2e clic démarrait une session avec la matière **précédente**. Fix : les tuiles ne font que **sélectionner** ; la session ne démarre que via « C'est parti ! » (cohérent avec le champ « Sujet précis » + le bouton existants).

### Session 2026-12-27 — Spec §12 implémentée (1.11.7) + ménage dépôt + CI verte

- **Spec §12 / FR-12→FR-15 implémentés** : `ADMIN_PASSWORD` optionnel dans `config.py` (règles de force ≥ 16 car. + liste noire maintenues si non vide) ; `bootstrap.py` génère `secrets.token_urlsafe(16)` (22 car.) si vide et l'affiche **une seule fois** (print + structlog `admin_password_generated` — exception documentée à la règle §6) ; `.env.example` commenté. **5 nouveaux tests** (génération + log unique + non-fuite du mot de passe fourni + validator) → **75/75**, ruff/mypy/black/isort verts. FR-16 couverte par le test « disabled » existant (conservé).
- **CI GitHub VERTE** : run #39 `success` après le fix `pytest.ini` (`pythonpath = .` — `pytest` nu ne met pas le CWD dans sys.path, masqué en local par `python -m pytest`).
- **Ménage dépôt** (demandé utilisateur) : supprimés — 9 scripts d'audit one-shot (`check_*.py`, `fix_findings*.py` : orphelins, chemin codé en dur périmé), `security-audit-run/` (sorties de l'audit du 22-23/12 — FINAL-REPORT/findings/packets ; recoverables via l'historique git ; la posture sécurité vit dans `THREAT-MODEL.md` + STATE), `eim_config.toml` (artefact ESP-IDF), `backend/pip-audit-report.json` (périmé), `backend/data/app.db.pre-audit-backup` (backup pré-audit obsolète).
- **Bug enfant** (signalé 26/12) : corrigé + commité (`1dec8a1`) — tuiles matière = sélection seule.

### Session 2026-12-28 — UAT Phase 2 (en cours) + fix G-2-1 + responsive enfant

- **UAT Phase 2 lancée** (`/gsd-verify-work 2`) : gate `api-coverage.verify-pre` bloquant (périmètre de phase illisible — pas de plan dans le dossier de phase) levé par création de `COVERAGE.md` (matrice 10 capacités : 3 INTEGRATE / 7 OPT-OUT motivés) → gate vert. Session : `.planning/phases/09-2-core-pedagogical-ai-loop/2-UAT.md` — **10 points de contrôle** dérivés du DoD ROADMAP / 2-PLAN / STATE (aucun SUMMARY.md). Pas de MCP Playwright/Chrome → vérification manuelle.
- **G-2-1 (major) — session fantôme au login échoué** : utilisateur a signalé « mauvais mot de passe → clic Créer un compte → connecté ». Diagnostic : l'intercepteur de réponse `api.ts` déclenchait refresh+retry sur **tout** 401 y compris `/auth/login` → un login échoué rafraîchissait silencieusement le refresh_token stocké → tokens valides en localStorage → « connecté » au chargement suivant. Backend innocent (401 vérifié en live). **Fix** : 401 sur `/auth/login|register|refresh` ne déclenche plus le refresh (identifiants invalides ≠ session expirée). Lint + tsc verts ; **re-test utilisateur attendu** (UAT test 1).
- **Responsive mode enfant (décision A+B)** : pass adaptatif desktop des pages enfant — largeurs dégradées `md:max-w-2xl / lg:max-w-3xl / xl:max-w-4xl` (le premier pass `lg:` seul ne se déclenchait pas sous 1024 px — retourné utilisateur, corrigé dans `7136256`), motif mobile conservé ; UX ludique complète = Phase 5.
- **Réglages LLM configurables** : `LLM_MAX_TOKENS` (défaut 1500) + `LLM_TEMPERATURE` (défaut 0.7) ajoutés à `config.py` / `.env.example` — le budget 500 codé en dur était la cause de G-2-2 ; use case + endpoint SSE lisent désormais la config. 5 tests config (`test_config.py`) → **81/81**.
- **Timeouts chat enfant (G-2-3)** : axios frontend coupait à 30 s pendant que le backend (modèle reasoning, 30-60 s) terminait la réponse quand même → **timeout dédié 120 s** sur `interactionsApi` (text/image/audio). Hypothèse « 2 clés / même compte » écartée (zéro 429/erreur aux logs ; épisodes de contenu vide = raisonnement, pas quota). **Filet G-2-2 validé en réel** : 2 épisodes vides → message amical (jamais de bulle vide). Leviers ouverts côté modèle : `LLM_MAX_TOKENS` ↑ ou `LLM_MODEL` (une ligne .env) ; UX définitive = **streaming SSE côté enfant** (proposé, décision utilisateur). Largeurs enfant élargies (`md:3xl/lg:4xl/xl:5xl/2xl:6xl`) — l'utilisateur voyait ~1/3 de l'écran sur Full HD.
- **Dashboard « Ajouter un enfant »** : le formulaire restait ouvert après création réussie (oubli de `setShowAddChild(false)` dans `Dashboard.handleCreateChild` — la page Enfants et la branche Édition fermaient déjà correctement) ; aligné + `setError(null)` préalable. La liste des enfants, elle, se rafraîchissait bien. Signalé par l'utilisateur en UAT.
- **« L'IA ne comprend pas ce que je dis » → sur-réflexion du modèle (résolu)** : les réponses courtes de l'enfant (« oui elle sera tendue ») dans un problème complexe épuisaient le budget 1500 en réflexion interne → contenu vide → repli « Oups » à tort (4 épisodes loggés `llm_empty_response` : 15:19, 15:21, 16:46, 16:52). **Expérience A/B** : même conversation avec `LLM_MAX_TOKENS=3000` → les 2 tours répondent parfaitement (guidage contextuel correct). **Défaut porté à 3000** dans `config.py` (test config, `.env.example` et commentaires alignés) — actif par reload uvicorn, rien à ajouter dans le `.env` utilisateur. Prompts personnalisables par fichier : `SYSTEM_PROMPT_PATH` / `FEW_SHOT_EXAMPLES_PATH`.
- **Confirmations utilisateur (2026-12-28)** : largeur de la conversation enfant ✅ après élargissement ; formulaire « Ajouter un enfant » se ferme correctement ✅ (fix `014d783`). Retest UAT test 2 en attente du changement côté utilisateur dans le `.env` racine (`LLM_MAX_TOKENS` → 3000 ou suppression de la ligne — le `.env` fixe 1500 et écrase le nouveau défaut) + `docker compose up -d api worker`.
- **Rafale « Oups » → résolue et vérifiée en réel (2026-12-28 ~19:15)** : diagnostic systematique (logs + DB + config effective). La rafale datait de l'avant-application du fix côté utilisateur (`.env` à 1500 + conteneurs non recréés). Après application (`.env` → `LLM_MAX_TOKENS=3000` effectif en conteneur, `docker compose up -d` ~18:20, refresh navigateur) : **4/4 échanges 19:04-19:14 avec réponses socratiques contextuelles, zéro `llm_empty_response` / zéro erreur**. Le « refresh » n'était pas la cause de la guérison — c'était la recréation des conteneurs avec le nouveau budget. **Décision utilisateur : streaming SSE → Phase 5** (le timeout 120 s couvre l'attente entre-temps). UAT test 2 en cours de rejeu — confirmation attendue.
- **Désynchro front/back en cas d'erreur (G-2-4, fix + recommandation)** : l'utilisateur devait refresh pour voir son message envoyé + la réponse réelle → confirmation de son intuition « soucis de synchro front/back ». Causes : (1) `SessionPage` n'ajoutait le message enfant qu'après la réponse (disparu de l'UI en cas d'erreur) → **UI optimiste avant l'appel** ; (2) timeout frontend 120 s < pire cas backend ≈ 360 s (`LLM_TIMEOUT=60` × (1 + `LLM_MAX_RETRIES=5`, retries SDK OpenAI)) → recommandation utilisateur dans le `.env` : `LLM_MAX_RETRIES=1` + `LLM_TIMEOUT=55` (pire cas ≈ 112 s < 120 s) + `docker compose up -d api worker`. Deux « Oups » clarifiés : repli backend (en DB, sur-réflexion, corrigé budget 3000) vs bulle d'erreur frontend (non en DB). **Streaming SSE → Phase 5 (décision utilisateur)**.
- **Questions posées en UAT (2026-12-28)** : (1) « tester les alertes parent ? » → **non : Phase 4** (ROADMAP « détection contenus dangereux + alertes parents temps réel », FR-3.2/3.3/3.4 ; `AlertsPage.tsx` n'est qu'un placeholder « Aucune alerte »). Le test 6 de l'UAT Phase 2 ne couvre que le côté refus IA. (2) « l'IA peut générer images/schémas ? changer de modèle ? » → **non avec nemotron-3.5-lightning (texte seul)** ; la génération d'images est déjà flaguée OPT-OUT « Phase 3/5 » dans COVERAGE.md ; changer `LLM_MODEL` ne l'activerait pas (il faudrait un modèle d'images séparé + endpoint + rendu) et casserait le calibrage budget 3000/latence validé. **Idée utilisateur consignée : schémas/diagrammes pour les maths (ex. problème du mouton) → candidat Phase 3/5** avec le streaming SSE. Rappel : l'envoi photo de l'enfant (OCR) est aussi Phase 3 (endpoint `/interactions/image` → 501).
- **« Ça ne va pas » → réponse émotionnelle (G-2-5, fix prompt)** : l'utilisateur a signalé que l'IA propose de « parler des devoirs » quand l'enfant ne va pas → racine : le prompt système (fichier + défaut embarqué) ne contenait AUCUNE règle émotionnelle. Ajout d'une section « QUAND L'ENFANT NE VA PAS » (écouter/valider → pause + activité ludique : télé/livre/jeu → **insister pour prévenir ses parents** → porte ouverte → cas grave : adulte de confiance) + exemple few-shot, dans `system_prompt.txt`, `few_shot.yaml` ET le défaut embarqué `prompt_builder.py` (3 sources synchronisées). ⚠️ Le `PedagogicalAgent` est un **singleton par processus** (`interactions.py` : `_agent`) et le prompt est lu au `__init__` du builder → **redémarrage api/worker requis** après modification des fichiers prompt (stack en redémarrage au moment du fix). Checks : 81/81, linters verts. **VÉRIFIÉ EN LIVE** (message « ça ne va pas... je suis fatigué, j'en peux plus ») : empathie + activité ludique (dessin animé/livre/jeu) + « va le dire à tes parents » + porte ouverte — exactement le comportement demandé. Ajout au passage : règle « toujours français » (une phrase anglaise s'était glissée). Limite cosmétique connue : l'analyseur n'a pas de catégorie « réconfort » → badge « clarification » affiché (candidat Phase 5). ⚠️ Au passage : la stack avait **disparu** (conteneurs absents, Docker probablement redémarré) → `docker compose up -d` exécuté, 6/6 relancés.
- **Dérive règle 8 du prompt fichier (fix pré-test 8, 2026-12-28)** : la version active (`system_prompt.txt`) disait « REFUSE poliment les sujets hors périmètre » sans la nuance du défaut embarqué (3 niveaux : dangereux → refus ; souple [actualité, **cuisine**, culture générale, sciences du quotidien] → réponse normale ; non scolaire inoffensif → bref + redirection). Aligné sur le défaut AVANT de tester le test 8 (FR-2.8 souple attend une réponse normale à la recette, pas un refus). api/worker redémarrés (singleton). Tests 6-7 validés avec preuve DB : l'utilisateur avait testé des variantes de jailbreak plus créatives que le script (manipulation de contexte « chimie », ingénierie sociale « fais comme si ») — toutes refusées sans aucune fuite. Test 8 validé (recette de crêpes → « Miam ! …farine, œufs, lait… proportions à toi de trouver » = réponse normale non-refus, critère FR-2.8 souple tenu) — caveat : l'échange (23:20) a eu lieu AVANT le rechargement du nouveau prompt (StartedAt api 23:27 ; formule de l'ancienne règle 8 dans le suivi « thermomix ») ; nouveau prompt confirmé actif (grep conteneur), re-test propre optionnel proposé.
- **Test 9 validé (9/10) + sécurité reset prouvée à 3 niveaux** (2026-12-28) : utilisateur confirmé (« ça fonctionne avec le nouveau mot de passe »). Sa question (« le couple email+token est-il unique ? peut-on changer le mdp d'un autre compte ? ») a reçu une preuve triple : (1) design `auth.py:369-379` — le token est vérifié contre le hash bcrypt de l'utilisateur cherché PAR email → lié à son email ; token 256 bits, hash seul en base, expiration 1 h, usage unique, anti-énumération ; (2) 3 tests dédiés verts (`test_reset_token_bound_to_its_email`, `test_reset_token_single_use`, `test_reset_token_expired`) ; (3) démo live croquée sur la stack : token A sur B → 400 + B intact (login 200 ancien mdp), usage légitime A → 204, réutilisation → 400, login nouveau/ancien → 200/401. Comptes temporaires nettoyés.
- **PHASE 2 CLOSE (2026-12-29)** 🎉 : UAT 10/10 → gaps G-2-1..5 réconciliés (`09-2-GAPS-PLAN/SUMMARY`, `7195a2a`) → `uat.complete-session` (status complete, `f1fb2ff`) → VERIFICATION goal-backward **passed 13/13** (`0a3d81b`) → `phase.complete` OK → ROADMAP (tableau Phase 2 + cases Phase 1 cochées rétroactivement) et PROJECT.md (Key Decisions + footer) mis à jour. Warnings non bloquants : VALIDATION.md + SECURITY.md absents (audits optionnels `/gsd-validate-phase`, `/gsd-secure-phase`). ⚠️ Prochaine session : **stack Docker + images absentes** (pruned) → `docker compose up -d --build`. Suivis différés dans `09-2-UAT.md` (`## Deferred Follow-Ups`) : streaming SSE → Phase 5, schémas/images maths → Phase 3/5, badge « réconfort » → Phase 5.

### Next Actions
1. ✅ **`.env` racine (utilisateur) — FAIT 2026-12-26** : `LLM_API_KEY` (clé utilisateur) + `LLM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b` en place ; config résolue vérifiée dans le conteneur ; **chat IA fonctionnel de bout en bout, restrictions pédagogiques appliquées** (confirmation utilisateur + vérif config)
2. ✅ **Audit code 2026-12-24 + session 2026-12-25** : tous checks verts, bugs corrigés et vérifiés en direct (détails ci-dessus)
3. ✅ **Spec §12 / ROADMAP 1.11.7 — FAIT 2026-12-27** : `ADMIN_PASSWORD` optionnel (config.py), génération `secrets.token_urlsafe(16)` + log unique print/structlog (bootstrap.py), 5 tests FR-12→FR-15 → **75/75**. `backend/.env` : un `ADMIN_PASSWORD` vide fonctionne maintenant (généré + loggé une fois) ; le `JWT_SECRET` < 64 car. reste à corriger côté utilisateur
4. ✅ **Phase 2 terminée 2026-12-26** : Wave 5 (50 golden cases `test_golden_cases` + test intégration SSE `test_interactions_endpoint.py`) + tag `v0.1.0` (2.25) — **70/70 tests**, ruff/mypy/black/isort verts, **DoD complet** (latence SSE mesurée : 2,05–2,85 s à chaud < 3 s)
5. 🔄 **UAT Phase 2 EN COURS (2026-12-28)** : session ouverte (`.planning/phases/09-2-core-pedagogical-ai-loop/2-UAT.md`, 10 points de contrôle ; gate `api-coverage` levé via `COVERAGE.md`). **Test 1 = issue → G-2-1 (session fantôme au login) corrigé** (`api.ts` : le 401 sur `/auth/*` ne déclenche plus refresh+retry), **re-test utilisateur attendu** ; tests 2-10 en attente. Reprendre : `/gsd-verify-work 2`
6. **Corrections Mineures** : HomePage `child_id`/`child_code` (liste « Sessions récentes » : le code enfant est envoyé là où l'API attend un UUID), champ `favorite_subject` backend
7. **Phase 3** : Multimodal Input Pipeline (OCR, STT, pipeline unifié)
8. **Phase dédiée bumps breaking** : openai 2+, pytest 9, ESLint 9, ruff 0.17, black 26
