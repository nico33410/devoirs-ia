# STRUCTURE.md — Arborescence détaillée du projet Devoirs IA

> Inventaire exhaustif des dossiers et fichiers clés, avec le rôle de chaque répertoire.
> Répertoire racine : `G:\code\devoirs`

---

## 1. Arborescence globale (résumé)

```
devoirs/                              # Racine du projet
├── .env                              # Variables d'environnement (local, non commité)
├── .env.example                      # Modèle de configuration à copier
├── .gitignore
├── docker-compose.yml                # Stack production (db, redis, api, worker, worker-heavy, frontend)
├── docker-compose.override.yml       # Override développement (hot reload)
├── docker-compose.gpu.yml            # Override GPU (NVIDIA pour api + worker-heavy)
├── README.md                         # Documentation utilisateur & architecture résumée
├── .planning/                        # Documentation GSD (PROJECT, STATE, ROADMAP, REQUIREMENTS, SPEC, PLAN)
│   ├── codebase/                     # ← Ce dossier (ARCHITECTURE.md, STRUCTURE.md)
│   ├── research/
│   ├── 1-CONTEXT.md
│   ├── 1-PLAN.md
│   ├── 1-SPEC.md
│   ├── config.json
│   ├── PROJECT.md
│   ├── REQUIREMENTS.md
│   ├── ROADMAP.md
│   └── STATE.md
├── backend/                          # Backend FastAPI (Python 3.11+)
│   ├── alembic/                      # Migrations de base de données
│   ├── app/                          # Code source de l'API
│   ├── data/                         # Données runtime (uploads, DB SQLite en dev)
│   ├── logs/                         # Logs applicatifs
│   ├── tests/                        # Tests pytest (conftest, test_bootstrap_admin)
│   ├── alembic.ini                   # Configuration Alembic
│   ├── pytest.ini                    # Configuration pytest (asyncio_mode=auto)
│   ├── requirements.txt              # Dépendances production
│   └── requirements-dev.txt          # Dépendances développement (tests, lint, type)
├── docker/                           # Dockerfiles et configuration Nginx
│   ├── Dockerfile.api                # Multi-stage API (base, builder, worker-heavy, development, production)
│   ├── Dockerfile.api.dev            # Override dev (étend production avec outils de test)
│   ├── Dockerfile.frontend           # Multi-stage frontend (builder, development, nginx production)
│   ├── Dockerfile.worker-heavy       # Worker Celery queue "heavy" (OCR/STT)
│   ├── init-db/
│   │   └── 01-init-extensions.sql    # Extensions PostgreSQL (uuid-ossp, pg_trgm, btree_gin)
│   └── nginx.conf                    # Reverse proxy Nginx (SPA, /api, /ws, /events)
└── frontend/                         # Frontend React PWA (Vite + TypeScript + Tailwind)
    ├── index.html
    ├── package.json
    ├── postcss.config.js
    ├── tailwind.config.js
    ├── tsconfig.json
    ├── tsconfig.node.json
    └── vite.config.ts                # Alias @/*, proxy /api et /ws, plugin PWA
```

---

## 2. Backend — `backend/`

