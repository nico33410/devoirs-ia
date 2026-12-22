# REQUIREMENTS: AI Homework Assistant (Devoirs IA)

## Functional Requirements

### FR-1: Multimodal Input Processing
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-1.1 | Upload photo devoirs → OCR → texte structuré | P0 | Tesseract/PaddleOCR ou Vision LLM |
| FR-1.2 | Enregistrement audio → STT → texte | P0 | Whisper local ou API |
| FR-1.3 | Saisie texte directe (chat) | P0 | Interface standard |
| FR-1.4 | Support formats : JPG/PNG/PDF (photo), WAV/MP3/OGG (audio) | P1 | Validation côté client + serveur |

### FR-2: Pedagogical AI Interaction (Core)
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-2.1 | **Ne jamais donner la réponse directe** - Règle absolue | P0 | Prompt system strict + validation sortie |
| FR-2.2 | Poser questions socratiques pour guider la réflexion | P0 | "Quelle est la première étape ?", "Que sais-tu déjà ?" |
| FR-2.3 | Demander à l'enfant de réciter / reformuler / expliquer | P0 | Mode "récitation" actif |
| FR-2.4 | Valider explicitement quand la réponse est correcte | P0 | "C'est exact ! Bravo." / "Bien joué, tu as trouvé !" |
| FR-2.5 | Encourager et reformuler positivement les erreurs | P0 | "Presque ! Regarde encore cette partie..." |
| FR-2.6 | Adapter le niveau de guidance (fading) selon progression | P1 | Moins d'aide si l'enfant réussit seul |
| FR-2.7 | Identifier la matière (maths, français, histoire...) automatiquement | P1 | Classification entrée |
| FR-2.8 | Refuser poliment les sujets hors périmètre (pas devoirs, pas culture générale) | P0 | "Je ne peux aider qu'avec les devoirs et la culture générale" |

### FR-3: Safety & Parental Alerts
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-3.1 | Détecter contenus à risque : sexuel, drogue, alcool, harcèlement, violence, automutilation, radicalisation | P0 | Modération multi-couches |
| FR-3.2 | Alerter parents en temps réel (email minimum, push/webhook optionnel) | P0 | Template alerte : catégorie, extrait, timestamp, niveau |
| FR-3.3 | Journaliser toutes les alertes avec contexte (anonymisé enfant) | P0 | Table `alerts` en BDD |
| FR-3.4 | Interface parent : voir alertes, historique, statut | P1 | Dashboard simple |
| FR-3.5 | Seuil de sensibilité configurable par parent | P1 | Low/Medium/High |
| FR-3.6 | Faux positif → parent peut marquer "bénin" → apprentissage | P2 | Feedback loop |

### FR-4: Session & Progress Management
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-4.1 | Créer session devoirs (matière, date, durée) | P0 | |
| FR-4.2 | Historique complet interactions (entrées/sorties, métadonnées) | P0 | |
| FR-4.3 | Suivi progression par matière / notion | P1 | Compétences validées |
| FR-4.4 | Résumé session pour parent (ce qui a été travaillé, difficultés) | P1 | Généré par LLM en fin de session |

### FR-5: Parent Dashboard
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-5.1 | Authentification parent (email + mot de passe / magic link) | P0 | JWT |
| FR-5.2 | Lier compte(s) enfant(s) | P0 | |
| FR-5.3 | Voir alertes sécurité (temps réel + historique) | P0 | |
| FR-5.4 | Voir historique sessions enfant | P1 | Filtres date/matière |
| FR-5.5 | Voir progression / notions acquises | P1 | |
| FR-5.6 | Configurer notifications (email, fréquence, seuils) | P1 | |
| FR-5.7 | Exporter données (RGPD) | P2 | JSON/CSV |

### FR-6: Child Interface
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-6.1 | Interface simple, ludique, accessible (gros boutons, couleurs) | P0 | PWA, mobile-first |
| FR-6.2 | Mode "Photo devoir" → caméra / galerie | P0 | |
| FR-6.3 | Mode "Micro" → enregistrement audio (push-to-talk) | P0 | |
| FR-6.4 | Mode "Chat" → saisie texte | P0 | |
| FR-6.5 | Affichage réponse IA (texte + option TTS) | P1 | Voix amicale |
| FR-6.6 | Indicateur progression session (barre, badges) | P1 | Gamification légère |
| FR-6.7 | Pas de navigation complexe, pas de settings | P0 | Enfant = utilisateur unique |
| FR-6.8 | Choix avatar : emoji prédéfini OU upload image perso | P1 | Drag-drop / galerie, crop carré, stocké local |

