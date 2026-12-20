# INTEGRATIONS.md — Intégrations externes

Projet : **Devoirs IA** — Assistant pédagogique multimodal pour enfants.
Répertoire racine : `G:\code\devoirs`

Chaque intégration est documentée avec : **purpose** (rôle), **endpoint / config** (point d'accès et variables d'environnement), et **dépendance code** (fichiers du backend ou du frontend qui l'utilisent).

---

## 1. NVIDIA NIM API (LLM — obligatoire)

| Champ | Détail |
|-------|--------|
| **Purpose** | Modèle de langage (LLM) utilisé par l'agent pédagogique : réponses socratiques guidées, modération de contenu via LLM-as-judge (détection de contenus à risque chez l'enfant / l'IA). |
| **Endpoint** | `NVIDIA_BASE_URL` → défaut `https://integrate.api.nvidia.com/v1` (OpenAI-compatible). Modèle par défaut : `meta/llama-3.1-70b-instruct` (configurable, ex. `nvidia/nemotron-3-ultra`, `nvidia/nemotron-4-340b-instruct`). |
| **Authentification** | Clé API `NVIDIA_API_KEY` envoyée en header `Authorization: Bearer <clé>` via le client OpenAI. Clé à obtenir sur https://build.nvidia.com/. |
| **Configuration (env)** | `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `NVIDIA_MODEL`, `NVIDIA_TIMEOUT` (défaut 60 s), `NVIDIA_MAX_RETRIES` (défaut 3). |
| **Dépendance code** | `backend/app/services/nvidia_client.py` : singleton `AsyncOpenAI`, méthodes `chat_completion` (streaming ou non) et `moderate_content`.<br>`backend/app/services/pedagogical_agent.py` : appelle `NVIDIAClient.chat_completion` pour générer les réponses pédagogiques.<br>`backend/app/workers/tasks/moderation.py` : appelle `moderate_content` (LLM-as-judge).<br>`backend/app/api/v1/interactions.py` : instancie `PedagogicalAgent` (donc NVIDIA) pour les interactions texte.<br>`backend/app/config.py` : section NVIDIA dans `Settings`. |
| **Statut** | Intégré et utilisé (principal appel externe de l'application). |

---

## 2. PostgreSQL (base de données principale)

| Champ | Détail |
|-------|--------|
| **Purpose** | Stockage persistant : utilisateurs (parents/admin), enfants, sessions de devoirs, interactions texte/image/audio, alertes de modération, progression. |
| **Endpoint / config** | Service Docker `db` sur le port `5432`. URL : `postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}`. En local/dév fallback : `sqlite+aiosqlite:///./data/app.db`. |
| **Variables d'environnement** | `POSTGRES_DB` (défaut `devoirs`), `POSTGRES_USER` (défaut `devoirs`), `POSTGRES_PASSWORD`, `DATABASE_URL`, `DATABASE_ECHO`. |
| **Dépendance code** | `backend/app/database.py` : engine SQLAlchemy 2.0 async (`create_async_engine`), `async_session_maker`, `init_db`, `get_db`.<br>`backend/app/models/` : `user.py`, `child.py`, `session.py`, `interaction.py`, `alert.py`, `progression.py`.<br>`backend/alembic.ini` + `backend/alembic/` : migrations de schéma. |
| **Statut** | Intégré (requis au démarrage : healthcheck `pg_isready`, `init_db` dans le lifespan). |

---

## 3. Redis (cache + broker Celery + résultat des tâches)

