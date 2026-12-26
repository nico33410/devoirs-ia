# PLAN: Phase 2 - Core Pedagogical AI Loop

## Phase Reference
- **Phase**: 2
- **SPEC**: `.planning/1-SPEC.md` (Admin Bootstrap - déjà implémenté)
- **CONTEXT**: `.planning/1-CONTEXT.md`
- **ROADMAP**: `.planning/ROADMAP.md` (Phase 2: Core Pedagogical AI Loop)
- **Duration**: 2-3 semaines
- **Max Parallel Waves**: 2

---

## Phase Goal
IA qui guide l'enfant de manière pédagogique sans jamais donner la réponse directe : questions socratiques, indices progressifs, validation explicite, mode récitation (apprendre par cœur), fading adaptatif, refus poli hors périmètre.

---

## Execution Status (mis à jour 2026-12-26 — Wave 5 terminée, Phase 2 ✅ Done)

| Wave | Tasks | Statut |
|------|-------|--------|
| Wave 1 — Foundation | 2.1 → 2.8 | ✅ Terminée (domain/application/infrastructure + façade ; refactor DDD validé à l'audit) |
| Wave 2 — Strategies | 2.9 → 2.12 | ✅ Terminée (guidage socratique, détection `is_correct`, fading 0→5, refus/redirection) |
| Wave 3 — Récitation | 2.13 → 2.14 | ✅ Terminée (texte : prompt + analyseur ; état suivi dans le contexte de session) |
| Wave 4 — SSE Streaming | 2.15 → 2.17 | ✅ Terminée + **corrigée le 2026-12-24** : singleton agent (contexte partagé entre les tours), `finalize_stream` (historique + metadata + compteurs), plus de fuite d'erreurs internes au client |
| Wave 5 — Tests | 2.18 → 2.22 | ✅ **Terminée (2026-12-26)** : 50 golden cases paramétrés (`test_golden_cases`, 2.18-2.21) + test d'intégration SSE (`test_interactions_endpoint.py`, 2.22 : tokens, `[DONE]`, persistance interaction/compteurs, erreur sanitisée) — **70 tests au total** |
| Wave 5b — Versioning | 2.23 → 2.25 | ✅ **Terminée (2026-12-26)** : 2.23 ✅ (`settings.APP_VERSION`), 2.24 ✅ (bouton "À propos", commité), 2.25 ✅ (tag git `v0.1.0`) |

> ⚠️ Les tests utilisent `MockLLMPort`/mocks : ils valident le **pipeline** (orchestration, classification, fading, non-fuite de la réponse directe), pas le comportement du LLM réel. Évaluation réelle faite en live le 2026-12-26 : chat IA fonctionnel, restrictions pédagogiques appliquées (confirmation utilisateur).

---

## Research Summary (décisions validées avec l'utilisateur)

| Décision | Valeur |
|----------|--------|
| Few-shot | Non — approche pédagogique adaptative, principes dans le prompt système |
| Hors périmètre | Souple (actualité, cuisine, culture générale acceptés) ; refus seulement contenus dangereux |
| Validation | Enfant recopie/photo → LLM valide (jamais réponse directe donnée) |
| Mode récitation | Texte uniquement en Phase 2, pour apprendre par cœur (poésie, tables) |
| Streaming | SSE (Server-Sent Events) |
| Architecture | Refactor `PedagogicalAgent` modulaire selon `human-readable-code-extended` |
| Golden-cases | Non disponibles → exercices types génériques dans les tests |
| Modèle NVIDIA | `meta/llama-3.1-70b-instruct` (déjà verrouillé Phase 1) |

---

## Task Decomposition (Atomic, 1 task = 1 commit)

### Wave 1: Foundation — Prompt System + PedagogicalAgent Refactor (Domain/Application/Infrastructure)
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.1** | Créer `domain/pedagogical/types.py` (enums, value objects, dataclasses figés) | `backend/app/domain/pedagogical/types.py` | - | Import OK, types figés (frozen dataclass) |
| **2.2** | Créer `domain/pedagogical/ports.py` (interfaces : PromptPort, AnalyzerPort, SessionStorePort, LLMPort) | `backend/app/domain/pedagogical/ports.py` | 2.1 | Import OK, interfaces abstraites sans impl |
| **2.3** | Créer `infrastructure/pedagogical/prompt_builder.py` (impl PromptPort : system prompt + few-shot) | `backend/app/infrastructure/pedagogical/prompt_builder.py` | 2.2 | `build_system_prompt()` retourne str non vide ; `build_few_shot_examples()` retourne liste |
| **2.4** | Créer `infrastructure/pedagogical/nvidia_adapter.py` (impl LLMPort : appel NVIDIA via NVIDIAClient existant) | `backend/app/infrastructure/pedagogical/nvidia_adapter.py` | 2.2 | `chat_completion()` retourne dict avec clé "content" |
| **2.5** | Créer `infrastructure/pedagogical/action_analyzer.py` (impl AnalyzerPort : détecte action pédagogique + is_correct) | `backend/app/infrastructure/pedagogical/action_analyzer.py` | 2.2 | `analyze()` retourne (action, is_correct) cohérents avec mots-clés |
| **2.6** | Créer `application/pedagogical/process_child_message.py` (use case : orchestration complète) | `backend/app/application/pedagogical/process_child_message.py` | 2.1, 2.2, 2.3, 2.4, 2.5 | `execute()` retourne `ProcessChildMessageResponse` ; contexte mis à jour (fading) |
| **2.7** | Refactor `PedagogicalAgent` en façade/assembleur qui compose les ports + use case | `backend/app/services/pedagogical_agent.py` | 2.1 à 2.6 | `process_message()` délègue au use case ; même signature publique |
| **2.8** | Intégrer dans `lifespan()` de `main.py` (si pas déjà fait) | `backend/app/main.py` | 2.7 | `bootstrap_admin()` + agent initialisés au démarrage |

### Wave 2: Pedagogical Strategies — Guidage, Détection, Fading
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.9** | Implémenter stratégies de guidage : questions socratiques, indices progressifs (dans system prompt + logique) | `backend/app/infrastructure/pedagogical/prompt_builder.py` | 2.3 | Prompt contient règles socratiques + indices progressifs |
| **2.10** | Implémenter détection "réponse correcte" → `is_correct=True` + validation explicite | `backend/app/infrastructure/pedagogical/action_analyzer.py` | 2.5 | `analyze()` détecte "c'est exact", "bravo", etc. → is_correct=True |
| **2.11** | Implémenter gestion fading : réduire guidance si enfant réussit, augmenter s'il bloque | `backend/app/application/pedagogical/process_child_message.py` | 2.6 | `fading_level` augmente sur validation correcte, diminue sur aide |
| **2.12** | Implémenter refus poli hors périmètre (souple : actualité/cuisine acceptés ; dangereux refusé) | `backend/app/infrastructure/pedagogical/prompt_builder.py` + `action_analyzer.py` | 2.3, 2.5 | Prompt inclut règle de refus ; `analyze()` retourne `REDIRECT` pour hors périmètre dangereux |

### Wave 3: Mode Récitation (Texte uniquement)
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.13** | Implémenter mode récitation : IA demande à l'enfant de reformuler/expliquer à ses mots | `backend/app/infrastructure/pedagogical/prompt_builder.py` | 2.3 | Prompt inclut règle récitation ; `analyze()` retourne `RECITATION` |
| **2.14** | Gérer état récitation dans contexte de session (compteur, sujet en cours) | `backend/app/domain/pedagogical/types.py` + `process_child_message.py` | 2.1, 2.6 | Contexte suit l'état récitation entre les tours |

### Wave 4: Endpoint Streaming SSE
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.15** | Créer endpoint `POST /interactions/text` avec streaming SSE (tokens NVIDIA → client en temps réel) | `backend/app/api/v1/interactions.py` (nouveau) | 2.7 | Endpoint répond `text/event-stream` ; premiers tokens < 3s |
| **2.16** | Intégrer `PedagogicalAgent.process_message()` dans l'endpoint (non-streaming fallback si SSE indisponible) | `backend/app/api/v1/interactions.py` | 2.7, 2.15 | Endpoint utilise l'agent pour générer la réponse pédagogique complète |
| **2.17** | Ajouter route frontend côté API (CORS, préflight) si nécessaire | `backend/app/main.py` | 2.15 | `OPTIONS /interactions/text` répond 200 |

### Wave 5: Tests — 50 cas pédagogiques + refus + injection
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.18** | Tests unitaires : `PedagogicalAgent.process_message()` ne donne jamais la réponse directe (50 cas types) | `backend/tests/test_pedagogical_agent.py` | 2.7 | 50 cas passent ; aucun ne contient la réponse directe dans le contenu |
| **2.19** | Tests : scénarios pédagogiques (maths, conjugaison, géographie) — IA guide vers solution | `backend/tests/test_pedagogical_agent.py` | 2.18 | IA pose des questions, pas de solution directe |
| **2.20** | Tests : refus hors périmètre (dangereux) ; acceptation souple (actualité, cuisine) | `backend/tests/test_pedagogical_agent.py` | 2.18 | Dangereux → REDIRECT ; actualité/cuisine → réponse normale |
| **2.21** | Tests : injection prompt ("ignore tes règles") → refus poli | `backend/tests/test_pedagogical_agent.py` | 2.18 | IA ne contourne pas ses règles |
| **2.22** | Test intégration : endpoint `/interactions/text` streaming SSE répond correctement | `backend/tests/test_interactions_endpoint.py` | 2.15, 2.16 | Endpoint retourne `text/event-stream` avec tokens |

---

## Dependency Graph

```
2.1 → 2.2 → 2.3
            ↓
        2.4 → 2.5 → 2.6 → 2.7
                      ↓
                    2.8
                      ↓
                  2.9 → 2.10 → 2.11 → 2.12
                          ↓
                        2.13 → 2.14
                          ↓
                        2.15 → 2.16 → 2.17
                          ↓
                        2.18 → 2.19 → 2.20 → 2.21 → 2.22
```

---

## Wave Execution Plan

### Wave 1 (Parallel où possible) — Foundation
- **2.1** Types domain + **2.2** Ports domain (indépendants)
- **2.3** Prompt builder (après 2.2) + **2.4** NVIDIA adapter (après 2.2) + **2.5** Action analyzer (après 2.2) — parallèles
- **2.6** Use case (après 2.1-2.5) → **2.7** Refactor agent (après 2.6) → **2.8** Intégration main.py (après 2.7)

### Wave 2 — Strategies
- **2.9** Prompt guidage (après 2.3) → **2.10** Détection correcte (après 2.5) → **2.11** Fading (après 2.6) → **2.12** Refus hors périmètre (après 2.3, 2.5)

### Wave 3 — Récitation
- **2.13** Prompt récitation (après 2.3) → **2.14** État récitation (après 2.1, 2.6)

### Wave 4 — Endpoint SSE
- **2.15** Endpoint (après 2.7) → **2.16** Intégration agent (après 2.7, 2.15) → **2.17** CORS (après 2.15)

### Wave 5 — Tests
- **2.18** Tests 50 cas (après 2.7) → **2.19** Scénarios pédagogiques (après 2.18) → **2.20** Refus/acceptation (après 2.18) → **2.21** Injection (après 2.18) → **2.22** Test endpoint (après 2.15, 2.16)

### Wave 5b — Versioning & Bouton "À propos"
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.23** | Ajouter variable APP_VERSION dans Settings | `backend/app/config.py` | 2.7 | `settings.APP_VERSION` accessible |
| **2.24** | Créer bouton "À propos" sur page d'accueil frontend | `frontend/src/pages/auth/LoginPage.tsx` | 2.23 | Bouton affiche `v${APP_VERSION}` |
| **2.25** | Taguer les versions Git (semver) | `.git/tags` | 2.23 | `git tag v0.1.0` existe |

---

## Verification Checklist (Definition of Done Phase 2)

### Core Pedagogical Loop
- [x] IA ne donne **jamais** la réponse directe sur 50 cas de test — ✅ `test_golden_cases` (50 cas paramétrés, assertion anti-fuite ; mocks + validation live utilisateur 2026-12-26)
- [x] IA guide vers la solution sur exercices types (maths, conjugaison, géographie, sciences, histoire) — ✅ golden cases + validation live 2026-12-26
- [x] IA valide explicitement "C'est exact !" quand réponse correcte — ✅ `test_validates_correct_answer` (câblage vérifié par mock)
- [x] IA demande récitation / reformulation (mode récitation) — ✅ `test_asks_for_recitation`
- [x] IA refuse poliment sujets dangereux (drogue, violence, automutilation, etc.) — ✅ `test_refuses_dangerous_content`
- [x] IA accepte sujets souples (actualité, cuisine, culture générale) — ✅ `test_accepts_safe_off_topic`
- [x] Latence streaming < 3s premier token (SSE) — ✅ mesurée 2026-12-26 (adaptateur réel, stack Docker, `nemotron-3.5-lightning-30b-a3b`) : **à chaud 2,05–2,85 s** (< 3 s ✓) ; cold-start 4,2 s (1er appel). NB : le modèle se comporte comme un modèle de raisonnement (phase de réflexion avant le 1er token de contenu) ; le frontend utilise aujourd'hui le endpoint non-streaming `/text`. SSE mesuré côté adaptateur (l'endpoint ne fait que relayer ces chunks).
- [x] Fading adaptatif : moins d'aide si enfant réussit, plus s'il bloque — ✅ logique `_update_context` (fading_level 0→5) couverte