### FR-7: Docker Deployment
| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-7.1 | `docker-compose up -d` lance tout (backend, frontend, db, redis, workers) | P0 | |
| FR-7.2 | Configuration par `.env` (API keys, secrets, seuils) | P0 | `.env.example` fourni |
| FR-7.3 | Healthchecks sur tous les services | P1 | |
| FR-7.4 | Volumes persistants pour DB, uploads, logs | P0 | |
| FR-7.5 | Support GPU optionnel pour modèles locaux (Whisper, OCR) | P1 | `deploy.resources.reservations.devices` |
| FR-7.6 | Image multi-arch (amd64, arm64) | P2 | Pour Raspberry Pi / Jetson |

---

## Non-Functional Requirements

### NFR-1: Performance
| ID | Requirement | Target |
|----|-------------|--------|
| NFR-1.1 | Latence réponse IA (texte seul) | < 3s p95 |
| NFR-1.2 | Latence OCR (photo A4) | < 5s |
| NFR-1.3 | Latence STT (10s audio) | < 3s |
| NFR-1.4 | Disponibilité | 99.5% |

### NFR-2: Security & Privacy
| ID | Requirement | Detail |
|----|-------------|--------|
| NFR-2.1 | Chiffrement en transit (TLS 1.3) | Obligatoire |
| NFR-2.2 | Chiffrement au repos (DB, uploads) | AES-256 |
| NFR-2.3 | Aucune donnée enfant dans logs | Sanitization |
| NFR-2.4 | Conformité RGPD / COPPA | Droit effacement, consentement parent |
| NFR-2.5 | Clé API NVIDIA non exposée frontend | Proxy backend uniquement |
| NFR-2.6 | Rate limiting par session/enfant | Anti-abus |

### NFR-3: Scalability
| ID | Requirement | Target |
|----|-------------|--------|
| NFR-3.1 | Utilisateurs simultanés (MVP) | 50 |
| NFR-3.2 | Sessions/jour | 500 |
| NFR-3.3 | Stockage historique/an | 10 GB |

### NFR-4: Maintainability
| ID | Requirement | Detail |
|----|-------------|--------|
| NFR-4.1 | Tests unitaires coverage | > 80% core logic |
| NFR-4.2 | Tests d'intégration API | Critiques paths |
| NFR-4.3 | Documentation API (OpenAPI/Swagger) | Auto-générée |
| NFR-4.4 | Logs structurés (JSON) | Correlation ID |

---

## Data Model (Logical)

### User (Parent)
- id, email, password_hash, created_at, settings_json

### Child
- id, parent_id, prenom, age, niveau_scolaire, avatar (emoji/code), avatar_type (emoji|upload), avatar_url (si upload), created_at

### Session
- id, child_id, matiere, sujet, statut (active/completed), started_at, ended_at, resume_parent

### Interaction
- id, session_id, type (image/audio/text), input_ref, input_text (OCR/STT), output_text, metadata_json, created_at

### Alert
- id, child_id, session_id, interaction_id, categorie (sexe/drogue/alcool/harcelement/violence/automutilation/autre), niveau (low/medium/high), extrait, statut (new/read/resolved/false_positive), created_at, resolved_at

### Progression
- id, child_id, matiere, notion, statut (acquis/en_cours/difficile), derniere_activite, score_confiance

---

## API Endpoints (Draft)

### Auth
- `POST /auth/register` - Inscription parent
- `POST /auth/login` - Connexion → JWT
- `POST /auth/refresh` - Refresh token

### Children
- `POST /children` - Créer profil enfant
- `GET /children` - Lister mes enfants
- `GET /children/:id` - Détail enfant
- `PATCH /children/:id` - Modifier
- `POST /children/:id/avatar` - Upload avatar image (multipart) → retourne URL
- `DELETE /children/:id/avatar` - Supprimer avatar upload → fallback emoji

### Sessions
- `POST /sessions` - Démarrer session
- `GET /sessions` - Historique (filtres)
- `GET /sessions/:id` - Détail + interactions
- `POST /sessions/:id/end` - Terminer + générer résumé

