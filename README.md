# Devoirs IA - Assistant Pédagogique Intelligent

Assistant IA éducatif pour enfants (6-15 ans) qui guide la résolution de devoirs sans jamais donner la réponse directe, avec multimodalité (photo, audio, texte), alertes parentales pour contenus dangereux, et déploiement Docker.

## 🎯 Vision

- **Pédagogie first** : IA socratique qui guide, fait réciter, valide les bonnes réponses
- **Sécurité intégrée** : Détection automatique contenus à risque → alertes parents temps réel
- **Multimodal** : Photo devoirs (OCR), Audio (STT/TTS), Texte
- **Déploiement simple** : `docker-compose up -d`

## 🏗️ Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│   Backend   │────▶│  NVIDIA NIM │
│  (React)    │     │  (FastAPI)  │     │   (LLM)     │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
         ┌─────────┐  ┌─────────┐  ┌─────────┐
         │  OCR    │  │  STT    │  │Moderation│
         │(Tesseract)│ │(Whisper)│  │ Service │
         └─────────┘  └─────────┘  └─────────┘
              │            │            │
              └────────────┼────────────┘
                           ▼
                    ┌─────────────┐
                    │  Database   │
                    │(PostgreSQL) │
                    └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  Alertes    │
                    │  Parents    │
                    └─────────────┘
```

## 🚀 Démarrage Rapide

### Prérequis
- Docker & Docker Compose
- Clé API NVIDIA (https://build.nvidia.com/)
- Python 3.12+ (pour développement local)

### Installation

```bash
# Cloner le repo
git clone <repo>
cd devoirs

# Configurer l'environnement
cp .env.example .env
# Éditer .env avec vos clés (voir section Variables d'environnement)

# Lancer en production
docker-compose up -d

# Ou en développement (hot reload)
docker-compose -f docker-compose.yml -f docker-compose.override.yml up

# Accéder
# Frontend: http://localhost:3000 (prod) / http://localhost:5173 (dev)
# API Docs: http://localhost:8000/docs
```

### Premier déploiement - Création de l'admin

Au **premier démarrage**, un compte administrateur est créé automatiquement via les variables d'environnement :

```bash
# 1. Configurer .env avec les variables ADMIN_*
# ADMIN_EMAIL=admin@votredomaine.com
# ADMIN_PASSWORD=VotreMotDePasseSecurise123!
# ADMIN_FULL_NAME="Administrateur Principal"

# 2. Lancer
docker-compose up -d

# 3. Vérifier les logs
docker-compose logs api
# ✅ Admin créé : admin@votredomaine.com (ID: xxxxx)
#    ⚠️  CHANGEZ LE MOT DE PASSE À LA PREMIÈRE CONNEXION !

# 4. Première connexion
# Aller sur http://localhost:3000/login
# Email: admin@votredomaine.com
# Mot de passe: Celui défini dans ADMIN_PASSWORD
# → Redirection automatique vers /first-login
# → Définir un nouveau mot de passe
# → Accès au dashboard admin
```

### Variables d'environnement critiques

```env
# -------------------------------------------
# Fournisseur IA (LLM) — OBLIGATOIRE
# -------------------------------------------
# Toute API compatible OpenAI : NVIDIA NIM, OpenRouter, Groq,
# Together, Mistral, Ollama/LM Studio local...
# Priorité : LLM_* ; repli automatique sur NVIDIA_* (hérité).
# Presets complets par fournisseur : voir .env.example
LLM_API_KEY=your_key_here
LLM_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b

# -------------------------------------------
# Base de données
# -------------------------------------------
POSTGRES_DB=devoirs
POSTGRES_USER=devoirs
POSTGRES_PASSWORD=secure_password

# -------------------------------------------
# Sécurité / Auth
# -------------------------------------------
JWT_SECRET=very_long_random_string    # openssl rand -hex 32
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# -------------------------------------------
# Admin Bootstrap (création auto 1er admin)
# -------------------------------------------
ADMIN_EMAIL=admin@votredomaine.com
ADMIN_PASSWORD=VotreMotDePasseSecurise123!  # Min 16 caractères
ADMIN_FULL_NAME="Administrateur Principal"
ADMIN_BOOTSTRAP_DISABLED=false

