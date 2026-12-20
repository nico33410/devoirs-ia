# STACK.md — Pile technologique complète

Projet : **Devoirs IA** — Assistant pédagogique multimodal pour enfants (6-15 ans).
Répertoire racine : `G:\code\devoirs`

---

## 1. Vue d'ensemble de l'architecture

| Couche | Technologie | Rôle |
|--------|-------------|------|
| Frontend | React 18 + TypeScript + Vite (+ Nginx en prod) | Interface parent/enfant, SPA |
| Backend API | FastAPI (Python 3.11/3.12) | API REST, authentification, agent pédagogique |
| Base de données | PostgreSQL 16 (SQLite dev fallback) | Données utilisateurs, enfants, sessions, interactions, alertes |
| Cache & Broker | Redis 7 | Cache, broker Celery, résultat des tâches |
| File d'attente | Celery 5.4.0 | Tâches asynchrones (OCR, STT, emails, modération) |
| Workers | Celery workers (`worker`, `worker-heavy`) | Exécution des tâches lourdes (OCR/STT) |
| LLM externe | NVIDIA NIM (OpenAI-compatible) | Chat completion, modération LLM-as-judge |
| OCR | Tesseract (binaire système) | Extraction texte images de devoirs |
| STT | Whisper.cpp (binaire compilé) | Transcription audio enfant |
| Web server (prod) | Nginx | Service statique frontend + reverse proxy API/WebSocket/SSE |
| Containerisation | Docker + Docker Compose | Orchestration de tous les services |
| Monitoring | Prometheus client (port 9090) | Métriques applicatives |

---

## 2. Langages

| Langage | Version | Usage | Fichier de référence |
|---------|---------|-------|----------------------|
| Python | 3.11 (image `python:3.11-slim`), 3.12+ recommandé en local (README) | Backend, workers, scripts | `docker/Dockerfile.api`, `README.md` |
| TypeScript | ^5.2.2 | Frontend | `frontend/package.json` |
| JavaScript (ESM) | — | Frontend (Vite, build) | `frontend/package.json` |
| Dockerfile / Shell | — | Build d'images, entrypoints | `docker/*.Dockerfile` |
| Nginx config | — | Reverse proxy prod | `docker/nginx.conf` |
| YAML | — | Prompts few-shot, docker-compose | `backend/app/prompts/few_shot.yaml`, `docker-compose*.yml` |
| INI | — | Alembic migrations | `backend/alembic.ini` |
| Env | — | Configuration runtime | `.env`, `.env.example` |

---

## 3. Backend — dépendances Python (versions figées)

Source : `backend/requirements.txt` et `backend/requirements-dev.txt`.

### 3.1 Production (`backend/requirements.txt`)

| Catégorie | Bibliothèque | Version | Rôle |
|-----------|--------------|---------|------|
| Web framework | fastapi | 0.111.0 | API REST |
| ASGI server | uvicorn[standard] | 0.30.1 | Serveur HTTP backend |
| Validation / settings | pydantic | 2.7.4 | Schémas de données |
| Settings | pydantic-settings | 2.3.3 | Configuration typée depuis `.env` |
| Form parsing | python-multipart | 0.0.9 | Upload multipart (images/audio) |
| ORM | sqlalchemy | 2.0.30 | Accès base async |
| Migrations | alembic | 1.12.1 | Migrations de schéma DB |
| Driver PostgreSQL | asyncpg | 0.29.0 | Pilote async PostgreSQL |
| Driver SQLite | aiosqlite | 0.22.1 | Pilote async SQLite (dev/fallback) |
| Cache / broker client | redis | 6.2.0 | Client Redis |
| File d'attente | celery | 5.4.0 | Tâches asynchrones |
| CLI celery | click | 8.1.7 | Interface CLI de Celery |
| CLI celery (aide) | click_didyoumean | >=0.3.0 | Suggestions de commande |
| JWT | python-jose[cryptography] | 3.3.0 | Tokens JWT (auth) |
| Hashage mot de passe | passlib[bcrypt] | 1.7.4 | Hashage bcrypt |
| Dotenv | python-dotenv | 1.0.1 | Chargement `.env` |
| HTTP client | httpx | 0.27.0 | Client HTTP (tests + appels externes) |
| Client NVIDIA NIM | openai | 1.30.1 | Client OpenAI-compatible pour NVIDIA NIM |
| Email | aiosmtplib | 3.0.1 | Envoi SMTP asynchrone |
| Validation email | email-validator | 2.1.0.post1 | Validation d'adresses email |
| Logs structurés | structlog | 24.1.0 | Journalisation structurée |
| Logs JSON | python-json-logger | 2.0.7 | Format JSON des logs |
| Retry | tenacity | 8.2.3 | Politiques de retry |
| YAML | pyyaml | 6.0.1 | Parsing few-shot YAML |
| Monitoring | prometheus-client | 0.19.0 | Métriques Prometheus |