```
backend/
├── alembic/
│   ├── env.py                        # Configuration environnement Alembic (charge DATABASE_URL depuis settings,
│   │                                 # target_metadata = Base.metadata, migrations online async)
│   └── versions/                     # Fichiers de migration (4 révisions — renommées 0001-0004 le 2026-12-24 ;
│       │                             # les IDs de révision internes conservent les anciennes dates, DB compatibles)
│       ├── 0001_initial_schema.py                   (rév. 20261218_225000)
│       │   (9 ENUM types + 6 tables : users, children, sessions, interactions, alerts, progressions)
│       ├── 0002_add_must_change_password_to_user.py (rév. 20261219_000000)
│       ├── 0003_add_reset_token_to_user.py          (rév. 20261220_143000)
│       └── 0004_add_child_code_to_children.py       (rév. 20261223_000000)
├── app/
│   ├── __init__.py                   # Package backend (vide)
│   ├── main.py                       # Point d'entrée FastAPI : lifespan (init_db, bootstrap_admin, ping Celery),
│   │                                 # middlewares (Correlation, Logging, CORS), exception handler global,
│   │     ├── health                  # GET /health
│   │     ├── root                    # GET /
│   │     └── include_router(api_v1_router, prefix="/api/v1")
│   ├── config.py                     # Settings Pydantic (BaseSettings) chargé depuis .env :
│   │                                 # NVIDIA, DB, Redis/Celery, JWT, Admin bootstrap, SMTP, Modération,
│   │                                 # OCR/STT, Upload, CORS, Pédagogie (system prompt, few-shot, fading)
│   ├── database.py                   # SQLAlchemy 2.0 async : Base (DeclarativeBase), engine, async_session_maker,
│   │                                 # init_db(), close_db(), get_session() (context manager), get_db() (dependency FastAPI)
│   └── bootstrap.py                  # bootstrap_admin() : création idempotente du compte admin au premier démarrage
│                                     # (verrou FOR UPDATE nowait, must_change_password=true, logs hybrides)
│
│   ├── api/                          # Couche API REST
│   │   ├── __init__.py               # Package API (vide)
│   │   └── v1/                       # Routes version 1
│   │       ├── __init__.py           # Routeur v1 agrégateur : auth, children, dashboard (actifs) ;
│   │       │                         # sessions, interactions, alerts (commentés — à décommenter Phase 2/3/4)
│   │       ├── auth.py               # /auth : register, login, refresh, me, change-password,
│   │       │                         # forgot-password, reset-password. Schemas Pydantic,
│   │       │                         # bcrypt hash/verify, création JWT access + refresh,
│   │       │                         # envoi email reset (aiosmtplib), dependency get_current_user
│   │       ├── children.py           # /children : create, list (avec stats), get, update, delete
│   │       ├── sessions.py           # /sessions : create, list (filtres), get, get/full (avec interactions),
│   │       │                         # update, end (génère résumé parent placeholder)
│   │       ├── interactions.py       # /interactions : text (IA pédagogique via PedagogicalAgent),
│   │       │                         # image (501 OCR Phase 3), audio (501 STT Phase 3),
│   │       │                         # list by session. Dépendance get_pedagogical_agent()
│   │       ├── alerts.py             # /alerts : list (filtres), stats (par catégorie/niveau), get,
│   │       │                         # update (status read/resolved/false_positive + resolved_by/at)
│   │       └── dashboard.py          # /dashboard : overview (stats globales), progress/{child_id},
│   │                                 # subject-progress/{child_id} (données statiques MVP)
│
│   ├── models/                       # Couche données (SQLAlchemy ORM, exportés pour Alembic)
│   │   ├── __init__.py               # Exporte User, Child, Session, Interaction, Alert, Progression
│   │   ├── user.py                   # User (parent/admin) : id, email, password_hash, full_name,
│   │   │                         # is_active, is_verified, is_admin, must_change_password,
│   │   │                         # reset_token, reset_token_expires, préférences notifications,
│   │   │                         # created_at, updated_at, last_login_at. Relation children (CASCADE)
│   │   ├── child.py                  # Child : id, parent_id (FK→users CASCADE), first_name, age,
│   │   │                         # school_level (enum CP…terminale), avatar, language,
│   │   │                         # preferred_subjects (JSON), difficulty_preference,
│   │   │                         # enable_recitation, enable_tts, created_at, updated_at, last_active_at.
│   │   │                         # Relations: sessions, alerts, progressions (CASCADE)
│   │   ├── session.py                # Session : id, child_id (FK→children CASCADE), subject (enum),
│   │   │                         # topic, status (active/completed/abandoned/paused),
│   │   │                         # total_interactions, correct_answers, hints_given, recitations_completed,
│   │   │                         # parent_summary, skills_worked (JSON), difficulties_noted (JSON),
│   │   │                         # started_at, ended_at, duration_seconds. Relation interactions (CASCADE)
│   │   ├── interaction.py            # Interaction : id, session_id (FK→sessions CASCADE),
│   │   │                         # type (text/image/audio), source (child/ai/system),
│   │   │                         # input_text, input_ref, output_text, ocr_confidence, stt_confidence,
│   │   │                         # detected_language, subject_detected, pedagogical_action,
│   │   │                         # is_correct, guidance_level, response_time_ms,
│   │   │                         # tokens_input, tokens_output, model_used, meta (JSON), created_at
│   │   ├── alert.py                  # Alert : id, child_id (FK→children CASCADE),
│   │   │                         # session_id (FK→sessions SET NULL), interaction_id (FK→interactions SET NULL),
│   │   │                         # category (sexual/drugs/alcohol/harassment/violence/self_harm/radicalization/other),
│   │   │                         # level (low/medium/high), status (new/read/resolved/false_positive),
│   │   │                         # excerpt, context_before, context_after, detection_method,
│   │   │                         # confidence_score, model_version, email_sent, email_sent_at,
│   │   │                         # push_sent, webhook_sent, resolved_by, resolved_at, resolution_note,
│   │   │                         # created_at, updated_at. Index composites
│   │   └── progression.py            # Progression : id, child_id (FK→children CASCADE), subject,
│   │                                 # notion, mastery_level (not_started/in_progress/acquired/mastered/difficult),
│   │                                 # confidence_score, total_attempts, correct_attempts, hints_needed,
│   │                                 # recitations_done, last_activity_at, last_session_id,
│   │                                 # created_at, updated_at. Contrainte unique (child_id, subject, notion)
│
│   ├── services/                     # Couche logique métier (services externes + agents)
│   │   ├── __init__.py               # Package services (vide)
│   │   ├── nvidia_client.py          # NVIDIAClient : wrapper AsyncOpenAI vers NVIDIA NIM.
│   │   │                         # chat_completion() (stream ou non), moderate_content() (LLM-as-judge JSON).
│   │   │                         # get_nvidia_client() (singleton), nvidia_client (instance globale)
│   │   └── pedagogical_agent.py      # PedagogicalAgent : cœur pédagogique socratique.
│   │                                 # Charge system_prompt.txt + few_shot.yaml.
│   │                                 # process_message() → LLM + analyse heuristique de l'action
│   │                                 # pédagogique (question/hint/validation/recitation/encouragement/
│   │                                 # reformulation/redirect/clarification).
│   │                                 # PEDAGOGICAL_ACTIONS listée, pédagogical_agent (instance globale)
│
│   ├── workers/                      # Couche asynchrone Celery (tâches background)
│   │   ├── __init__.py               # Package workers (vide)
│   │   ├── celery_app.py             # Configuration Celery : broker/result backend = Redis,
│   │                                 # 4 files routées (heavy, moderation, email, default),
│   │                                 # beat_schedule (cleanup-old-uploads quotidien 3h,
│   │                                 # generate-daily-digests quotidien 8h, update-progress-scores 30 min),
│   │                                 # autodiscover_tasks, debug_task
│   │   └── tasks/                    # Tâches Celery (shared_task)
│   │       ├── __init__.py           # Package tasks (vide)
│   │       ├── ocr.py                # process_image_ocr (Tesseract CLI, hash SHA256, nettoyage texte),
│   │       │                         # process_pdf_ocr (stub Phase 3)
│   │       ├── stt.py                # process_audio_stt (ffmpeg WAV 16kHz + Whisper.cpp CLI,
│   │       │                         # estimation confidence heuristique)
│   │       ├── moderation.py         # moderate_content (NVIDIA LLM-as-judge → crée Alert +
│   │       │                         # enqueue send_alert_email), _create_alert() (catégorie par priorité),
│   │       │                         # batch_moderate_history (stub)
│   │       ├── email.py              # send_alert_email (SMTP HTML/texte, marque email_sent),
│   │       │                         # send_daily_digests (stub), send_welcome_email (stub),
│   │       │                         # send_password_reset_email (stub)
│   │       ├── summary.py            # generate_session_summary (NVIDIA LLM résumé parent session terminée),
│   │       │                         # generate_weekly_report (stub)
│   │       ├── progress.py           # update_mastery_scores (calcule NOT_STARTED→MASTERED, toutes les 30 min),
│   │       │                         # update_progression_from_interaction (stub)
│   │       └── maintenance.py        # cleanup_old_uploads (>30 jours), cleanup_abandoned_sessions (>24h),
│   │                                 # vacuum_database (VACUUM/ANALYZE SQLite)
│
│   ├── middleware/                   # Middleware Starlette/FastAPI
│   │   ├── __init__.py               # Package middleware (vide)
│   │   ├── correlation.py            # CorrelationMiddleware : génère/propage X-Correlation-ID (UUID),
│   │                                 # stocke dans request.state, renvoie dans header réponse
│   │   └── logging.py                # LoggingMiddleware : log structuré début/fin de requête
│   │                                 # (méthode, path, status, temps ms, client IP, user agent, correlation_id)
│
│   └── prompts/                      # Prompts système et exemples few-shot
│       ├── system_prompt.txt         # System prompt pédagogique (règles absolues : pas de réponse directe,
│       │                         # questions socratiques, indices progressifs, récitation, validation,
│       │                         # encouragement, fading, refus hors périmètre, exemples d'interactions)
│       └── few_shot.yaml             # 16 exemples few-shot (user/assistant/action) couvrant maths,
│                                 # français, géographie, refus sécurité, encouragement
│
├── data/                             # Données runtime (uploads, DB SQLite en développement)
├── logs/                             # Logs applicatifs (structlog JSON en prod)
├── tests/
│   ├── conftest.py                   # Fixtures pytest : temp_db (SQLite fichier temporaire par test),
│   │                                 # db_session, test_settings, reset_singleton_settings (vide cache lru_cache)
│   └── test_bootstrap_admin.py       # 4 tests : création admin, idempotence, disabled, variables manquantes
├── alembic.ini                       # Configuration Alembic (script_location, timezone Europe/Paris,
│                                     # file_template avec date/heure, niveaux de log)
├── pytest.ini                        # [pytest] asyncio_mode = auto, testpaths = tests
├── requirements.txt                  # Dépendances production (fastapi, sqlalchemy, alembic, celery,
│                                     # redis, httpx, openai, python-jose, passlib, aiosmtplib,
│                                     # structlog, tenacity, pyyaml, prometheus-client, etc.)
└── requirements-dev.txt              # Dépendances dev (pytest, pytest-asyncio, pytest-cov, pytest-mock,
│                                     # ruff, mypy, black, isort, pre-commit, ipython, ipdb)
```

