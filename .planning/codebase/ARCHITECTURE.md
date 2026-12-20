# ARCHITECTURE.md — Devoirs IA

> Documentation d'architecture globale du projet **Devoirs IA** (Assistant Pédagogique Intelligent).
> Générée dans le cadre du flux `gsd-map-codebase` par l'agent "arch".
> Source de référence : `G:\code\devoirs`

---

## 1. Vue d'ensemble

**Devoirs IA** est une application éducative pour enfants (6–15 ans) qui guide la résolution de devoirs sans jamais donner la réponse directe (pédagogie socratique), avec multimodalité (photo OCR, audio STT, texte), détection de contenus dangereux et alertes parentales en temps réel. Déploiement monoclic via Docker Compose.

### Stack technique (décisions du STATE.md et PROJECT.md)

| Couche | Technologie | Rôle |
|--------|-------------|------|
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS | PWA mobile-first, pages parent & enfant |
| Backend | Python 3.11 + FastAPI (async) | API REST, logique métier, orchestration |
| LLM Provider | NVIDIA NIM (OpenAI-compatible client) | Nemotron / Llama pour guidance pédagogique et modération |
| Base de données | PostgreSQL (prod) / SQLite (dev MVP) via SQLAlchemy 2.0 async | Persistance : users, children, sessions, interactions, alerts, progressions |
| Queue / Cache | Redis + Celery | Tâches asynchrones (OCR, STT, emails, modération, résumés) |
| OCR | Tesseract (local, CLI) | Extraction texte des photos de devoirs |
| STT | Whisper.cpp (local) | Transcription audio enfant |
| Auth | JWT (HS256) + bcrypt | Sessions parent, refresh tokens, reset password |
| Migrations | Alembic | Versioning schéma SQL |
| Logs | structlog (JSON en prod) | Logs structurés avec correlation ID |
| Reverse proxy | Nginx | SPA statique + proxy API / WebSocket / SSE |
| Déploiement | Docker Compose (multi-stage) | api, worker, worker-heavy, frontend, db, redis |

---

## 2. Pattern architectural

L'application suit une **architecture en couches (layered)** avec une séparation nette entre présentation (frontend), API, service métier, accès données et workers asynchrones. Elle présente des caractéristiques d'**hexagonale légère** : les ports externes (NVIDIA NIM, Tesseract, Whisper, SMTP, Redis) sont injectés via configuration et abstraits derrière des services métier ; la couche DB est isolée derrière SQLAlchemy + dependency `get_db()`.

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT (React PWA)                      │
│  Pages: Login, Dashboard, Children, Alerts, Progress, Settings  │
│  Pages enfant: Home, Session (chat/photo/audio)                 │
│  État global: AuthContext, ChildrenContext                      │
│  Client API: axios + interceptor refresh token                  │
└──────────────┬──────────────────────────────────────────────────┘
               │ HTTPS / HTTP (REST)
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REVERSE PROXY (Nginx)                        │
│  SPA static files, /api → api:8000, /ws → WebSocket, /events → SSE │
└──────────────┬──────────────────────────────────────────────────┘
               │ HTTP
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI)                            │
│  main.py : lifespan, CORS, middleware, global exception handler │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐   │
│  │ API layer    │  │ Service layer│  │ Model layer        │   │
│  │ (routers v1) │  │ (nvidia,     │  │ (SQLAlchemy async) │   │
│  │ auth,        │  │ pedagogical  │  │ User, Child,       │   │
│  │ children,    │  │ agent, etc.) │  │ Session,           │   │
│  │ sessions,    │  │              │  │ Interaction, Alert │   │
│  │ interactions,│  │              │  │ Progression        │   │
│  │ alerts,      │  │              │  │                    │   │
│  │ dashboard    │  │              │  │                    │   │
│  └──────────────┘  └──────────────┘  └────────────────────┘   │
│                                                                 │
│  Middleware: CorrelationMiddleware, LoggingMiddleware, CORS     │
│  Config: Pydantic Settings (.env)                               │
│  DB dependency: get_session() / get_db()                        │
└──────────────┬──────────────────────────────────────────────────┘
               │ SQL / Redis
               ▼