# -------------------------------------------
# Email / Alertes Parents (OBLIGATOIRE pour alertes)
# -------------------------------------------
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=your_smtp_key
ALERT_FROM_EMAIL=alertes@votredomaine.com

# -------------------------------------------
# Modération / OCR / STT
# -------------------------------------------
MODERATION_THRESHOLD=0.7
OCR_LANGUAGE=fra
WHISPER_MODEL=base
```

## 👑 Compte Admin & First-Login

### Flux de première connexion

1. **Bootstrap auto** : Au premier `docker-compose up`, l'API crée l'admin si `ADMIN_EMAIL` et `ADMIN_PASSWORD` sont définis
2. **Connexion** : L'admin se connecte avec le mot de passe initial
3. **Redirection forcée** : Si `must_change_password=true`, redirection automatique vers `/first-login`
4. **Rotation MDP** : Formulaire sécurisé (ancien MDP + nouveau MDP x2 + indicateur de force)
4. **Accès dashboard** : Après validation, redirection vers `/dashboard`

### Interface Admin (Dashboard)

L'onglet **Administration** (visible seulement pour `is_admin=true`) permet :
- ✅ **Valider** les comptes parents en attente (`is_verified=false` → `true`)
- ❌ **Rejeter** les comptes suspects (`is_active=false`)
- 👁️ **Voir** le détail (email, nom, date création, enfants)
- 🔧 **Promouvoir** un parent en admin
- 🗑️ **Supprimer** un compte (cascade : enfants, sessions, alertes)

### Workflow Validation Parents

```
Parent s'inscrit → is_verified=false
       ↓
Admin voit "En attente" dans onglet Administration
       ↓
Admin clique ✅ VALIDER
       ↓
Parent reçoit email "Compte validé !"
       ↓
Parent se connecte → Crée ses enfants → Génère liens /child/{id}
```

---

## 📁 Structure du Projet

```
devoirs/
├── .planning/              # Documentation GSD (PROJECT.md, REQUIREMENTS.md, ROADMAP.md)
├── backend/
│   ├── app/
│   │   ├── api/v1/         # Endpoints REST
│   │   ├── models/         # Modèles SQLAlchemy
│   │   ├── services/       # Logique métier (NVIDIA client, Agent pédagogique)
│   │   ├── workers/        # Tâches Celery (OCR, STT, Email, Modération)
│   │   └── prompts/        # Prompts système + few-shot
│   ├── alembic/            # Migrations DB
│   └── docker/Dockerfile.api
├── frontend/
│   ├── src/
│   │   ├── pages/          # Pages React (Parent + Enfant)
│   │   ├── components/     # Composants réutilisables
│   │   ├── contexts/       # Estado global (Auth, Enfants)
│   │   └── services/       # Client API
│   └── docker/Dockerfile.frontend
├── docker-compose.yml
└── .env.example
```

## 🎓 Fonctionnalités Pédagogiques

| Fonctionnalité | Description |
|----------------|-------------|
| **Guidage socratique** | Questions pour amener l'enfant à réfléchir |
| **Indices progressifs** | Aide graduelle si blocage |
| **Validation explicite** | "C'est exact ! Bravo !" quand réponse correcte |
| **Mode récitation** | Demande à l'enfant de reformuler à voix haute |
| **Fading guidance** | Moins d'aide si l'enfant réussit seul |
| **Refus hors périmètre** | "Je ne peux aider qu'avec les devoirs" |

## 🛡️ Sécurité & Alertes

Catégories détectées :
- 🔞 **Sexuel** - Contenu sexuel explicite
- 💊 **Drogues** - Consommation/procurement
- 🍺 **Alcool** - Consommation par mineur
- 😡 **Harcèlement** - Intimidation, cyberharcèlement
- 👊 **Violence** - Menaces, violence physique
- 😔 **Automutilation** - Idées suicidaires, auto-blessage
- ⚡ **Radicalisation** - Extrémisme
- ❓ **Autre** - Contenu inapproprié général

**Alertes** : Email temps réel aux parents + dashboard avec statut (nouveau/lu/résolu/faux positif)

## 📦 Déploiement Production

```bash
# Sur serveur (VPS recommandé: 8 vCPU, 32GB RAM)
docker-compose -f docker-compose.yml up -d