| Champ | Détail |
|-------|--------|
| **Purpose** | Broker et backend de résultats pour Celery (files d'attente `default`, `heavy`, `moderation`, `email`). Éventuellement cache des résultats OCR/STT (TODO dans le code). |
| **Endpoint / config** | Service Docker `redis` sur le port `6379`, base `/0`. Commande : `redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru`. |
| **Variables d'environnement** | `REDIS_URL` (défaut `redis://localhost:6379/0`), `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` (fallback sur `REDIS_URL` via validateur Pydantic). |
| **Dépendance code** | `backend/app/workers/celery_app.py` : `broker=`, `backend=`, `result_expires=3600`, `result_compression="gzip"`, routing par queue.<br>`backend/app/config.py` : champs Redis/Celery de `Settings`.<br>`backend/app/main.py` : ping `celery_app.control.inspect()` au démarrage. |
| **Statut** | Intégré (requis : healthcheck `redis-cli ping`, dépendance de `api` et `worker`). |

---

## 4. Celery (file d'attente de tâches asynchrones)

| Champ | Détail |
|-------|--------|
| **Purpose** | Exécution asynchrone de tâches lourdes : OCR (images/PDF), STT (audio), modération de contenu, envoi d'emails (alertes, digests), maintenance (nettoyage uploads), mise à jour des scores de progression. |
| **Endpoint / config** | Pas d'endpoint réseau propre : s'appuie sur Redis (broker + résultat). Workers Docker : `worker` (queue `default`, concurrence 2) et `worker-heavy` (queue `heavy`, concurrence 1, OCR/STT). |
| **Variables d'environnement** | Via `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`. Timezone `Europe/Paris`. |
| **Dépendance code** | `backend/app/workers/celery_app.py` : application Celery, `task_routes` (ocr/stt → `heavy`, moderation → `moderation`, email → `email`, summary → `default`), `beat_schedule` (tâches périodiques : nettoyage uploads 3h, digests quotidiens 8h, scores de progression toutes les 30 min), `autodiscover_tasks`.<br>`backend/app/workers/tasks/` : `ocr.py`, `stt.py`, `moderation.py`, `email.py`, `summary.py`, `maintenance.py`, `progress.py`.<br>`docker/Dockerfile.api` (stage `worker-heavy`) et `docker/Dockerfile.worker-heavy` : images des workers. |
| **Statut** | Intégré (appel des tâches via `.delay()` depuis le code, ex. `send_alert_email.delay(...)`). |

---

## 5. SMTP (emails d'alerte aux parents)

| Champ | Détail |
|-------|--------|
| **Purpose** | Envoi d'emails aux parents : alertes de sécurité (contenu modéré), digests quotidiens, email de bienvenue, réinitialisation de mot de passe. Seul `send_alert_email` est implémenté ; les autres sont des stubs (TODO). |
| **Endpoint / config** | Serveur SMTP configuré via `SMTP_HOST` / `SMTP_PORT` (défaut 587), avec `SMTP_USE_TLS=true`. Exemples documentés : SendGrid (`smtp.sendgrid.net`), Mailgun (`smtp.mailgun.org`), Gmail (`smtp.gmail.com`). |
| **Variables d'environnement** | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_USE_TLS`, `ALERT_FROM_EMAIL`, `ALERT_ADMIN_EMAIL`, `FRONTEND_URL` (lien dans l'email). |
| **Dépendance code** | `backend/app/workers/tasks/email.py` : envoi via `aiosmtplib.send` (message `EmailMessage` texte + HTML), tâches `send_alert_email`, `send_daily_digests`, `send_welcome_email`, `send_password_reset_email`.<br>`backend/app/config.py` : champs SMTP de `Settings`.<br>Appel depuis `backend/app/workers/tasks/moderation.py` (`send_alert_email.delay(...)` lorsqu'une alerte est créée). |
| **Statut** | Intégré partiellement (envoi d'alerte implémenté ; digests/bienvenue/reset en stub). Dépendance runtime : `aiosmtplib==3.0.1`. |

---

## 6. Tesseract OCR (extraction texte images de devoirs — local)

| Champ | Détail |
|-------|--------|
| **Purpose** | Reconnaissance optique de caractères sur les photos de devoirs envoyées par l'enfant (images et PDF). Langues configurables (défaut `fra`, aussi `eng`). |
| **Endpoint / config** | Binaire système `tesseract` (pas d'API réseau). Appelé en subprocess avec options `-l <OCR_LANGUAGE> --psm 6 --dpi <OCR_DPI>`. |
| **Variables d'environnement** | `OCR_LANGUAGE` (défaut `fra`), `OCR_DPI` (défaut 300). |
| **Dépendance code** | `backend/app/workers/tasks/ocr.py` : `process_image_ocr` (Tesseract via `subprocess.run`), `process_pdf_ocr` (stub, TODO pdf2image).<br>`docker/Dockerfile.api` (stage `base`) : installe `tesseract-ocr`, `tesseract-ocr-fra`, `tesseract-ocr-eng`, `libtesseract-dev`. |
| **Note** | Les bibliothèques Python `pytesseract`, `pillow`, `pdf2image` sont **commentées** dans `requirements.txt` (build issues / dépendances systèmes) ; l'intégration repose exclusivement sur le binaire `tesseract` appelable en ligne de commande. |
| **Statut** | Intégré (Tâche Celery `process_image_ocr` ; l'endpoint API `/interactions/image` retourne encore 501 "OCR non implémenté - Phase 3" — le worker existe mais n'est pas encore branché à l'API). |

---

## 7. Whisper.cpp (STT — Speech-to-Text, local)

| Champ | Détail |
|-------|--------|
| **Purpose** | Transcription audio (voix de l'enfant) en texte, pour les interactions audio. Modèle léger ggml (`base` par défaut, `medium` avec GPU). Pas de confiance native ; estimation heuristique dans le code. |
| **Endpoint / config** | Binaire système `whisper-cli` (compilé depuis whisper.cpp) + bibliothèque `libwhisper.so` + modèle `ggml-{WHISPER_MODEL}.bin` téléchargé depuis Hugging Face. Conversion audio préalable en WAV 16 kHz mono via `ffmpeg`. |
| **Variables d'environnement** | `WHISPER_MODEL` (défaut `base` ; `medium` avec GPU via `docker-compose.gpu.yml`), `WHISPER_CPP_PATH` (défaut `/usr/local/bin/whisper-cli`), `WHISPER_MODELS_DIR` (défaut `/app/models/whisper`). |
| **Dépendance code** | `backend/app/workers/tasks/stt.py` : `process_audio_stt` (ffmpeg conversion + `subprocess.run` de `whisper-cli`), `_ensure_wav`, `_run_whisper`, `_estimate_confidence`.<br>`docker/Dockerfile.api` (stage `worker-heavy`) : clone `github.com/ggerganov/whisper.cpp` v1.5.4, compile avec CMake, télécharge le modèle ggml depuis `huggingface.co/ggerganov/whisper.cpp`.<br>`backend/app/config.py` : champs Whisper de `Settings`. |
| **Note** | Pas de bibliothèque Python `whisper`/`openai-whisper` ; intégration via binaire CLI whisper.cpp. L'endpoint API `/interactions/audio` retourne encore 501 "STT non implémenté - Phase 3". |
| **Statut** | Intégré (tâche Celery `process_audio_stt`, image Docker `worker-heavy` avec GPU optionnel). |

---

## 8. ffmpeg (conversion audio pour Whisper — local)

| Champ | Détail |
|-------|--------|
| **Purpose** | Conversion des fichiers audio uploadés (webm/ogg/mp3/wav) en WAV 16 kHz mono PCM 16-bit, format attendu par Whisper.cpp. |
| **Endpoint / config** | Binaire système `ffmpeg`. |
| **Dépendance code** | `backend/app/workers/tasks/stt.py` : fonction `_ensure_wav` (appel `subprocess.run` de ffmpeg).<br>`docker/Dockerfile.api` (stage `base`) : installe `ffmpeg` et `libsndfile1`. |
| **Statut** | Intégré (dépendance système du worker STT). |

---

## 9. Frontend → Backend (API REST via Axios)

| Champ | Détail |
|-------|--------|
| **Purpose** | L'interface React communique avec le backend FastAPI : authentification (login/register/refresh/me/change-password), enfants, sessions, interactions (texte, image, audio en multipart), alertes, dashboard. |
| **Endpoint / config** | Base URL : `VITE_API_BASE_URL` (défaut `http://localhost:8000/api/v1`). En dev Docker : `VITE_API_BACKEND=http://api:8000`. Timeout 30 s. Intercepteur d'autorisation Bearer (token dans `useAuthStorage`), rafraîchissement automatique du token sur 401 via `/auth/refresh`. |
| **Variables d'environnement** | `VITE_API_URL`, `VITE_WS_URL`, `VITE_API_BASE_URL`, `VITE_API_BACKEND`. |
| **Dépendance code** | `frontend/src/services/api.ts` : instance Axios configurée, intercepteurs requête/réponse, tous les endpoints (`authApi`, `childrenApi`, `sessionsApi`, `interactionsApi`, `alertsApi`, `dashboardApi`).<br>`docker/nginx.conf` : proxy `/api/`, `/ws/`, `/events/` vers `api:8000`, fallback SPA. |
| **Statut** | Intégué (client API complet côté frontend). |

---

## 10. Nginx (reverse proxy et service statique frontend — production)

| Champ | Détail |
|-------|--------|
| **Purpose** | Service des fichiers statiques du frontend (build Vite), proxy des appels API (`/api/`), WebSocket (`/ws/`) et SSE (`/events/`) vers le backend, healthcheck `/health`, en-têtes de sécurité, compression gzip. |
| **Endpoint / config** | Écoute sur le port 80 du conteneur `frontend` (mappé `3000:80` en prod). Proxy vers `http://api:8000`. |
| **Dépendance code** | `docker/nginx.conf` : configuration Nginx.<br>`docker/Dockerfile.frontend` (stage `production`) : `FROM nginx:alpine`, copie `docker/nginx.conf`, sert `frontend/dist`. |
| **Statut** | Intégué (image de production du frontend). |

---

## 11. Hugging Face (téléchargement des modèles Whisper — build-time)

| Champ | Détail |
|-------|--------|
| **Purpose** | Téléchargement des fichiers de modèles Whisper (`ggml-*.bin`) lors de la construction de l'image Docker `worker-heavy`. |
| **Endpoint / config** | `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-{WHISPER_MODEL}.bin` (via `curl` dans le Dockerfile). |
| **Dépendance code** | `docker/Dockerfile.api` (stage `worker-heavy`) : `RUN curl -L -o /app/models/whisper/ggml-${WHISPER_MODEL}.bin ...`. |
| **Statut** | Intégué (état build de l'image Docker). |

---

## 12. GitHub (source whisper.cpp — build-time)

| Champ | Détail |
|-------|--------|
| **Purpose** | Clonage et compilation de whisper.cpp (moteur STT local) lors de la construction de l'image Docker. |
| **Endpoint / config** | `https://github.com/ggerganov/whisper.cpp` (branche `v1.5.4`, `--depth 1`). |
| **Dépendance code** | `docker/Dockerfile.api` (stage `worker-heavy`) : `RUN git clone --branch v1.5.4 --depth 1 https://github.com/ggerganov/whisper.cpp /tmp/whisper.cpp ...`. |
| **Statut** | Intégué (état build de l'image Docker). |

---

## 13. Prometheus (métriques — configuré, pas encore exposé)

| Champ | Détail |
|-------|--------|
| **Purpose** | Exposition de métriques applicatives pour monitoring. |
| **Endpoint / config** | Port `METRICS_PORT` (défaut 9090), activé via `ENABLE_METRICS=true`. Pas d'endpoint `/metrics` visible dans `main.py` à ce jour. |
| **Variables d'environnement** | `ENABLE_METRICS`, `METRICS_PORT`. |
| **Dépendance code** | `backend/app/config.py` : champs `ENABLE_METRICS` / `METRICS_PORT`. Dépendance `prometheus-client==0.19.0`. |
| **Statut** | Configuré uniquement (dépendance installée, pas encore exposée par l'API). |

---

## 14. TTS (Text-to-Speech) — prévu, non implémenté

| Champ | Détail |
|-------|--------|
| **Purpose** | Lecture à haute voix des réponses de l'IA pour l'enfant (champ `enable_tts` présent dans les données enfant du frontend). |
| **Endpoint / config** | Aucun (non configuré). |
| **Dépendance code** | Aucun appel TTS dans le codebase. Le champ `enable_tts` est lu/storé (`frontend/src/services/api.ts`, `ChildCreateData`/`ChildUpdateData`) mais non utilisé. |
| **Statut** | Non intégré (roadmap Phase 3 : multimodal). À noter si une intégration TTS doit être ajoutée. |

---

## 15. NVIDIA build.nvidia.com (documentation / obtention de la clé)

| Champ | Détail |
|-------|--------|
| **Purpose** | Portail pour obtenir la clé API NVIDIA NIM requise par l'application. Mentionné uniquement dans la documentation. |
| **Endpoint / config** | https://build.nvidia.com/ (décrit dans `.env.example` et `README.md`). |
| **Dépendance code** | Aucune (documentation uniquement). |
| **Statut** | Référence documentaire uniquement. |

---

## Tableau récapitulatif des intégrations externes

| Intégration | Type | Endpoint / config | Dépendance code principale | Statut |
|-------------|------|-------------------|----------------------------|--------|
| NVIDIA NIM | API externe (LLM) | `https://integrate.api.nvidia.com/v1` + `NVIDIA_API_KEY` | `backend/app/services/nvidia_client.py` | Implémenté |
| PostgreSQL | Base de données | `postgresql+asyncpg://db:5432/...` | `backend/app/database.py` | Implémenté |
| Redis | Cache + broker | `redis://redis:6379/0` | `backend/app/workers/celery_app.py` | Implémenté |
| Celery | File d'attente | Sur Redis | `backend/app/workers/celery_app.py`, `tasks/` | Implémenté |
| SMTP | Email | `SMTP_HOST:SMTP_PORT` (ex. sendgrid.net:587) | `backend/app/workers/tasks/email.py` | Partiel (alertes uniquement) |
| Tesseract | OCR local | binaire `tesseract` (langues fra/eng) | `backend/app/workers/tasks/ocr.py` | Implémenté (worker) |
| Whisper.cpp | STT local | binaire `whisper-cli` + modèle ggml | `backend/app/workers/tasks/stt.py` | Implémenté (worker) |
| ffmpeg | Audio local | binaire `ffmpeg` | `backend/app/workers/tasks/stt.py` | Implémenté |
| Frontend ↔ Backend | API REST | `http://localhost:8000/api/v1` (Axios) | `frontend/src/services/api.ts` | Implémenté |
| Nginx | Reverse proxy | port 80 → `api:8000` | `docker/nginx.conf` | Implémenté (prod) |
| Hugging Face | Téléchargement modèle (build) | `huggingface.co/ggerganov/whisper.cpp` | `docker/Dockerfile.api` | Implémenté (build) |
| GitHub | Source whisper.cpp (build) | `github.com/ggerganov/whisper.cpp` | `docker/Dockerfile.api` | Implémenté (build) |
| Prometheus | Métriques | port 9090 | `backend/app/config.py` | Configuré uniquement |
| TTS | (prévu) | — | — | Non implémenté |