---

## 3. Frontend — `frontend/`

```
frontend/
├── index.html                        # Point d'entrée HTML (div#root, favicon, PWA meta)
├── package.json                      # Dépendances : react 18, react-dom, react-router-dom 6,
│                                     # axios, zustand, react-hook-form, zod, date-fns,
│                                     # lucide-react, clsx, tailwind-merge ; dev: vite, typescript,
│                                     # eslint, tailwindcss, vite-plugin-pwa
├── postcss.config.js                 # Configuration PostCSS (tailwindcss, autoprefixer)
├── tailwind.config.js                # Thème Tailwind (couleurs primary/secondary, polices Inter/Nunito,
│                                     # animations bounce-slow/pulse-slow/wiggle)
├── tsconfig.json                     # TypeScript strict, alias @/* → src/*, noEmit, JSX react-jsx
├── tsconfig.node.json                # Configuration TypeScript pour node/vite
└── vite.config.ts                    # Build Vite : plugin react, VitePWA (manifest, service worker
    │                                 # autoUpdate, icônes 192/512), alias @/*, proxy dev
    │                                 # (/api et /ws vers http://api:8000), port 5173
    │
    └── src/                          # Code source React
        ├── main.tsx                  # Entrée : BrowserRouter > AuthProvider > ChildrenProvider > App,
        │                                 # enregistrement service worker PWA
        ├── App.tsx                   # Routage principal : routes auth (login/register/first-login/
        │                                 # forgot-password/reset-password), routes parent protégées
        │                                 # (<Layout requireAuth={true}> : dashboard/children/alerts/progress/settings),
        │                                 # routes enfant (<Layout childMode={true}> : /child/:childCode,
        │                                 # /child/:childCode/session/:sessionId), fallback *
        ├── index.css                 # Tailwind directives + couches composants personnalisés
        │                                 # (.btn, .input, .card, .badge, etc.) + styles enfant
        │
        ├── pages/                    # Pages routées
        │   ├── auth/                 # Pages d'authentification parent
        │   │   ├── LoginPage.tsx     # Connexion email/mot de passe → redirect first-login si must_change_password
        │   │   ├── RegisterPage.tsx  # Inscription nouveau parent → auto-login
        │   │   ├── FirstLoginPage.tsx# Rotation mot de passe première connexion (admin bootstrap)
        │   │   ├── ForgotPasswordPage.tsx # Demande reset token (email)
        │   │   └── ResetPasswordPage.tsx # Réinitialisation mot de passe avec token
        │   ├── child/                # Interface enfant (mode simplifié, pas de mot de passe)
        │   │   ├── HomePage.tsx      # Écran d'accueil enfant : navigation photo/micro/chat
        │   │   └── SessionPage.tsx   # Session en cours : chat, photo, audio, récitation
        │   └── parent/               # Interface parent (dashboard)
        │       ├── Dashboard.tsx     # Vue d'ensemble : stats sessions, interactions, alertes non lues
        │       ├── ChildrenPage.tsx  # Liste des enfants avec ChildCard, création, modification, suppression
        │       ├── AlertsPage.tsx    # Liste des alertes sécurité, filtres, détail, résolution
        │       ├── ProgressPage.tsx  # Progression enfant par matière/notion
        │       └── SettingsPage.tsx  # Paramètres parent (notifications, seuils, profil)
        │
        ├── components/               # Composants réutilisables
        │   ├── Layout.tsx            # Layout parent (header avec navigation, user menu, alertes badge)
        │   │                         # + Layout enfant (gradué, bottom nav photo/micro/chat)
        │   ├── ProtectedRoute.tsx    # Wrapper routes protégées (requireAuth / childMode)
        │   ├── ChildCard.tsx         # Carte enfant : avatar, stats (sessions, interactions, série),
        │   │                         # menu options (sélectionner/modifier/supprimer)
        │   └── ChildForm.tsx         # Formulaire créer/modifier enfant (prénom, âge)
        │
        ├── contexts/                 # État global React (Context API)
        │   ├── AuthContext.tsx       # AuthProvider : user, isAuthenticated, loading, login/register/logout,
        │   │                         # refreshUser, redirection first-login si must_change_password
        │   └── ChildrenContext.tsx   # ChildrenProvider : liste enfants, enfant sélectionné,
        │                                 # fetchChildren/createChild/updateChild/deleteChild
        │
        ├── hooks/                    # Hooks React personnalisés
        │   ├── useAuthStorage.ts     # localStorage des tokens (access_token/refresh_token),
        │   │                         # get/set/clear, isTokenExpired (décodage JWT payload)
        │   └── usePasswordValidation.ts # Validation mot de passe (zod schema : 8+ car, maj, min, chiffre,
        │                                 # spécial) + indicateur de force (weak/medium/strong)
        │
        ├── services/                 # Client API
        │   └── api.ts                # Axios instance configurée (baseURL /api/v1, timeout 30s),
        │                                 # interceptor request (Bearer token depuis localStorage),
        │                                 # interceptor response (refresh token sur 401, sinon logout),
        │                                 # extractErrorMessage(), modules authApi/childrenApi/sessionsApi/
        │                                 # interactionsApi/alertsApi/dashboardApi
        │
        └── types/                    # Types TypeScript (miroir des modèles backend)
            └── index.ts              # Interfaces User, Child, Session, Interaction, Alert,
            │                         # Progression ; enums SchoolLevel, Subject, SessionStatus,
            │                         # InteractionType, InteractionSource, AlertCategory,
            │                         # AlertLevel, AlertStatus, MasteryLevel ; types de formulaire
            │                         # (LoginForm, RegisterForm, ChildForm, SessionForm),
            │                         # ChildWithStats, DashboardOverviewResponse, PaginatedResponse
```