# Avec GPU pour Whisper/OCR local (optionnel)
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

### Monitoring
- Health checks: `/health` sur tous services
- Logs structurés JSON
- Métriques Prometheus sur port 9090

## 🧪 Tests

```bash
# Backend
cd backend
pytest --cov=app

# Frontend
cd frontend
npm run lint
# npm run test (à configurer)
```

## 🗺️ Roadmap (Phases)

| Phase | Focus | Durée |
|-------|-------|-------|
| 1 | Foundation (Docker, DB, Auth, NVIDIA client) | 1-2 sem |
| 2 | Core AI Loop (Prompt engineering, validation) | 2-3 sem |
| 3 | Multimodal (OCR, STT, pipeline unifié) | 2-3 sem |
| 4 | Safety & Alerts (Modération, emails, dashboard) | 1-2 sem |
| 5 | Child Frontend (PWA, caméra, micro, chat) | 2-3 sem |
| 6 | Parent Dashboard (Alertes, progression, stats) | 1-2 sem |
| 7 | Polish & Production (Tests, perf, docs) | 1-2 sem |

**Total estimé : 10-17 semaines**

## 📋 Exigences Clés (MVP)

- [ ] Enfant prend photo → OCR → IA guide résolution
- [ ] Enfant parle → STT → IA fait réciter / valide
- [ ] Contenu dangereux → Alerte parent email < 30s
- [ ] `docker-compose up -d` → Tout fonctionne
- [ ] Interface enfant simple (chat + photo + micro)
- [ ] Interface parent : alertes, historique, progression

## 🔧 Développement Local

### Prérequis
- Python 3.12 (requis pour pydantic-core)
- Node.js 20+
- PostgreSQL 16 (ou Docker pour DB)
- Redis 7 (ou Docker)

### Backend

```bash
cd backend

# Créer venv (recommandé)
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Installer dépendances
pip install -r requirements-dev.txt

# Configurer .env local
cp ../.env.example .env
# Éditer .env avec vos clés locales

# Lancer migrations
alembic upgrade head

# Lancer serveur dev (hot reload)
uvicorn app.main:app --reload --port 8000

# Lancer worker Celery (terminal séparé)
celery -A app.workers.celery_app worker --loglevel=info --concurrency=2

# Lancer worker heavy (OCR/STT)
celery -A app.workers.celery_app worker --loglevel=info --concurrency=1 -Q heavy
```

### Frontend

```bash
cd frontend

# Installer dépendances
npm install

# Configurer variables d'env
cp .env.example .env.local
# VITE_API_URL=http://localhost:8000

# Lancer dev server (hot reload + PWA)
npm run dev
# → http://localhost:5173
```

### Base de données & Redis (via Docker)

```bash
# Depuis la racine du projet
docker-compose up -d db redis

# Ou pour tout stack dev
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d
```

### Tests

```bash
# Backend
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing

# Tests spécifiques bootstrap
pytest tests/test_bootstrap_admin.py -v

# Frontend E2E (Playwright)
cd frontend
npx playwright install --with-deps chromium
npx playwright test

# Lint
cd backend && ruff check . && black --check . && mypy app/
cd frontend && npm run lint
```

### DB Migrations

```bash
cd backend

# Créer nouvelle migration
alembic revision --autogenerate -m "description"

# Appliquer migrations
alembic upgrade head

# Revenir en arrière
alembic downgrade -1

# Voir historique
alembic history
```

### Docker Build Local

```bash
# Build images
docker-compose build

# Build spécifique
docker-compose build api
docker-compose build frontend

# Lancer stack complète
docker-compose up -d

# Voir logs
docker-compose logs -f api
docker-compose logs -f frontend
```

## 📄 Licence

Projet personnel/éducatif - À définir selon usage.

## 🤝 Contribution

Ce projet est en développement actif. Issues et PRs bienvenues !

---

**Note** : Ce projet utilise l'API NVIDIA NIM. Assurez-vous d'avoir une clé valide et de respecter les conditions d'utilisation NVIDIA.