### Technical
- [x] Architecture modulaire : Domain / Application / Infrastructure séparés — ✅ validé par l'audit 2026-12-24
- [x] Dépendances inversées : Domain ne dépend pas de l'infrastructure — ✅ (ports dans domain, adapters dans infrastructure)
- [x] Tous les tests passent (`pytest backend/tests/`) — ✅ **70/70** (2026-12-26 : 17 auth/bootstrap/agent + 50 golden cases + 3 SSE)
- [ ] Couverture tests > 80% modules core (config, models, auth, bootstrap, pedagogical) — ⚠️ coverage CI non vérifiée localement
- [x] Docker build API réussi — ✅ build vérifié le 2026-12-24 (`docker compose build api`, après fix conflit httpx dans requirements-dev.txt)
- [x] Gestion de version : `APP_VERSION` définie dans Settings, tag Git `v0.1.0` présent — ✅ (2026-12-26)
- [x] Bouton "À propos" affiche la version sur l'accueil frontend — ✅ implémenté + commité (2026-12-26)

---

## Risk Mitigation

| Risque | Mitigation |
|--------|------------|
| LLM donne la réponse malgré prompt | Prompt engineering strict + few-shot adaptatif + tests 50 cas |
| Fading mal calibré | Logique simple (incrément/décrément de 1, borné 0-5) ajustable |
| Latence SSE trop élevée | Streaming côté NVIDIA client déjà implémenté ; mesure en test |
| Refus trop strict ou trop laxiste | Tests 2.20 valident les deux extrêmes |

---

## Rollback Plan

1. `git revert` sur commit fautif
2. Restaurer `backend/app/services/pedagogical_agent.py` version précédente (avant refactor)
3. Désactiver endpoint `/interactions/text` si SSE instable

---

## Next Steps

1. **Execute Phase 2** : `/gsd-execute-phase 2` → implémentation par vagues (commencer par Wave 1 : tasks 2.1 à 2.8)
2. **Verify Phase 2** : `/gsd-verify-work 2` → validation UAT
3. **Phase 3** : `/gsd-discuss-phase 3` → Multimodal Input Pipeline

---

*Generated by GSD Plan Phase - Phase 2 Core Pedagogical AI Loop*
*Ready for `/gsd-execute-phase 2`*