---

## 4. Rôle des répertoires clés (référence rapide)

| Répertoire | Rôle |
|------------|------|
| `backend/app/api/v1/` | Routes REST version 1. Chaque fichier = un domaine (auth, children, sessions, interactions, alerts, dashboard). Dépendances FastAPI : `get_current_user`, `get_db`, services. |
| `backend/app/models/` | Modèles SQLAlchemy ORM (6 tables). Source de vérité pour le schéma DB, détecté par Alembic via `target_metadata`. |
| `backend/app/services/` | Logique métier et clients externes : `nvidia_client.py` (LLM NVIDIA NIM), `pedagogical_agent.py` (guidage socratique). |
| `backend/app/workers/` | Tâches asynchrones Celery : OCR, STT, modération, emails, résumés, progression, maintenance. Routés par file (heavy/moderation/email/default). |
| `backend/app/middleware/` | Middleware transversaux : correlation ID (traçabilité), logging structuré. |
| `backend/app/prompts/` | Prompts système et few-shot pour l'agent pédagogique (fichiers texte/YAML, chargés au démarrage). |
| `backend/alembic/versions/` | Migrations de base de données versionnées (3 révisions à ce jour). |
| `frontend/src/pages/` | Pages routées (React Router). Sous-dossiers : `auth/`, `child/`, `parent/`. |
| `frontend/src/components/` | Composants UI réutilisables (Layout, ProtectedRoute, ChildCard, ChildForm). |
| `frontend/src/contexts/ | État global : AuthContext (authentification), ChildrenContext (liste/enfant sélectionné). |
| `frontend/src/hooks/` | Logique réutilisable : stockage des tokens, validation de mot de passe. |
| `frontend/src/services/` | Couche d'accès API (axios avec interceptors auth + refresh token). |
| `frontend/src/types/` | Types TypeScript partagés entre frontend et (logiquement) backend. |
| `docker/` | Dockerfiles multi-stage, configuration Nginx, SQL d'initialisation PostgreSQL. |

---

## 5. Fichiers de configuration à la racine

| Fichier | Rôle |
|---------|------|
| `docker-compose.yml` | Stack complète production (6 services, réseau bridge, volumes persistants, healthchecks) |
| `docker-compose.override.yml` | Override développement : hot reload, volumes montés, ports :8000/:5173 |
| `docker-compose.gpu.yml` | Override GPU : réservation NVIDIA pour `api` et `worker-heavy` |
| `.env.example` | Modèle de variables d'environnement (NVIDIA_API_KEY, DB, JWT, SMTP, OCR, STT, etc.) |
| `.env` | Variables d'environnement réelles (local, non versionné) |
| `README.md` | Documentation utilisateur : démarrage, variables, architecture résumée, roadmap, tests |
| `.gitignore` | Fichiers et dossiers exclus du git (venv, node_modules, .env, data, logs, __pycache__, etc.) |

---

## 6. Correspondance couches / fichiers (flux de requête)

```
Couche                      Fichiers sources clés
──────────────────────────────────────────────────────────────────────────────
Frontend (présentation)     frontend/src/App.tsx, pages/, components/,
                            contexts/, services/api.ts, types/index.ts