### 3.2 Commentées / non installées (dans requirements.txt)

- `psycopg2-binary==2.9.9` — nécessite `pg_config` (remplacé par asyncpg)
- `pytesseract==0.3.10`, `pillow==10.3.0`, `pdf2image==1.16.3` — OCR Python (non utilisé, appel binaire `tesseract` via subprocess à la place)
- `flower==2.0.1` — monitoring Celery (optionnel)
- `orjson==3.9.10` — nécessite Rust

### 3.3 Développement (`backend/requirements-dev.txt`)

| Bibliothèque | Version | Rôle |
|--------------|---------|------|
| pytest | 8.2.1 | Framework de tests |
| pytest-asyncio | 0.23.3 | Tests async |
| pytest-cov | 4.1.0 | Couverture de code |
| pytest-mock | 3.13.0 | Mocks |
| ruff | 0.4.6 | Lint + format |
| mypy | 1.10.0 | Vérification statique des types |
| black | 24.4.2 | Formatteur |
| isort | 5.13.2 | Tri des imports |
| pre-commit | 3.7.1 | Hooks pre-commit |
| types-requests | 2.31.0.0 | Stubs requests |
| types-python-jose | 3.3.0.0 | Stubs python-jose |
| ipython | 8.25.0 | Shell interactif |
| ipdb | 0.13.13 | Débogueur |

---

## 4. Frontend — dépendances (npm)

Source : `frontend/package.json` (React 18, Vite, TypeScript).

### 4.1 Dépendances de production

| Bibliothèque | Version | Rôle |
|--------------|---------|------|
| react | ^18.2.0 | Framework UI |
| react-dom | ^18.2.0 | Rendu DOM |
| react-router-dom | ^6.22.0 | Routage client |
| axios | ^1.6.7 | Client HTTP vers l'API backend |
| zustand | ^4.5.0 | Gestion d'état globale légère |
| react-hook-form | ^7.51.0 | Formulaires |
| @hookform/resolvers | ^3.3.4 | Résolveurs de validation pour react-hook-form |
| zod | ^3.22.4 | Schémas de validation |
| date-fns | ^3.3.1 | Manipulation de dates |
| lucide-react | ^0.344.0 | Icônes |
| clsx | ^2.1.0 | Classes conditionnelles |
| tailwind-merge | ^2.2.1 | Fusion de classes Tailwind |

### 4.2 Dépendances de développement

| Bibliothèque | Version | Rôle |
|--------------|---------|------|
| vite | ^5.1.0 | Build tool + dev server (HMR) |
| @vitejs/plugin-react | ^4.2.1 | Plugin React pour Vite |
| typescript | ^5.2.2 | Compilation/ vérification TS |
| vite-plugin-pwa | ^0.19.0 | PWA (service worker, offline) |
| tailwindcss | ^3.4.1 | Framework CSS utilitaire |
| postcss | ^8.4.35 | PostCSS |
| autoprefixer | ^10.4.17 | Préfixes CSS |
| eslint | ^8.56.0 | Lint JS/TS |
| @typescript-eslint/eslint-plugin | ^6.21.0 | Règles ESLint TS |
| @typescript-eslint/parser | ^6.21.0 | Parser TS pour ESLint |
| eslint-plugin-react-hooks | ^4.6.0 | Règles hooks React |
| eslint-plugin-react-refresh | ^0.4.5 | Refresh ESLint React |
| @types/react | ^18.2.55 | Stubs React |
| @types/react-dom | ^18.2.19 | Stubs React DOM |

---

## 5. Infrastructure & conteneurisation

### 5.1 Docker Compose

| Fichier | Rôle |
|---------|------|
| `docker-compose.yml` | Stack de base : `db` (PostgreSQL 16-alpine), `redis` (Redis 7-alpine), `api` (FastAPI), `worker` (Celery default), `worker-heavy` (Celery queue heavy), `frontend` (Nginx) |
| `docker-compose.override.yml` | Surcharge développement : hot-reload (`uvicorn --reload`, `npm run dev`), volumes montés, ports `8000` / `5173` |
| `docker-compose.gpu.yml` | Surcharge GPU : réservation d'une carte NVIDIA pour `api`, `worker-heavy` et `ml-worker` (nécessite nvidia-container-toolkit) |

### 5.2 Dockerfiles (`docker/`)

| Fichier | Image de base | Stages | Rôle |
|---------|---------------|--------|------|
| `Dockerfile.api` | `python:3.11-slim` | `base`, `builder`, `worker-heavy`, `development`, `production` | Backend API + workers (multi-stage) |
| `Dockerfile.api.dev` | `devoirs-api:production` | `development` | Image dev avec outils de test |
| `Dockerfile.frontend` | `node:20-alpine` → `nginx:alpine` | `builder`, `development`, `production` | Build Vite + service statique Nginx |
| `Dockerfile.worker-heavy` | `devoirs-api:worker-heavy` | `production` | Worker queue `heavy` (OCR/STT) |

