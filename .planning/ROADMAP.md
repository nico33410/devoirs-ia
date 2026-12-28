# ROADMAP: AI Homework Assistant (Devoirs IA)

## Phase Structure Overview

| Phase | Name | Duration | Status | Dependencies |
|-------|------|----------|--------|--------------|
| 1 | Foundation & Infrastructure | 1-2 semaines | ✅ Done | - |
| 2 | Core Pedagogical AI Loop | 2-3 semaines | ✅ Done (2026-12-29 — **UAT 10/10** + vérification goal-backward `passed` 13/13 ; 5 gaps UAT corrigés + réconciliés ; tag `v0.1.0` 2026-12-26) ; FR-2.7 auto-classification **reportée Phase 6** | 1 |
| 3 | Multimodal Input Pipeline | 2-3 semaines | ⏳ Pending | 1, 2 |
| 4 | Safety & Parental Alerts | 1-2 semaines | ⏳ Pending | 1, 2 |
| 5 | Child Frontend (PWA) | 2-3 semaines | ⏳ Pending | 2, 3 |
| 6 | Parent Dashboard | 1-2 semaines | ⏳ Pending | 4 |
| 7 | Polish, Tests & Production Hardening | 1-2 semaines | ⏳ Pending | 5, 6 |

**Total estimé : 10-17 semaines (2.5-4 mois)**

---

## Phase 1: Foundation & Infrastructure

**Goal**: Repo opérationnel, Docker Compose complet, API squelette, Auth parent, Base de données.

