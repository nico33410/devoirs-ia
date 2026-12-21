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
- Mode "Récitation" : Enfant doit reformuler/expliciter à voix haute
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
- **Phase** : 0 (Initialisation complète)
- **Next** : Phase 1 - Foundation & Infrastructure
- **Blockers** : Aucun
- **Questions ouvertes** :
  1. Modèle NVIDIA exact (Nemotron-3-Ultra vs Llama-3.1-70B vs Nemotron-4) ?
  2. Hébergement cible connu ? (VPS spécifique, cloud provider)
  3. Besoin TTS voix premium (ElevenLabs) ou local suffit ?
  4. Nombre d'enfants cibles simultanés pour dimensionnement ?

### Artifacts Created
- `.planning/PROJECT.md` - Vision, architecture, stack, critères succès
- `.planning/config.json` - Configuration workflow GSD
- `.planning/REQUIREMENTS.md` - Exigences fonctionnelles/non-fonctionnelles détaillées
- `.planning/ROADMAP.md` - 7 phases, 17 semaines, milestones, ressources
- `.planning/STATE.md` - Ce fichier (mémoire projet)

### Next Actions
1. Valider roadmap avec utilisateur
2. `/gsd-discuss-phase 1` - Clarifier approche technique Phase 1
3. `/gsd-plan-phase 1` - Plan détaillé tâches atomiques
4. `/gsd-execute-phase 1` - Implémentation