### 5.3 Dépendances système installées dans l'image backend (`Dockerfile.api`, stage `base`)

| Outil | Version / origine | Rôle |
|-------|-------------------|------|
| tesseract-ocr + tesseract-ocr-fra + tesseract-ocr-eng + libtesseract-dev | apt (Debian) | OCR (binaire `tesseract`) |
| ffmpeg | apt | Conversion audio → WAV 16kHz mono pour Whisper |
| libsndfile1 | apt | Lecture/écriture audio |
| build-essential, cmake, pkg-config | apt | Compilation de whisper.cpp |
| git | apt | Clonage de whisper.cpp depuis GitHub |
| curl | apt | Téléchargement des modèles Whisper (Hugging Face) |

### 5.4 Modèles locaux compilés / téléchargés (stage `worker-heavy`)

| Élément | Version / source | Emplacement |
|---------|------------------|-------------|
| whisper.cpp | v1.5.4 (github.com/ggerganov/whisper.cpp) | Compilé : `/usr/local/bin/whisper-cli`, `/usr/local/lib/libwhisper.so` |
| Modèle Whisper | ggml-{WHISPER_MODEL}.bin (huggingface.co/ggerganov/whisper.cpp) | `/app/models/whisper/ggml-base.bin` par défaut |

### 5.5 Images de services tiers

| Service | Image | Rôle |
|---------|-------|------|
| Base de données | `postgres:16-alpine` | PostgreSQL |
| Cache / broker | `redis:7-alpine` | Redis (AOF activé, 256 MB max, LRU) |
| Web server frontend | `nginx:alpine` | SPA statique + proxy API |

---

## 6. Outils de build, qualité et tests

| Outil | Version | Fichier / commande |
|-------|---------|--------------------|
| pip | — | `pip install -r backend/requirements.txt` |
| alembic | 1.12.1 | `alembic upgrade head`, `alembic revision --autogenerate` |
| cmake | — | Compilation whisper.cpp (`docker/Dockerfile.api`) |
| npm / node | Node 20 (image), npm ci | `frontend/package.json` |
| vite build | ^5.1.0 | `npm run build` (sortie `frontend/dist`) |
| ruff | 0.4.6 | `ruff check .` |
| black | 24.4.2 | `black --check .` |
| mypy | 1.10.0 | `mypy app/` |
| pytest | 8.2.1 | `pytest --cov=app` |
| ESLint | ^8.56.0 | `npm run lint` |

---

## 7. Base de données & queue

| Composant | Technologie | Version | Configuration | Code |
|-----------|-------------|---------|---------------|------|
| Base de données principale | PostgreSQL | 16 | `DATABASE_URL=postgresql+asyncpg://...` (docker) ; `sqlite+aiosqlite:///./data/app.db` (défaut local) | `backend/app/database.py` |
| Migrations | Alembic | 1.12.1 | `backend/alembic.ini`, `backend/alembic/` | `backend/app/database.py` (`init_db`) |
| Cache + broker + résultat | Redis | 7 | `REDIS_URL=redis://localhost:6379/0` | `backend/app/config.py`, `celery_app.py` |
| File d'attente | Celery | 5.4.0 | Broker = Redis, Backend = Redis, queues `default`, `heavy`, `moderation`, `email` | `backend/app/workers/celery_app.py` |
| Sérialisation | JSON (+ gzip pour résultats) | — | `task_serializer=json`, `result_compression=gzip` | `celery_app.py` |

Modèles SQLAlchemy (`backend/app/models/`) : `user.py`, `child.py`, `session.py`, `interaction.py`, `alert.py`, `progression.py`.

---

## 8. Fichiers de configuration clés (sources)

| Fichier | Contenu |
|---------|---------|
| `backend/app/config.py` | `Settings` (Pydantic Settings) : NVIDIA, DB, Redis/Celery, JWT, SMTP, OCR/STT, CORS, upload, pédagogie, monitoring |
| `backend/app/main.py` | Point d'entrée FastAPI, lifespan (DB init, admin bootstrap, ping Celery), middlewares (CORS, correlation, logging), routes `/health`, `/` |
| `backend/app/database.py` | Engine SQLAlchemy async, session factory, `init_db` / `close_db` / `get_db` |
| `backend/alembic.ini` | Configuration Alembic |
| `backend/alembic/` | Migrations de schéma |
| `backend/app/prompts/system_prompt.txt` | System prompt de l'agent pédagogique |
| `backend/app/prompts/few_shot.yaml` | Exemples few-shot pour l'agent |
| `.env` / `.env.example` | Variables d'environnement runtime |
| `docker-compose.yml` / `.override.yml` / `.gpu.yml` | Orchestration des services |
| `docker/*.Dockerfile` | Construction des images |
| `docker/nginx.conf` | Configuration Nginx (SPA, proxy /api, /ws, /events) |
| `frontend/package.json` | Dépendances et scripts frontend |