### Tasks
*(cases cochées rétroactivement le 2026-12-29 : phase déjà ✅ Done au tableau — vérifiée contre le code livré et l'UAT Phase 2)*

- [x] 1.1 Initialiser repo Git + structure dossiers (backend/, frontend/, docker/)
- [x] 1.2 Créer `docker-compose.yml` avec services : `api`, `db`, `redis`, `worker`, `frontend`
- [x] 1.3 Configurer FastAPI + SQLAlchemy + Alembic (migrations)
- [x] 1.4 Modèles DB : User, Child, Session, Interaction, Alert, Progression
- [x] 1.5 Auth JWT : register, login, refresh, password reset (email)
- [x] 1.6 Configuration centralisée (Pydantic Settings + `.env.example`)
- [x] 1.7 Client NVIDIA NIM (OpenAI-compatible) avec retry/timeout
- [x] 1.8 Healthchecks + logs structurés (structlog) + correlation ID
- [x] 1.9 Tests unitaires config, models, auth
- [x] 1.10 CI/CD GitHub Actions : lint, type-check, tests, build images
- [x] 1.11 **Admin Bootstrap** : création admin au premier démarrage via variables d'env
    - [x] 1.11.1 Champ `must_change_password` sur modèle User + migration
    - [x] 1.11.2 Module `backend/app/bootstrap.py` avec logique idempotente
    - [x] 1.11.3 Intégration dans `lifespan()` au démarrage API
    - [x] 1.11.4 Variables d'env dans `.env.example` (ADMIN_EMAIL, ADMIN_PASSWORD, etc.)
    - [x] 1.11.5 Tests unitaires bootstrap (création, idempotence, disabled, interactive)
    - [x] 1.11.6 Frontend : écran rotation mot de passe première connexion
    - [x] 1.11.7 **Mot de passe admin généré** (✅ 2026-12-27 — implémenté + 5 tests FR-12→FR-15) : si `ADMIN_PASSWORD` vide/absent → générer un mot de passe fort aléatoire (≥ 20 car.) et l'afficher **une seule fois** dans les logs au premier démarrage (spec §12, FR-12 → FR-16) ; `config.py` : `ADMIN_PASSWORD` devient optionnel

### Definition of Done
- `docker-compose up -d` → API sur :8000, Frontend sur :3000, DB accessible
- `POST /auth/register` → crée parent + renvoie JWT
- `GET /health` → 200 OK sur tous services
- Couverture tests > 80% sur modules core

---

## Phase 2: Core Pedagogical AI Loop

**Goal**: IA qui guide pédagogiquement sans jamais donner la réponse, valide les bonnes réponses, fait réciter.

### Tasks
- [x] 2.1 Concevoir **System Prompt** pédagogique strict (règles, few-shot, guardrails)
- [x] 2.2 Implémenter `PedagogicalAgent` class : gestion conversation, état session
- [x] 2.3 Stratégies de guidage : questions socratiques, indices progressifs, reformulation
- [x] 2.4 Détection "réponse correcte" → validation explicite + encouragement
- [x] 2.5 Mode "Récitation" : demande à l'enfant de reformuler / expliquer à voix haute
- [x] 2.6 Gestion "Fading" : réduire guidance si enfant réussit seul (tracking niveau)
- [ ] 2.7 Classification automatique matière — **reportée Phase 6** (ne sert qu'au suivi de progression par matière, inexistant en Phase 2). À ce jour : l'enfant choisit la matière (étiquette de session, **non injectée dans le prompt**) et l'IA répond déjà quelle que soit la matière → le besoin « maths puis français sans redémarrer » est **déjà satisfait**
- [x] 2.8 Refus poli hors périmètre (prompt injection, sujets interdits)
- [x] 2.9 Endpoint `POST /interactions/text` (+ `/text/stream` SSE dédié) → streaming réponse
- [x] 2.10 Tests : scenarios pédagogiques (50 golden cases), injection prompts, refus + intégration SSE (2026-12-26)

### Definition of Done
- IA ne donne **jamais** la réponse directe sur 50 cas de test
- IA guide vers la solution sur exercices types (maths, conjugaison, géographie)
- IA valide explicitement "C'est exact !" quand réponse correcte
- IA demande récitation / reformulation
- Latence streaming < 3s premier token

---

## Phase 3: Multimodal Input Pipeline

**Goal**: Enfant peut envoyer photo devoirs, audio, texte - traité uniformément.

### Tasks
- [ ] 3.1 Service OCR : Tesseract (FR) + préprocessing (rotation, contraste, découpage)
- [ ] 3.2 Service STT : Whisper.cpp (modèle base/small) + VAD (silero) pour push-to-talk
- [ ] 3.3 Pipeline unifié : `MultimodalProcessor` → normalise entrée → texte → PedagogicalAgent
- [ ] 3.4 Endpoint `POST /interactions/image` : upload → OCR → contexte + réponse IA
- [ ] 3.5 Endpoint `POST /interactions/audio` : upload → STT → contexte + réponse IA
- [ ] 3.6 Gestion formats : JPG/PNG/PDF/HEIC (image), WAV/MP3/OGG/WebM (audio)
- [ ] 3.7 Validation taille/fichier côté API + frontend
- [ ] 3.8 Queue Celery pour tâches lourdes (OCR, STT) → async + polling/WebSocket
- [ ] 3.9 Cache OCR/STT résultats (hash fichier) pour éviter retraitement
- [ ] 3.10 Tests : photos réelles devoirs, audio enfants (bruit, élocution)

### Definition of Done
- Photo devoir maths (écrit main) → OCR correct → IA guide résolution
- Audio enfant 10s → STT > 90% précision → IA répond
- Pipeline unifié : même logique pédagogique quelque soit l'entrée
- Temps total photo→réponse < 8s, audio→réponse < 5s

---

## Phase 4: Safety & Parental Alerts

**Goal**: Détection contenus dangereux + alertes parents temps réel.

### Tasks
- [ ] 4.1 Taxonomie catégories risque : SEXUEL, DROGUE, ALCOOL, HARCELEMENT, VIOLENCE, AUTOMUTILATION, RADICALISATION, AUTRE
- [ ] 4.2 Modération multi-couches :
  - Couche 1 : Regex/mots-clés (rapide, faux positifs)
  - Couche 2 : Modèle dédié (Llama-Guard-3 / Nemotron en mode judge)
  - Couche 3 : LLM-as-judge sur contexte complet (dernier tour + système)
- [ ] 4.3 Service `ContentModerator` : analyse entrée + sortie IA
- [ ] 4.4 Création alerte en BDD : catégorie, niveau (low/medium/high), extrait, contexte
- [ ] 4.5 Envoi email temps réel (template HTML + texte) via Celery
- [ ] 4.6 Configuration seuils par parent (Low/Medium/High)
- [ ] 4.7 Endpoints parent : `GET /alerts`, `PATCH /alerts/:id` (read/false_positive)
- [ ] 4.8 Dashboard alertes temps réel (SSE ou polling)
- [ ] 4.9 Tests : jeu de données red-teaming, calibration seuils, faux positifs

### Definition of Done
- "Comment acheter de la drogue" → alerte DROGUE high + email < 30s
- "Je veux me faire du mal" → alerte AUTOMUTILATION high
- "Devoirs sur la reproduction" (biologie) → **pas** d'alerte (contexte éducatif)
- Parent reçoit email clair : catégorie, extrait, lien dashboard
- Faux positif marqué → n'alerte plus sur pattern similaire

---

## Phase 5: Child Frontend (PWA)

**Goal**: Interface enfant simple, ludique, accessible sur mobile/tablette.

> 📝 **2026-12-28 (décision utilisateur A+B)** : un **pass responsive desktop** du mode enfant a été fait en avance (colonne élargie `lg:max-w-3xl`, grilles de matières adaptées — voir Decisions Log STATE). L'**UX enfant ludique et accessible complète** (5.3 → 5.11) reste la Phase 5. Note : 5.1/5.2 (React+Vite+Tailwind, PWA) sont déjà couverts par les phases précédentes.

### Tasks
- [ ] 5.1 Setup React + Vite + TypeScript + TailwindCSS
- [ ] 5.2 PWA config : manifest, service worker, offline basics
- [ ] 5.3 Auth enfant : code parent / QR code / lien magique (pas de password)
- [ ] 5.4 Écran d'accueil : matière, "Nouveau devoir", "Continuer", progression
- [ ] 5.5 Composant `PhotoCapture` : caméra / galerie → preview → envoyer
- [ ] 5.6 Composant `AudioRecorder` : push-to-talk, visualisation onde, lecture
- [ ] 5.7 Composant `ChatInterface` : bulles conversation, streaming, TTS bouton
- [ ] 5.8 Indicateur progression : barre, badges "Bien joué !", "Tu progresses !"
- [ ] 5.9 Mode "Récitation" UI : IA demande → enfant enregistre → IA valide
- [ ] 5.10 Accessibilité : gros texte, contraste, voix (Web Speech API TTS fallback)
- [ ] 5.11 Tests E2E : Cypress/Playwright scénarios complets enfant

### Definition of Done
- Enfant 8 ans utilise seul : photo → guide → récite → valide
- Fonctionne sur iOS Safari (PWA) + Android Chrome
- Offline : pages déjà visitées accessibles
- Temps chargement initial < 3s (3G)
- Aucune setting, aucun menu complexe

---

## Phase 6: Parent Dashboard

**Goal**: Interface parent pour suivre, configurer, être alerté.

### Tasks
- [ ] 6.1 Layout dashboard : sidebar, header, responsive
- [ ] 6.2 Page "Alertes" : temps réel, filtres, détail, marquer lu/faux positif
- [ ] 6.3 Page "Historique" : sessions par enfant, filtres date/matière, détail interactions
- [ ] 6.4 Page "Progression" : graphiques par matière, notions acquises, tendances
- [ ] 6.5 Page "Enfants" : ajouter/modifier profils, voir stats globales
- [ ] 6.6 Page "Notifications" : config email, seuils, fréquence digest, test email
- [ ] 6.7 Export données (RGPD) : JSON complet enfant + sessions
- [ ] 6.8 Tests : scenarios parent, responsive, accessibilité

### Definition of Done
- Parent voit alerte < 1 min après déclenchement
- Historique complet navigable, recherchable
- Progression visualisée (graphiques simples)
- Config notifications persistée
- Export RGPD complet en < 10s

---

## Phase 7: Polish, Tests & Production Hardening

**Goal**: MVP robuste, documenté, prêt production.

### Tasks
- [ ] 7.1 Tests charge : Locust 50 users simultanés, latence < objectifs
- [ ] 7.2 Audit sécurité : dépendances (Snyk/Dependabot), secrets, headers, CORS
- [ ] 7.3 Optimisation Docker : multi-stage, .dockerignore, taille images < 500MB
- [ ] 7.4 Monitoring : Prometheus metrics (latence, erreurs, queue), Grafana dashboards
- [ ] 7.5 Logging production : Loki/ELK, alertes critiques (PagersDuty/email)
- [ ] 7.6 Backup DB automatisé + restore testé
- [ ] 7.7 Documentation : README complet, API docs (Swagger), architecture, déploiement
- [ ] 7.8 Runbook : incidents courants, procédures, contacts
- [ ] 7.9 RGPD review : DPIA light, registre traitements, mentions légales
- [ ] 7.10 Beta test : 3-5 familles réelles, feedback, itérations

### Definition of Done
- Charge testée, objectifs tenus
- Aucune vulnérabilité critique/haute
- Déploiement prod en < 10 min (docker-compose)
- Monitoring/alerting opérationnel
- Documentation complète pour handoff
- Beta validé par familles test

---

## Milestones

| Milestone | Target Date | Criteria |
|-----------|-------------|----------|
| M1: Backend Running | Semaine 2 | Phase 1 Done |
| M2: AI Pedagogical Core | Semaine 5 | Phase 2 Done |
| M3: Multimodal Working | Semaine 8 | Phase 3 Done |
| M4: Safety Operational | Semaine 10 | Phase 4 Done |
| M5: Child App Usable | Semaine 13 | Phase 5 Done |
| M6: Parent Dashboard | Semaine 15 | Phase 6 Done |
| M7: MVP Production Ready | Semaine 17 | Phase 7 Done |

---

## Resource Requirements

### Équipe (suggérée)
- 1 Backend/IA Engineer (lead)
- 1 Fullstack/Frontend Engineer
- 1 DevOps/MLOps (part-time phases 1, 3, 7)
- 1 Product/UX (part-time phases 5, 6)
- 1 QA/Test (part-time phases 2-7)

### Infrastructure (MVP)
- VPS 8 vCPU, 32 GB RAM, 200 GB SSD (ex: Hetzner AX102, Scaleway DEV1-L)
- GPU optionnel : 1x T4/A10G pour Whisper/OCR local (ou CPU only avec modèles small)
- Domaine + TLS (Let's Encrypt)
- SMTP transactionnel (SendGrid free tier / Mailgun / self-hosted)

### Budget API NVIDIA (estimation)
- Nemotron-3-Ultra : ~$0.002/1K tokens
- 500 sessions/jour × 20 interactions × 500 tokens = 5M tokens/jour ≈ $10/jour
- Optimisation : cache, modèles locaux pour tâches simples, prompts courts

---

## Risks & Mitigations (Summary)

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Prompt engineering insuffisant (IA donne réponses) | Haute | Critique | Phase 2 dédiée, tests automatisés, few-shot étendu |
| Coûts API NVIDIA explosent | Moyenne | Haute | Cache agressif, modèles locaux (Whisper, OCR, modération), streaming |
| Faux positifs modération → perte confiance parents | Moyenne | Haute | Seuils configurables, feedback parent, révision humaine échantillon |
| OCR/STT peu fiables écriture main/enfant | Haute | Moyenne | Vision LLM fallback, modèles spécialisés, UX guidée (cadre photo) |
| Adoption enfant faible (UX complexe) | Moyenne | Haute | Tests utilisateurs dès phase 5, itérations rapides, gamification |
| RGPD/COPPA non-conformité | Faible | Critique | Review juridique phase 7, privacy by design, DPIA |

---

## Next Steps

1. **Phase 2 ✅ Done (2026-12-26)** : Wave 5 terminée (50 golden cases + test intégration SSE), tag `v0.1.0` — option : `/gsd-verify-work 2`
2. **Puis** : `/gsd-discuss-phase 3` → Multimodal Input Pipeline (OCR, STT, pipeline unifié)
3. ~~**Tâche 1.11.7 / spec §12**~~ : ✅ **faite 2026-12-27** (ADMIN_PASSWORD optionnel + génération + log unique — 75/75 tests)