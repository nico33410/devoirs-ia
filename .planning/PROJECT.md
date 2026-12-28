# PROJECT: AI Homework Assistant (Devoirs IA)

## Vision
Un assistant IA éducatif qui aide les enfants à faire leurs devoirs de manière pédagogique (guidage, pas réponses toutes faites), avec multimodalité (photo, audio, texte), alertes parentales pour contenus dangereux, et déploiement Docker.

## Core Value Proposition
- **Pédagogie first** : L'IA guide la réflexion, fait réciter, valide les bonnes réponses, ne donne jamais la solution directe
- **Sécurité intégrée** : Détection automatique de contenus à risque (sexe, drogue, alcool, harcèlement, violence, automutilation) → alerte parents
- **Multimodal** : Photo de devoirs (OCR), audio (récitation, questions orales), texte
- **Déploiement simple** : Docker + docker-compose, configuration par variables d'environnement

## Target Users
- **Primaire** : Enfants 6-15 ans (devoirs scolaires)
- **Secondaire** : Parents (tableau de bord, alertes, suivi progression)

## Key Constraints & Requirements
| Contrainte | Détail |
|------------|--------|
| LLM Provider | NVIDIA API (Nemotron, Llama, etc. via NVIDIA NIM) |
| Modalité entrée | Image (devoirs), Audio (récitation), Texte |
| Modalité sortie | Texte (guidage), Audio (TTS optionnel) |
| Pédagogie | Socratique / guidage / validation / récitation |
| Sécurité | Content moderation + alertes parents (email/push/webhook) |
| Déploiement | Docker + docker-compose, single command |
| Persistance | Historique sessions, progression enfant, alertes |
| Langue | Français (principal), extensible |

## Tech Stack Preferences
- **Backend** : Python (FastAPI) - écosystème ML/AI riche
- **LLM Client** : OpenAI-compatible client pour NVIDIA NIM
- **OCR** : Tesseract / PaddleOCR / ou API vision LLM
- **Audio** : Whisper (STT) + piper/coqui (TTS) ou API
- **Content Moderation** : Modèle dédié + règles + LLM-as-judge
- **Database** : SQLite (simple) ou PostgreSQL (prod)
- **Queue** : Redis + Celery (tâches async : OCR, STT, alertes)
- **Frontend** : React + Vite (interface enfant + parent) ou Progressive Web App
- **Auth** : JWT, comptes parent/enfant liés

## Architecture High-Level
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│   Backend   │────▶│  NVIDIA NIM │
│  (React)    │     │  (FastAPI)  │     │   (LLM)     │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
         ┌─────────┐  ┌─────────┐  ┌─────────┐
         │  OCR    │  │  STT    │  │ Moderation│
         │ Service │  │ Service │  │ Service  │
         └─────────┘  └─────────┘  └─────────┘
              │            │            │
              └────────────┼────────────┘
                           ▼
                    ┌─────────────┐
                    │  Database   │
                    │ (SQLite/PG) │
                    └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  Alertes    │
                    │  Parents    │
                    └─────────────┘
```

## Success Criteria (MVP)
- [ ] Enfant prend photo → OCR → IA guide la résolution
- [ ] Enfant parle → STT → IA fait réciter / valide
- [ ] Contenu dangereux détecté → alerte parent (email minimum)
- [ ] Docker-compose up → tout fonctionne
- [ ] Interface enfant simple (chat + photo + micro)
- [ ] Interface parent : alertes, historique, progression

## Risks & Mitigations
| Risque | Mitigation |
|--------|------------|
| LLM donne la réponse malgré prompt | Prompt engineering strict + validation sortie + few-shot |
| Faux positifs modération | Seuils configurables, révision parent, apprentissage |
| Latence multimodale | Async queue, streaming réponse, modèles locaux légers |
| Coût API NVIDIA | Cache réponses, modèles locaux pour tâches simples |
| Adoption enfant | UX ludique, gamification, voix amicale |

## Out of Scope (v1)
- Multi-langues (focus FR)
- Appli mobile native (PWA suffit)
- Modèle fine-tuné (prompt engineering d'abord)
- Intégration école/LMS
- Paiement/abonnement

## Key Decisions

| Date | Décision | Issue de |
|------|----------|----------|
| 2026-12-28 | Variables `LLM_*` provider-neutral (fallback `NVIDIA_*`) ; modèle `nemotron-3.5-lightning-30b-a3b` | Phase 2 |
| 2026-12-28 | `LLM_MAX_TOKENS` défaut **3000** (validé A/B : 500 → bulles vides, 1500 → sur-réflexion sur réponses courtes) + `LLM_TEMPERATURE` configurable | Phase 2 (gap G-2-2) |
| 2026-12-28 | Timeout frontend dédié **120 s** sur les endpoints LLM + UI optimiste (message enfant affiché avant la réponse) | Phase 2 (gaps G-2-3/G-2-4) |
| 2026-12-28 | Réponse émotionnelle « ça ne va pas » : empathie → pause ludique (télé, livre, jeu) → **insister pour prévenir ses parents** (prompt, 3 sources synchronisées) | Phase 2 (gap G-2-5) |
| 2026-12-28 | Reset mot de passe : token **lié à l'email** (bcrypt, usage unique, expiration 1 h) — prouvé par tests + démo live croquée | Phase 1/2 (UAT test 9) |
| 2026-12-28 | **Streaming SSE frontend → Phase 5** (décision utilisateur) ; schémas/images maths → candidat Phase 3/5 ; FR-2.7 auto-classification → Phase 6 | UAT Phase 2 (deferred follow-ups) |

## References
- NVIDIA NIM API docs
- Pédagogie socratique / guidance fading
- Content moderation best practices (OpenAI, Perspective API)
- COPPA / RGPD enfants

---
*Last updated: 2026-12-29 after Phase 2 (UAT 10/10, vérification goal-backward passed 13/13)*