┌─────────────────────────────────────────────────────────────────┐
│              INFRASTRUCTURE EXTERNE                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ PostgreSQL│  │   Redis  │  │ Celery   │  │ NVIDIA NIM   │  │
│  │ (DB +   │  │ (broker/ │  │ (workers │  │ (LLM complet │  │
│  │  migrations)│  │  result) │  │  OCR/STT/│  │  modération)│  │
│  └──────────┘  └──────────┘  │ email/   │  └──────────────┘  │
│                              │ summary/ │                    │
│  ┌──────────┐  ┌──────────┐  │ progress │  ┌──────────┐   │
│  │  Tesseract│ │ Whisper.cpp│  └────────┘  │  SMTP    │   │
│  │   (OCR)  │ │   (STT)  │                 │ (alertes)│   │
│  └──────────┘  └──────────┘                 └──────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Flux de requête (requête enfant → réponse)

### 3.1 Flux principal : interaction texte (chat pédagogique)

```
Enfant (Frontend)
     │  POST /api/v1/interactions/text  {session_id, message}
     ▼
Nginx (proxy /api) ──────────────────────────────────────────────▶
     │
     ▼
FastAPI [main.py]
     │  CorrelationMiddleware (génère/propage X-Correlation-ID)
     │  LoggingMiddleware (log requête + temps de traitement)
     │  CORS
     ▼
Router v1 [app/api/v1/__init__.py → interactions.router]
     │  Dépendance get_current_user (JWT décodé, user chargé depuis DB)
     │  Dépendance get_db (session SQLAlchemy async)
     │  Dépendance get_pedagogical_agent (NVIDIAClient + PedagogicalAgent)
     ▼
Endpoint create_text_interaction [app/api/v1/interactions.py]
     │  1. Vérifie session appartient au parent (Child.parent_id == current_user.id)
     │  2. Sauvegarde Interaction (source=CHILD, type=TEXT) en BDD
     │  3. Appelle PedagogicalAgent.process_message()
     │        ├─ Construit messages système + few-shot + historique (MAX_CONVERSATION_HISTORY)
     │        ├─ Appelle NVIDIAClient.chat_completion() → NVIDIA NIM (LLM)
     │        └─ Analyse heuristique de l'action pédagogique (question/hint/validation/recitation/encouragement/clarification)
     │  4. Sauvegarde Interaction (source=AI, type=TEXT) avec output_text, pedagogical_action, is_correct
     │  5. Met à jour compteurs session (total_interactions, correct_answers, hints_given, recitations_completed)
     │  6. Commit BDD
     ▼
Réponse JSON 200 {interaction, ai_response, pedagogical_action, is_correct}
     ◀──────────────────────────────────────────────────────────── Nginx
     │
     ▼
Frontend affiche réponse IA à l'enfant
```

### 3.2 Flux multimodal : photo (OCR) — Phase 3 (endpoint marqué 501 pour l'instant)

```
Enfant upload photo (multipart/form-data)
     │  POST /api/v1/interactions/image  {session_id, file}
     ▼
Endpoint create_image_interaction [app/api/v1/interactions.py]  →  HTTP 501 "OCR non implémenté - Phase 3"
     │ (TODO: enqueue Celery task process_image_ocr → texte OCR → PedagogicalAgent)
     │
     ▼ (implémentation prévue)
Celery worker (queue "heavy") [app/workers/tasks/ocr.py]
     │  process_image_ocr(file_path, session_id, child_id)
     │  ├─ Tesseract CLI (langue OCR_LANGUAGE=fra)
     │  ├─ Post-traitement texte (nettoyage ligatures, espaces)
     │  └─ Retour {text, confidence, language, file_hash}
     ▼
Résultat OCR → PedagogicalAgent → NVIDIA NIM → réponse pédagogique
     │
     ▼
Alerte de modération si contenu détecté (voir 3.4)
```

### 3.3 Flux audio (STT) — Phase 3 (endpoint marqué 501 pour l'instant)

```
Enfant upload audio (multipart/form-data)
     │  POST /api/v1/interactions/audio  {session_id, file}
     ▼
Endpoint create_audio_interaction  →  HTTP 501 "STT non implémenté - Phase 3"
     │ (TODO: enqueue Celery task process_audio_stt → texte transcrit → PedagogicalAgent)
     │
     ▼ (implémentation prévue)
Celery worker (queue "heavy") [app/workers/tasks/stt.py]
     │  process_audio_stt(file_path, session_id, child_id, language="fr")
     │  ├─ ffmpeg conversion WAV 16kHz mono
     │  ├─ Whisper.cpp CLI (modèle ggml-base.bin)
     │  └─ Retour {text, confidence, language, duration, file_hash}
     ▼
Résultat STT → PedagogicalAgent → NVIDIA NIM → réponse pédagogique
```

### 3.4 Flux de sécurité : modération + alerte parent

```
Texte (entrée enfant OU sortie IA)
     │
     ▼
Celery worker (queue "moderation") [app/workers/tasks/moderation.py]
     │  moderate_content(text, context={session_id, child_id, interaction_id, source})
     │  ├─ NVIDIAClient.moderate_content() → LLM-as-judge (JSON: flagged, categories, level, confidence)
     │  ├─ Si flagged → _create_alert()
     │        ├─ Détermine catégorie principale par priorité (self_harm > radicalization > sexual > violence > ...)
     │        ├─ INSERT Alert (category, level, status=NEW, excerpt, detection_method="llm_judge", confidence_score)
     │        ├─ Récupère parent (Child.parent_id)
     │        └─ Si parent.notification_email → enqueue send_alert_email (queue "email")
     ▼
Celery worker (queue "email") [app/workers/tasks/email.py]
     │  send_alert_email(alert_id, parent_id)
     │  ├─ Construit email HTML + texte (catégorie, niveau, confiance, extrait, lien dashboard)
     │  ├─ aiosmtplib.send() via SMTP (SendGrid/Mailgun/Gmail)
     │  └─ Marque alert.email_sent = True, email_sent_at = now
     ▼
Parent reçoit email < 30s (objectif NFR)
Parent consulte GET /api/v1/alerts sur dashboard
```

### 3.5 Flux d'authentification

```
Inscription (register) [app/api/v1/auth.py]
     │  POST /api/v1/auth/register  {email, password, full_name}
     │  ├─ Vérifie unicité email
     │  ├─ bcrypt.hashpw(password)
     │  ├─ INSERT User (is_verified=false, is_admin=false, must_change_password=false)
     │  └─ Retour UserResponse

Connexion (login)
     │  POST /api/v1/auth/login  {email, password}
     │  ├─ verify_password(bcrypt)
     │  ├─ Met à jour last_login_at
     │  ├─ create_access_token (30 min) + create_refresh_token (30 jours)
     │  └─ Retour {access_token, refresh_token, expires_in}

Refresh token
     │  POST /api/v1/auth/refresh  {refresh_token}
     │  ├─ Décode JWT, vérifie type=refresh
     │  ├─ Retour nouveaux access + refresh tokens

First-login (admin bootstrap)
     │  [app/bootstrap.py] appelé dans lifespan() au démarrage
     │  ├─ select User where is_admin=true (FOR UPDATE nowait)
     │  ├─ Si aucun admin et ADMIN_EMAIL/ADMIN_PASSWORD définis → crée User (is_admin=true, is_verified=true, must_change_password=true)
     │  └─ Idempotent (double appel = un seul admin)

Frontend utilise le token via Authorization: Bearer dans axios (interceptor request).
Sur 401 → interceptor response tente /auth/refresh, sinon logout.
```

---

## 4. Détail des couches backend

### 4.1 Couche API (routers)

Tous les routers sont dans `backend/app/api/v1/`. Le router principal agrégateur est `backend/app/api/v1/__init__.py` (4 routers actifs, 4 commentés en attente de Phase 3).

| Fichier | Préfixe | Endpoints | Statut |
|---------|---------|-----------|--------|
| `auth.py` | `/auth` | register, login, refresh, me, change-password, forgot-password, reset-password | Actif |
| `children.py` | `/children` | create, list, get, update, delete | Actif |
| `dashboard.py` | `/dashboard` | overview, progress/{id}, subject-progress/{id} | Actif |
| `sessions.py` | `/sessions` | create, list, get, get/full, update, end | Commenté dans `__init__.py` |
| `interactions.py` | `/interactions` | text, image (501), audio (501), list by session | Commenté dans `__init__.py` |
| `alerts.py` | `/alerts` | list, stats, get, update (status/resolution) | Commenté dans `__init__.py` |

L'inclusion dans `main.py` :
```python
app.include_router(api_v1_router, prefix="/api/v1")
```

### 4.2 Couche Service

| Fichier | Classe/Fonction | Rôle |
|---------|-----------------|------|
| `services/nvidia_client.py` | `NVIDIAClient`, `get_nvidia_client()`, `nvidia_client` (singleton) | Wrapper AsyncOpenAI vers NVIDIA NIM. `chat_completion()`, `moderate_content()` (LLM-as-judge JSON). |
| `services/pedagogical_agent.py` | `PedagogicalAgent`, `pedagogical_agent` (singleton) | Cœur pédagogique. Charge system_prompt + few_shot. `process_message()` → LLM + analyse heuristique de l'action pédagogique. |

### 4.3 Couche Modèle (SQLAlchemy 2.0 async)

Tous les modèles héritent de `Base` (`DeclarativeBase`) dans `backend/app/database.py`. Ils sont exportés par `backend/app/models/__init__.py` pour qu'Alembic les détecte (`target_metadata = Base.metadata` dans `alembic/env.py`).

| Fichier | Classe | Table | Clés étrangères |
|---------|--------|-------|-----------------|
| `models/user.py` | `User` | `users` | — (parent/admin) |
| `models/child.py` | `Child`, `SchoolLevel` (enum) | `children` | `parent_id → users.id` (CASCADE) |
| `models/session.py` | `Session`, `SessionStatus`, `Subject` (enums) | `sessions` | `child_id → children.id` (CASCADE) |
| `models/interaction.py` | `Interaction`, `InteractionType`, `InteractionSource` (enums) | `interactions` | `session_id → sessions.id` (CASCADE) |
| `models/alert.py` | `Alert`, `AlertCategory`, `AlertLevel`, `AlertStatus` (enums) | `alerts` | `child_id → children.id` (CASCADE), `session_id → sessions.id` (SET NULL), `interaction_id → interactions.id` (SET NULL) |
| `models/progression.py` | `Progression`, `MasteryLevel` (enum) | `progressions` | `child_id → children.id` (CASCADE), contrainte unique (child_id, subject, notion) |

### 4.4 Couche Workers Celery

`backend/app/workers/celery_app.py` définit l'app Celery avec 4 files d'attente routées :

| Queue | Tâches | Fichier |
|-------|--------|---------|
| `heavy` | `ocr.*`, `stt.*` | `tasks/ocr.py`, `tasks/stt.py` |
| `moderation` | `moderation.*` | `tasks/moderation.py` |
| `email` | `email.*` | `tasks/email.py` |
| `default` | `summary.*` | `tasks/summary.py` |

Tâches implémentées :
- `process_image_ocr` — Tesseract CLI, hash cache, nettoyage texte
- `process_pdf_ocr` — stub (Phase 3)
- `process_audio_stt` — ffmpeg conversion WAV + Whisper.cpp CLI
- `moderate_content` — NVIDIA LLM-as-judge, crée alerte + enqueue email
- `batch_moderate_history` — stub
- `send_alert_email` — SMTP HTML/texte, marque email_sent
- `send_daily_digests`, `send_welcome_email`, `send_password_reset_email` — stubs
- `generate_session_summary` — NVIDIA LLM résumé parent de session terminée
- `generate_weekly_report` — stub
- `update_mastery_scores` — calcule niveau de maîtrise (NOT_STARTED → MASTERED) toutes les 30 min
- `update_progression_from_interaction` — stub
- `cleanup_old_uploads` — supprime fichiers > 30 jours
- `cleanup_abandoned_sessions` — marque sessions actives > 24h comme abandonnées
- `vacuum_database` — VACUUM/ANALYZE SQLite

Beat schedule (tâches périodiques) dans `celery_app.conf.beat_schedule` :
- `cleanup-old-uploads` — quotidien 3h00
- `generate-daily-digests` — quotidien 8h00
- `update-progress-scores` — toutes les 30 min

Docker : `worker` (concurrency=2, queues default), `worker-heavy` (concurrency=1, queue heavy, avec Whisper.cpp + Tesseract binaires).

### 4.5 Middleware

| Fichier | Classe | Rôle |
|---------|--------|------|
| `middleware/correlation.py` | `CorrelationMiddleware` | Génère/propage `X-Correlation-ID` (header entrée ou UUID), stocke dans `request.state`, renvoie dans header réponse |
| `middleware/logging.py` | `LoggingMiddleware` | Log structuré début/fin de requête (méthode, path, status, temps ms, client IP, user agent) |

Ordre d'ajout dans `main.py` : CorrelationMiddleware en premier (le plus externe), puis LoggingMiddleware, puis CORS.

### 4.6 Configuration

`backend/app/config.py` — `Settings` (Pydantic `BaseSettings`) chargé depuis `.env`. Sections : Application, NVIDIA NIM, Database, Redis/Celery, Auth/JWT, Admin Bootstrap, Email/SMTP, Content Moderation, OCR/STT, File Upload, CORS, Pédagogie (system prompt path, few-shot path, MAX_CONVERSATION_HISTORY, fading), Monitoring. Instance globale `settings` (cached via `lru_cache` sur `get_settings()`).

### 4.7 Base de données & session

`backend/app/database.py` :
- `engine` : `create_async_engine` (asyncpg pour PostgreSQL, aiosqlite pour SQLite)
- `async_session_maker` : factory `AsyncSession`, `expire_on_commit=False`, `autoflush=False`
- `init_db()` : importe tous les modèles, `Base.metadata.create_all` (MVP) — en prod utiliser Alembic
- `get_session()` : context manager avec commit/rollback automatique
- `get_db()` : dependency FastAPI

---

## 5. Migrations Alembic

Répertoire : `backend/alembic/`
- `alembic.ini` — configuration (script_location=alembic, timezone=Europe/Paris, file_template avec date/heure)
- `env.py` — charge `settings.DATABASE_URL` comme `sqlalchemy.url`, `target_metadata = Base.metadata`, mode online async via `async_engine_from_config`, `compare_type=True`, `compare_server_default=True`
- `versions/` — 3 migrations :

| Révision | Date | Description | down_revision |
|----------|------|-------------|---------------|
| `20261218_225000` | 2026-12-18 | Schéma initial : 9 types ENUM + tables users, children, sessions, interactions, alerts, progressions + index composites | None |
| `20261219_000000` | 2026-12-19 | Ajout colonne `must_change_password` (Boolean, default false) sur users | `20261218_225000` |
| `20261220_143000` | 2026-12-20 | Ajout colonnes `reset_token` (String 255, indexé) + `reset_token_expires` (DateTime) sur users | `20261219_000000` |

Commandes documentées dans README.md : `alembic revision --autogenerate -m "..."`, `alembic upgrade head`, `alembic downgrade -1`, `alembic history`.

---

## 6. Schéma de base de données (logique)

```
┌─────────┐      ┌─────────┐      ┌──────────┐      ┌──────────┐
│  users  │      │children │      │ sessions │      │ alerts   │
├─────────┤      ├─────────┤      ├──────────┤      ├──────────┤
│ id (PK) │      │ id (PK) │      │ id (PK)  │      │ id (PK)  │
│ email   │──────┤ parent_id│ (FK→users)│ child_id │ (FK→children)│
│ password_hash││ first_name││ subject  ││ session_id│ (FK→sessions)│
│ is_active │      │ age       ││ status   ││ interaction_id│ (FK→interactions)│
│ is_verified │     │ school_level││ topic    ││ category   │
│ is_admin  │      │ avatar    ││ total_interactions│ level    │
│ must_change_password││ enable_recitation││ correct_answers│ status   │
│ reset_token     │     │ enable_tts   ││ hints_given  │ excerpt  │
│ created_at/updated_at││ language     ││ recitations_completed│ confidence│
│ last_login_at   │     │ created_at   ││ parent_summary │ email_sent│
│ (relations: children)│     │ started_at ││ skills_worked (JSON)│ resolved_by│
└─────────┘      └─────────┘      │ ended_at   ││ difficulties_noted (JSON)│ resolved_at│
                          │      │ duration_seconds││ created_at/updated_at│
                          │      └──────────┘      └──────────┘
                          │             │
                          │      ┌──────────┐      ┌──────────┐
                          │      │interactions│      │progressions│
                          │      ├──────────┤      ├──────────┤
                          └─────▶│ id (PK)    │      │ id (PK)  │
                                 │ session_id │      │ child_id   │
                                 │ type       │      │ subject    │
                                 │ source     │      │ notion     │
                                 │ input_text │      │ mastery_level│
                                 │ output_text│      │ confidence_score│
                                 │ pedagogical_action││ total_attempts│
                                 │ is_correct │      │ correct_attempts│
                                 │ created_at │      │ hints_needed│
                                 └──────────┘      │ recitations_done│
                                                   │ last_activity_at│
                                                   └──────────┘
```

Relations en cascade : suppression d'un `User` supprime ses `Children` (CASCADE) ; suppression d'un `Child` supprime ses `Sessions`, `Alerts`, `Progressions` (CASCADE) ; suppression d'une `Session` supprime ses `Interactions` (CASCADE).

---

## 7. Sécurité & Authentification

- **JWT** : HS256, `JWT_SECRET` depuis `.env`, access token 30 min, refresh token 30 jours. Claims : `sub` (user_id), `email`, `type` (access/refresh), `exp`.
- **Password hashing** : bcrypt directement (pas de pwd_context).
- **Email enumeration protection** : `forgot-password` retourne 200 même si l'email n'existe pas.
- **CORS** : origines configurables (`CORS_ORIGINS`, défaut localhost:3000 + 5173).
- **Admin bootstrap** : création automatique au premier démarrage via `ADMIN_EMAIL`/`ADMIN_PASSWORD`/`ADMIN_FULL_NAME` dans `lifespan()` ; `must_change_password=true` force rotation à la première connexion.
- **Aucune clé API NVIDIA exposée au frontend** : proxy backend uniquement (NFR-2.5).
- **Aucune donnée enfant dans les logs** : structlog ne logue que des métadonnées (ids, pas de PII enfant).

---

## 8. Déploiement & Infrastructure

`docker-compose.yml` (racine) : 6 services — `db` (PostgreSQL 16), `redis` (Redis 7), `api` (FastAPI production), `worker` (Celery default), `worker-heavy` (Celery queue heavy, OCR/STT), `frontend` (Nginx SPA). Réseau bridge `devoirs-network`. Volumes persistants `db_data`, `redis_data`. Healthchecks sur tous les services.

Overrides :
- `docker-compose.override.yml` — développement : hot reload (volumes montés), api sur :8000, frontend Vite sur :5173, worker dev.
- `docker-compose.gpu.yml` — GPU NVIDIA pour `api` et `worker-heavy` (CUDA_VISIBLE_DEVICES=0, modèle Whisper medium).

Dockerfiles (`docker/`) :
- `Dockerfile.api` — multi-stage : base (Python 3.11-slim + tesseract + ffmpeg + whisper.cpp), builder (dépendances Python), worker-heavy, development (hot reload), production (uvicorn 2 workers, healthcheck /health).
- `Dockerfile.frontend` — multi-stage : builder (npm ci + vite build), development (Vite dev server), production (Nginx alpine, SPA fallback, proxy /api et /ws).
- `Dockerfile.worker-heavy` — étend worker-heavy, lance Celery sur queue `heavy` concurrency=1.

Nginx (`docker/nginx.conf`) : static assets cache 1y, `/api/` proxy vers api:8000, `/ws/` WebSocket, `/events/` SSE (buffering off), SPA fallback `try_files $uri $uri/ /index.html`, security headers.

Init DB (`docker/init-db/01-init-extensions.sql`) : extensions PostgreSQL uuid-ossp, pg_trgm, btree_gin, timezone Europe/Paris.

---

## 9. Frontend — architecture

- **Entrée** : `frontend/src/main.tsx` — `BrowserRouter` > `AuthProvider` > `ChildrenProvider` > `App`.
- **Routing** : `frontend/src/App.tsx` — routes auth (login, register, first-login, forgot-password, reset-password), routes parent protégées via `<Layout requireAuth={true}>` (dashboard, children, alerts, progress, settings), routes enfant via `<Layout childMode={true}>` (`/child/:childCode`, `/child/:childCode/session/:sessionId`).
- **État global** : `AuthContext.tsx` (user, tokens, login/register/logout, redirect first-login), `ChildrenContext.tsx` (liste enfants, sélection, CRUD).
- **Client API** : `services/api.ts` — axios instance, interceptor request (Bearer token), interceptor response (refresh token sur 401, sinon logout), modules `authApi`, `childrenApi`, `sessionsApi`, `interactionsApi`, `alertsApi`, `dashboardApi`.
- **Types** : `types/index.ts` — interfaces TypeScript miroir des modèles backend (User, Child, Session, Interaction, Alert, Progression, enums).
- **Composants** : `Layout.tsx` (parent + child layout), `ProtectedRoute.tsx`, `ChildCard.tsx`, `ChildForm.tsx`.
- **Hooks** : `useAuthStorage.ts` (localStorage tokens, expiration JWT), `usePasswordValidation.ts` (zod schema + indicateur de force).
- **Pages** : `pages/auth/` (Login, Register, FirstLogin, ForgotPassword, ResetPassword), `pages/child/` (HomePage, SessionPage), `pages/parent/` (Dashboard, ChildrenPage, AlertsPage, ProgressPage, SettingsPage).
- **Build** : Vite + PWA plugin (vite-plugin-pwa, manifest, service worker autoUpdate), Tailwind CSS, TypeScript strict, alias `@/* → src/*`.
- **Proxy dev** : `vite.config.ts` proxy `/api` et `/ws` vers `http://api:8000`.

---

## 10. Tests

`backend/tests/` :
- `conftest.py` — fixtures : `temp_db` (SQLite fichier temporaire par test), `db_session`, `test_settings`, `reset_singleton_settings` (vide le cache lru_cache de get_settings).
- `test_bootstrap_admin.py` — 4 tests : création admin, idempotence, disabled, variables manquantes.

Commandes : `pytest --cov=app` (backend), `npm run lint` (frontend), E2E Playwright (à configurer).

---

## 11. Limitations / TODO connus (Phase 3+)

- Endpoints `/interactions/image` et `/interactions/audio` retournent HTTP 501 (OCR/STT non implémentés).
- Plusieurs tâches Celery sont des stubs : `process_pdf_ocr`, `batch_moderate_history`, `send_daily_digests`, `send_welcome_email`, `send_password_reset_email`, `generate_weekly_report`, `update_progression_from_interaction`.
- Les routers `sessions`, `interactions`, `alerts` sont commentés dans `app/api/v1/__init__.py` (à décommenter à l'implémentation Phase 2/3/4).
- Frontend pages enfant (HomePage, SessionPage) et pages parent (Alerts, Progress, Settings) existent en squelette ; le chat temps réel (SSE/WebSocket) n'est pas encore câblé au backend.