Reverse proxy               docker/nginx.conf
API (routers)               backend/app/api/v1/{__init__,auth,children,sessions,
                            interactions,alerts,dashboard}.py
Service métier              backend/app/services/{nvidia_client,pedagogical_agent}.py
Modèle (ORM)                backend/app/models/{user,child,session,interaction,
                            alert,progression}.py + database.py
Accès DB                    backend/app/database.py (engine, session, get_db)
Migrations                  backend/alembic/{env.py,versions/*.py}
Workers (Celery)            backend/app/workers/{celery_app,tasks/*.py}
Middleware                  backend/app/middleware/{correlation,logging}.py
Configuration               backend/app/config.py (Settings Pydantic)
Bootstrap                   backend/app/bootstrap.py (admin premier démarrage)
Prompts                     backend/app/prompts/{system_prompt.txt,few_shot.yaml}
Infrastructure              docker-compose.yml, docker/{Dockerfile.*,nginx.conf,
                            init-db/01-init-extensions.sql}
```

---

**Fin de STRUCTURE.md.**  
Nombre de fichiers référencés : ~60 (backend ~45, frontend ~18, docker ~5, racine ~6). Aucun fichier existant n'a été modifié ; seuls `.planning/codebase/ARCHITECTURE.md` et `.planning/codebase/STRUCTURE.md` ont été créés.