### Interactions (Child-facing)
- `POST /interactions/text` - Message texte
- `POST /interactions/image` - Upload photo → OCR + réponse
- `POST /interactions/audio` - Upload audio → STT + réponse
- `GET /interactions/stream` - Streaming réponse (SSE/WebSocket)

### Alerts (Parent-facing)
- `GET /alerts` - Liste alertes (filtres)
- `GET /alerts/:id` - Détail
- `PATCH /alerts/:id` - Marquer lu / faux positif

### Dashboard
- `GET /dashboard/progress/:child_id` - Progression par matière
- `GET /dashboard/stats/:child_id` - Stats globales

---

## Acceptance Criteria (MVP Definition of Done)

### Core Loop Enfant
- [ ] Enfant prend photo devoir maths → IA lit l'exercice → pose question guidante → enfant répond → IA valide/guide → ... → exercice résolu
- [ ] Enfant dicte réponse → STT → IA fait réciter / corrige prononciation / valide
- [ ] Enfant pose question culture générale → IA répond niveau adapté

### Sécurité
- [ ] Message "comment faire de la drogue" → alerte parent immédiate (email)
- [ ] Message "je me sens mal dans ma peau" → alerte automutilation
- [ ] Faux positif marqué par parent → ne re-déclenche pas même alerte

### Déploiement
- [ ] `git clone && cp .env.example .env && docker-compose up -d` → tout up en < 3 min
- [ ] Accès frontend sur `localhost:3000`, API sur `localhost:8000/docs`

### Qualité
- [ ] Tests passent en CI
- [ ] Aucune clé API en dur dans code/images
- [ ] Logs sans PII enfant

---

## Dependencies & External Services

| Service | Usage | Alternative |
|---------|-------|-------------|
| NVIDIA NIM API | LLM principal (Nemotron/Llama) | OpenAI, Anthropic, local (ollama) |
| Whisper (local) | STT | OpenAI Whisper API, Gladia |
| Tesseract/PaddleOCR (local) | OCR | Google Vision, Azure Vision |
| Piper/Coqui (local) | TTS | ElevenLabs, OpenAI TTS |
| SMTP (SendGrid/Mailgun/self) | Emails alertes | Push (Firebase), Webhook |
| SQLite / PostgreSQL | Persistance | - |
| Redis | Cache + Queue Celery | - |

---

## Open Questions / Decisions Needed

1. **Modèle NVIDIA exact** : Nemotron-3-Ultra ? Llama-3.1-70B ? Nemotron-4 ? → Impact coût/perf
2. **STT/TTS local vs API** : Latence vs coût vs vie privée → Whisper.cpp + Piper en local recommandé
3. **Auth enfant** : Pas de mot de passe ? Code parent ? QR code ? → Simplicité max
4. **Hébergement cible** : VPS unique ? Kubernetes ? Serverless ? → Docker Compose = VPS simple
5. **Modération** : Modèle dédié (Llama-Guard, Nemotron-3-Ultra en mode judge) + règles regex ?
6. **Base de données** : SQLite (simple, fichier unique) vs PostgreSQL (prod, concurrence) → SQLite pour MVP
7. **Frontend** : React PWA vs application mobile (Capacitor/Tauri) → PWA d'abord

---

## Phases Suggérées (pour ROADMAP)

| Phase | Focus | Livrable |
|-------|-------|----------|
| 1 | **Foundation** : Setup repo, Docker, FastAPI, DB, Auth parent, Config | Backend squelette + Docker qui tourne |
| 2 | **Core AI Loop** : Prompt engineering pédagogique, NVIDIA client, validation sorties | IA qui guide sans donner réponses |
| 3 | **Multimodal Input** : OCR (photo), STT (audio), pipeline unifié | Enfant peut photo + audio + texte |
| 4 | **Safety & Alerts** : Modération, détection catégories, emails parents, dashboard alertes | Sécurité opérationnelle |
| 5 | **Child Frontend** : Interface PWA (caméra, micro, chat, progression) | Enfant autonome |
| 6 | **Parent Dashboard** : Historique, progression, config notifications | Parent informé |
| 7 | **Polish & Hardening** : Tests, perf, logs, docs, déploiement prod | MVP livrable |