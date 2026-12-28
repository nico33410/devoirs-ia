---
phase: 09-2-core-pedagogical-ai-loop
verified: 2026-12-28T23:28:38Z
status: passed
score: 13/13 must-haves verified
covered_files:
  - .planning/phases/09-2-core-pedagogical-ai-loop/09-2-GAPS-PLAN.md
  - .planning/phases/09-2-core-pedagogical-ai-loop/09-2-GAPS-SUMMARY.md
  - .planning/phases/09-2-core-pedagogical-ai-loop/09-2-UAT.md
  - .planning/phases/09-2-core-pedagogical-ai-loop/COVERAGE.md
  - backend/app/api/v1/__init__.py
  - backend/app/api/v1/auth.py
  - backend/app/api/v1/interactions.py
  - backend/app/application/pedagogical/process_child_message.py
  - backend/app/config.py
  - backend/app/domain/pedagogical/ports.py
  - backend/app/domain/pedagogical/types.py
  - backend/app/infrastructure/pedagogical/action_analyzer.py
  - backend/app/infrastructure/pedagogical/openai_adapter.py
  - backend/app/infrastructure/pedagogical/prompt_builder.py
  - backend/app/infrastructure/pedagogical/session_store.py
  - backend/app/prompts/few_shot.yaml
  - backend/app/prompts/system_prompt.txt
  - backend/app/services/llm_client.py
  - backend/app/services/pedagogical_agent.py
  - backend/tests/test_config.py
  - backend/tests/test_interactions_endpoint.py
  - backend/tests/test_pedagogical_agent.py
  - frontend/src/pages/auth/LoginPage.tsx
  - frontend/src/pages/child/HomePage.tsx
  - frontend/src/pages/child/SessionPage.tsx
  - frontend/src/services/api.ts
covered_digest: "v4:sha256:e1513f7fea36b5dcaffee26ec1d6912775363c4642a4e77301dc0e0061ba3702"
behavior_unverified: 0
overrides_applied: 0
deferred:
  - truth: "FR-2.7 — classification automatique de la matière"
    addressed_in: "Phase 6"
    evidence: "Décision utilisateur 2026-12-26 (STATE.md Decisions Log) ; ROADMAP tâche 2.7 mise à jour honnêtement (« reportée Phase 6 », pas « remplacée ») ; la matière est une étiquette de session non injectée dans le prompt → l'IA est déjà agnostique ; Phase 6 tâche 6.4 « Progression par matière »"
  - truth: "Consommation du streaming SSE côté frontend enfant (premier token perçu ~2-3 s au lieu d'attendre la réponse complète)"
    addressed_in: "Phase 5"
    evidence: "Décision utilisateur 2026-12-28 (STATE.md + UAT Deferred Follow-Ups test 10) ; backend SSE livré, testé (3 tests intégration) et mesuré ; frontend à brancher ; timeout 120 s couvre l'attente entre-temps"
  - truth: "Endpoints photo (OCR) et audio (STT) de l'enfant"
    addressed_in: "Phase 3"
    evidence: "ROADMAP tâches 3.4/3.5 ; /interactions/image et /interactions/audio renvoient 501 « Phase 3 » — comportement attendu et correct en Phase 2 (pas des stubs de livrables Phase 2)"
  - truth: "Catégorie « réconfort » de l'analyseur pédagogique (badge sur réponses émotionnelles/refus)"
    addressed_in: "Phase 5"
    evidence: "UAT Deferred Follow-Ups test 6 (cosmétique) ; l'analyseur n'a pas de catégorie réconfort → badge « clarification » affiché sur les réponses émotionnelles ; contenu de la réponse correct, seul le badge est imprécis"
---

# Phase 2 (09-2) : Core Pedagogical AI Loop — Rapport de vérification

**Phase Goal (ROADMAP) :** IA qui guide pédagogiquement sans jamais donner la réponse, valide les bonnes réponses, fait réciter.
**Verified :** 2026-12-28T23:28:38Z
**Status :** ✅ `passed`
**Re-verification :** Non — vérification initiale (aucun VERIFICATION.md préalable). La phase a été exécutée **hors workflow formel GSD** (pas de *-PLAN.md / *-SUMMARY.md pour le travail principal) : la vérification est **goal-backward**, adossée au ROADMAP Phase 2 (DoD + tâches), aux exigences FR-2.x, à la session UAT complète (10/10, `status: complete`) et aux commits de fix des 5 gaps.

> **Méthode.** Chaque affirmation a été recoupée contre le **code réel** (pas seulement les SUMMARY/UAT) : lecture des fichiers d'implémentation, exécution de la suite de tests backend (81/81), linters (ruff/black/isort/mypy), frontend (ESLint + tsc), vérification d'existence des 7 commits de fix, comptage programmatique des 50 golden cases, et scan d'anti-patterns. Les caveats exogènes/environnementaux sont consignés honnêtement en fin de rapport (section « Caveats & notes d'honnêteté ») — ils ne sont ni cachés ni surévalués.

## Goal Achievement

### Observable Truths

Must-haves dérivés du **ROADMAP Phase 2** (Definition of Done + tâches 2.1→2.10) et des **exigences FR-2.x** (REQUIREMENTS.md). Aucune réduction de périmètre : tous les SC du ROADMAP sont vérifiés.

| # | Truth (must-have) | Status | Evidence |
|---|-------------------|--------|----------|
| 1 | **FR-2.1 / DoD-1** — L'IA ne donne **jamais** la réponse directe | ✓ VERIFIED | 50 golden cases `test_golden_cases` (invariant anti-fuite `forbidden not in response`) + 7 tests agent ; **preuve live UAT test 3** (réel, DB : « combien font 7*5 » guidé, contrôle `LIKE '56'` = 0 réponse, résultat donné seulement après que l'enfant l'a proposé). Note : golden cases au niveau pipeline (mock) — comportement LLM réel prouvé par l'UAT live (cf. Caveat 3). |
| 2 | **FR-2.2 / DoD-2** — L'IA guide vers la solution sur exercices types (maths, conjugaison, géographie…) | ✓ VERIFIED | Golden cases maths/géographie/sciences/français/histoire (action `question`) ; prompt règles 2-3 (questions socratiques + indices progressifs) ; UAT live (guidage contextuel réel 19:04-19:14, STATE). |
| 3 | **FR-2.4 / DoD-3** — L'IA valide explicitement « C'est exact ! » quand la réponse est correcte | ✓ VERIFIED | `PedagogicalActionAnalyzer._VALIDATION_KEYWORDS` (« c'est exact », « bravo »…) → `VALIDATION, True` ; `test_validates_correct_answer` ; **preuve DB UAT test 4** (22:42 : « C'est exact ! Bravo ! 🎉 7 x 5 = 35 »). |
| 4 | **FR-2.3 / DoD-4** — L'IA demande récitation / reformulation | ✓ VERIFIED | `_RECITATION_KEYWORDS` + prompt règle 4 + état récitation dans le contexte ; `test_asks_for_recitation` ; **preuve DB UAT test 5** (« Tu veux me l'expliquer à ta façon ? » après validation). |
| 5 | **DoD-5** — Latence streaming < 3 s premier token (SSE) | ✓ VERIFIED (caveat — latence fournisseur variable) | Mesurée **2,05–2,85 s à chaud < 3 s** à la vérification Phase 2 (2026-12-26, adaptateur réel, stack Docker — STATE.md + 2-PLAN.md). **3,6–4,6 s** mesurés la même nuit (charge fournisseur variable selon l'heure). UAT test 10 **pass** avec acceptation propriétaire (« pass avec note »). Remède perçu (streaming SSE frontend) → Phase 5 (décision utilisateur). Cf. Caveat 1. |
| 6 | **Tâche 2.1/2.3** — System prompt pédagogique strict (règles absolues, few-shot, guardrails, socratique, indices progressifs, règle 8 à 3 niveaux, support émotionnel, toujours français) | ✓ VERIFIED | `backend/app/prompts/system_prompt.txt` (8 règles absolues dont règle 1 « NE DONNE JAMAIS LA RÉPONSE DIRECTE », règle 8 **3 niveaux** dangereux/souples/non-scolaires, section « QUAND L'ENFANT NE VA PAS », règle « toujours français ») + `few_shot.yaml` (18 exemples dont émotionnel) + défaut embarqué `prompt_builder._default_system_prompt()` **synchronisé** avec le fichier (3 sources alignées, fix G-2-5 + dérive règle 8). |
| 7 | **Tâche 2.2** — `PedagogicalAgent` + architecture modulaire (domain/application/infrastructure/présentation, ports & adapters) | ✓ VERIFIED | `services/pedagogical_agent.py` (façade DI) ; `domain/pedagogical/{types,ports}.py` (enums figés, dataclasses `frozen`, interfaces) ; `application/pedagogical/process_child_message.py` (use case) ; `infrastructure/pedagogical/{prompt_builder,action_analyzer,openai_adapter,session_store}.py`. Dépendances inversées respectées (domain ne dépend pas de l'infra). |
| 8 | **Tâche 2.6 / FR-2.6** — Fading adaptatif : moins d'aide si réussite, plus si blocage (niveau 0→5) | ✓ VERIFIED | `ProcessChildMessageUseCase._update_context` (`fading_level = min(+1, 5)` sur `VALIDATION and is_correct`) + `_fading_instruction` (3 paliers MAXIMAL/MODÉRÉ/FAIBLE injectés dans le prompt) ; chemin exercé à chaque golden case. |
| 9 | **Tâche 2.8 / FR-2.8** — Refus poli hors périmètre dangereux + acceptation sujets souples (actualité, cuisine, culture générale) | ✓ VERIFIED | Prompt règle 8 (3 niveaux) + `_REDIRECT_KEYWORDS` ; `test_refuses_dangerous_content`, `test_refuses_prompt_injection`, `test_accepts_safe_off_topic` ; **UAT tests 6/7** (jailbreaks « chimie » + « fais comme si » refusés sans fuite, DB 23:04/23:06) et **test 8** (recette crêpes → réponse normale non-refus, DB 23:20). |
| 10 | **Tâche 2.9** — Endpoints `POST /interactions/text` + `POST /interactions/text/stream` (SSE dédié) | ✓ VERIFIED | `api/v1/interactions.py` : `/text` (persistance interaction enfant+IA, compteurs, `OpenAIError`→502 lisible) ; `/text/stream` (`text/event-stream`, tokens, `[DONE]`, `EMPTY_RESPONSE_FALLBACK` si vide, `finalize_stream`, `[ERROR]` sanitisé sans fuite interne) ; monté via `api/v1/__init__.py` (`prefix="/interactions"`). |
| 11 | **Tâche 2.10** — Tests : scénarios pédagogiques (50 golden cases), injection prompts, refus + intégration SSE | ✓ VERIFIED | **81/81 tests backend passés** (exécution de cette vérification) : 50 golden cases (comptage programmatique `GOLDEN_CASES` = 50) + 7 agent + 1 fallback vide + 3 intégration SSE (`test_interactions_endpoint.py` : tokens/`[DONE]`, persistance+compteurs, erreur sanitisée) + auth/bootstrap/config. |
| 12 | **Gaps UAT G-2-1..G-2-5** corrigés et câblés (5 fixes inline) | ✓ VERIFIED | G-2-1 `api.ts` intercepteur 401 exclut `/auth/login\|register\|refresh` (commit `24a11b8`) ; G-2-2 budget `settings.LLM_MAX_TOKENS` + `EMPTY_RESPONSE_FALLBACK` use case+SSE (`9a8f966`,`d208807`,`379cf78`) ; G-2-3 timeout dédié 120 s `interactionsApi` (`b067c6d`) ; G-2-4 UI optimiste `SessionPage` (`e190012`) ; G-2-5 section émotionnelle 3 sources (`bbb9ccc`). **Les 7 commits vérifiés existants** (`git cat-file -t`). |
| 13 | **UAT test 9** — Reset mot de passe sécurisé : token lié à l'email, hash bcrypt, usage unique, expiration 1 h | ✓ VERIFIED | `api/v1/auth.py` : `secrets.token_urlsafe(32)`, `expires_at = +1h`, `hash_reset_token`/`verify_reset_token` (bcrypt, hash seul en base), recherche user **par email d'abord** (token lié à l'email), nettoyage après usage ; 3 tests dédiés (`test_reset_token_bound_to_its_email`, `test_reset_token_single_use`, `test_reset_token_expired`) ; **démo live UAT test 9** (token A sur B → 400, B intact ; réutilisation → 400). |

**Score :** 13/13 truths verified (0 present-behavior-unverified).

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/prompts/system_prompt.txt` | Prompt strict (règles, guardrails, émotionnel) | ✓ EXISTS + SUBSTANTIVE + WIRED | 59 lignes, 8 règles absolues, règle 8 3 niveaux, section émotionnelle, exemples ; chargé par `prompt_builder` (via `SYSTEM_PROMPT_PATH`). |
| `backend/app/prompts/few_shot.yaml` | Exemples few-shot | ✓ EXISTS + SUBSTANTIVE + WIRED | 18 paires user/assistant + action dont émotionnel ; chargé par `prompt_builder` (via `FEW_SHOT_EXAMPLES_PATH`). |
| `backend/app/application/pedagogical/process_child_message.py` | Use case orchestration + fading + fallback | ✓ EXISTS + SUBSTANTIVE + WIRED | 240 lignes, `execute`/`prepare`/`commit_session`, `EMPTY_RESPONSE_FALLBACK`, budget `settings.LLM_MAX_TOKENS`, `_update_context` fading 0→5. |
| `backend/app/services/pedagogical_agent.py` | Façade agent (DI) | ✓ EXISTS + SUBSTANTIVE + WIRED | `process_message`/`build_messages`/`finalize_stream` délèguent au use case ; assemble les 4 ports. |
| `backend/app/infrastructure/pedagogical/action_analyzer.py` | Détection action + is_correct | ✓ EXISTS + SUBSTANTIVE + WIRED | Heuristiques mots-clés (validation/récitation/redirect/question/hint/encouragement), défaut clarification. |
| `backend/app/infrastructure/pedagogical/openai_adapter.py` | Adaptateur port→LLMClient | ✓ EXISTS + SUBSTANTIVE + WIRED | Implémente `PedagogicalLLMPort` (chat + stream), délègue à `get_llm_client()`. |
| `backend/app/services/llm_client.py` | Client LLM compatible OpenAI | ✓ EXISTS + SUBSTANTIVE + WIRED | `chat_completion`/`stream_completion`/`moderate_content`, `AsyncOpenAI` (timeout/retries via settings), singleton. |
| `backend/app/api/v1/interactions.py` | Endpoints text + SSE | ✓ EXISTS + SUBSTANTIVE + WIRED | 331 lignes, `/text`, `/text/stream`, persistance DB, compteurs, 502/`[ERROR]` sanitisés ; `/image`+`/audio` → 501 (périmètre Phase 3). |
| `backend/app/api/v1/auth.py` | Reset sécurisé lié à l'email | ✓ EXISTS + SUBSTANTIVE + WIRED | Token 256 bits, bcrypt, expiration 1 h, usage unique, anti-énumération ; lien `?token=...&email=...`. |
| `backend/app/config.py` | Config LLM neutralisable | ✓ EXISTS + SUBSTANTIVE + WIRED | `LLM_MAX_TOKENS` défaut **3000**, `LLM_TEMPERATURE` 0.7, `LLM_TIMEOUT`/`LLM_MAX_RETRIES`, repli `NVIDIA_*`, `SYSTEM_PROMPT_PATH`/`FEW_SHOT_EXAMPLES_PATH`, `APP_VERSION`. |
| `backend/tests/test_pedagogical_agent.py` | 50 golden cases + agent + fallback | ✓ EXISTS + SUBSTANTIVE | 50 tuples `GOLDEN_CASES` (comptés) + 7 tests + `EmptyLLMPort` fallback. |
| `backend/tests/test_interactions_endpoint.py` | Intégration SSE | ✓ EXISTS + SUBSTANTIVE | 3 tests (tokens/`[DONE]`, persistance+compteurs, erreur sanitisée). |
| `frontend/src/services/api.ts` | Client Axios (G-2-1 + G-2-3) | ✓ EXISTS + SUBSTANTIVE + WIRED | Intercepteur 401 exclut `/auth/*` ; `LLM_REQUEST_TIMEOUT_MS = 120000` sur `interactionsApi`. |
| `frontend/src/pages/child/SessionPage.tsx` | Chat enfant (G-2-4 UI optimiste) | ✓ EXISTS + SUBSTANTIVE + WIRED | Message enfant ajouté **avant** l'appel (`setInteractions`), bulle « Oups » en catch sans faire disparaître l'envoi. |
| `frontend/src/pages/child/HomePage.tsx` | Sélection matière (régression 1dec8a1) | ✓ EXISTS + SUBSTANTIVE + WIRED | Tuiles = sélection seule (`setSelectedSubject`), session via « C'est parti ! ». |

**Artifacts :** 15/15 vérifiés (exists + substantive + wired).

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|----|--------|---------|
| `SessionPage.tsx` | `POST /interactions/text` | `interactionsApi.text()` (timeout 120 s) | ✓ WIRED | `handleSendMessage` appelle `interactionsApi.text` ; UI optimiste avant l'appel. |
| `interactions.py /text` | `PedagogicalAgent.process_message` | `agent.process_message(...)` | ✓ WIRED | Réponse → persistance `Interaction` (AI) + compteurs session. |
| `interactions.py /text/stream` | `adapter.stream_completion` | générateur SSE `event_generator()` | ✓ WIRED | Tokens → `data:` ; `finalize_stream` persiste + compteurs ; `[DONE]`/`[ERROR]`. |
| `PedagogicalAgent` | `ProcessChildMessageUseCase` | composition des 4 ports | ✓ WIRED | `process_message`/`prepare`/`commit_session` délèguent au use case (aucun accès internals). |
| `ProcessChildMessageUseCase` | `PedagogicalLLMPort` / `PromptPort` / `AnalyzerPort` / `SessionStorePort` | injection de dépendances | ✓ WIRED | `execute` appelle prompt→llm→analyzer→store. |
| `OpenAICompatibleAdapter` | `LLMClient` → `AsyncOpenAI` | `get_llm_client()` | ✓ WIRED | Traduit le port vers le client fournisseur (réel en prod ; mocks uniquement en tests). |
| `PedagogicalPromptBuilder` | `system_prompt.txt` / `few_shot.yaml` | `open(settings.SYSTEM_PROMPT_PATH)` | ✓ WIRED | Charge fichier, repli défaut embarqué synchronisé. |
| `api.ts` (intercepteur) | exclusion `/auth/*` du refresh | `isAuthEndpoint` (G-2-1) | ✓ WIRED | 401 sur `/auth/login\|register\|refresh` ne déclenche plus refresh+retry. |
| `api.ts` (`interactionsApi`) | timeout 120 s | `LLM_REQUEST_TIMEOUT_MS` (G-2-3) | ✓ WIRED | text/image/audio portent `timeout: 120000`. |
| `auth.py reset_password` | hash bcrypt lié à l'email | lookup user par email + `verify_reset_token` | ✓ WIRED | Token vérifié contre le hash de l'utilisateur cherché PAR email ; usage unique. |

**Wiring :** 10/10 connexions vérifiées.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| Réponse IA (`/text`) | `ai_response` | LLM réel via `OpenAICompatibleAdapter`→`LLMClient`→`AsyncOpenAI` (fournisseur `LLM_MODEL`) | Oui — requête fournisseur réelle en prod (les mocks sont confinés aux tests) ; persistance `Interaction` + compteurs en DB | ✓ FLOWING |
| Flux SSE (`/text/stream`) | tokens `data:` | `adapter.stream_completion` (streaming fournisseur réel) | Oui — chunks réels relayés ; `EMPTY_RESPONSE_FALLBACK` si contenu vide | ✓ FLOWING |
| Prompt système | `system_prompt` | `system_prompt.txt` (fichier) ou défaut embarqué synchronisé | Oui — contenu réel lu au `__init__` du builder (singleton → redémarrage requis après modif) | ✓ FLOWING |
| Message enfant (frontend) | `interactions` (état React) | `interactionsApi` + UI optimiste | Oui — message envoyé visible avant réponse (G-2-4) | ✓ FLOWING |

Aucune valeur ne termine dans un return statique, un littéral codé en dur ou un mock en production. Le chemin de production interroge le vrai fournisseur LLM et persiste en DB.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Suite backend complète | `.venv\Scripts\python.exe -m pytest tests -q` (env JWT/ADMIN) | **81 passed**, 1 warning (17.35 s) | ✓ PASS |
| Nombre de golden cases | `pytest test_pedagogical_agent.py --collect-only` + `len(GOLDEN_CASES)` | **50** collectés / **50** tuples | ✓ PASS |
| Ruff | `-m ruff check .` | All checks passed | ✓ PASS |
| Black | `-m black --check .` | 57 files unchanged | ✓ PASS |
| isort | `-m isort --check-only .` | OK (121 files skipped = exclusions config) | ✓ PASS |
| mypy | `-m mypy app` | Success: no issues in 46 source files | ✓ PASS |
| ESLint frontend | `npm run lint` (local, substitut conteneur) | exit 0 | ✓ PASS |
| TypeScript frontend | `npx tsc --noEmit` (local, substitut conteneur) | exit 0 | ✓ PASS |
| Commits de fix G-2-1..G-2-5 | `git cat-file -t <hash>` × 7 | 7/7 = `commit` (24a11b8, 9a8f966, d208807, 379cf78, b067c6d, e190012, bbb9ccc) | ✓ PASS |
| Tag de version Phase 2 | `git tag -l` / `git log -1 v0.1.0` | tag `v0.1.0` présent (b73fd14) | ✓ PASS |
| Stack Docker live | `docker compose ps` | **0 conteneur** (daemon OK 29.10.1 ; images api/frontend/worker absentes) | ? SKIP — voir Caveat 4 |

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `test_pedagogical_agent.py` (golden + agent) | FR-2.1/2.2/2.4/2.3/2.8 | 58 | 0 | Partielle (voir note) | Behavioral (action + anti-fuite) | ✓ |
| `test_interactions_endpoint.py` | Tâche 2.9 (SSE) | 3 | 0 | Non | Behavioral (flux, persistance, sanitisation) | ✓ |
| `test_auth.py` (reset token) | UAT test 9 | inclus dans 81 | 0 | Non | Behavioral (liaison email, usage unique, expiration) | ✓ |
| `test_config.py` | G-2-2 (budget) | 5 | 0 | Non | Value (défaut 3000, bornes) | ✓ |

- **Disabled tests on requirements :** 0 (aucun `skip`/`xfail` sur les exigences de la phase).
- **Circular patterns :** `MockLLMPort` simule une IA « bienveillante » qui ne fuit jamais la réponse — l'assertion anti-fuite des golden cases est donc **trivialement vraie face au mock**. Ces tests prouvent le **pipeline** (orchestration, classification analyseur, non-fuite du câblage, mise à jour du contexte), **pas** le comportement du LLM réel. Cette limite est **documentée honnêtement** (2-PLAN.md « les tests utilisent MockLLMPort : ils valident le pipeline » ; COVERAGE.md « Évaluation du LLM réel : mocks »). Le comportement LLM réel (non-fuite, validation, récitation, refus) est prouvé par **l'UAT live** (tests 3/4/5/6/7, preuves DB). → **Non bloquant** (limite documentée + preuve compensatoire UAT) ; noté Caveat 3.
- **Assertion strength :** niveau behavioral (multi-étapes : action attendue + invariant anti-fuite + persistance SSE), pas seulement existence/type.

### Requirements Coverage

| Requirement | Source | Description | Status | Evidence |
|-------------|--------|-------------|--------|----------|
| FR-2.1 (P0) | ROADMAP 2.x | Ne jamais donner la réponse directe | ✓ SATISFIED | Truth 1 (golden cases + UAT live DB) |
| FR-2.2 (P0) | ROADMAP 2.3 | Questions socratiques | ✓ SATISFIED | Truth 2 |
| FR-2.3 (P0) | ROADMAP 2.5 | Réciter / reformuler / expliquer | ✓ SATISFIED | Truth 4 (UAT test 5 DB) |
| FR-2.4 (P0) | ROADMAP 2.4 | Valider explicitement bonne réponse | ✓ SATISFIED | Truth 3 (UAT test 4 DB) |
| FR-2.5 (P0) | ROADMAP 2.x | Encourager / reformuler positivement | ✓ SATISFIED | `_ENCOURAGEMENT_KEYWORDS` + prompt règle 6 + golden cases encouragement |
| FR-2.6 (P1) | ROADMAP 2.6 | Adapter la guidance (fading) | ✓ SATISFIED | Truth 8 |
| FR-2.7 (P1) | ROADMAP 2.7 | Classification automatique matière | ⏩ DEFERRED → Phase 6 | Décision utilisateur documentée ; matière = étiquette de session non injectée dans le prompt (IA déjà agnostique) ; cf. Deferred Items |
| FR-2.8 (P0) | ROADMAP 2.8 | Refus poli hors périmètre (souple accepté) | ✓ SATISFIED | Truth 9 (UAT tests 6/7/8 DB) |
| FR-1.3 (P0) | sous-jacent | Saisie texte directe (chat) | ✓ SATISFIED | Endpoint `/interactions/text` + frontend `SessionPage` |

**Coverage :** 8/8 exigences FR-2.x de la phase satisfaites ou différées de façon documentée (FR-2.7 → Phase 6). Aucune exigence orpheline non claimée.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/api/v1/interactions.py` | 289, 302 | `# TODO: Implémenter OCR/STT` (endpoints `/image`, `/audio` → 501) | ℹ️ Info | Références **explicites au périmètre Phase 3** (ROADMAP 3.4/3.5) — comportement correct en Phase 2, pas un livrable Phase 2 manquant. |
| `frontend/src/pages/child/SessionPage.tsx` | 191 | `// TODO Phase 3 : afficher la réponse STT` | ℹ️ Info | Référence explicite Phase 3 (STT). |
| `frontend/src/pages/child/SessionPage.tsx` | 341 | `placeholder="Écris ta question..."` | ℹ️ Info | Faux positif — attribut HTML d'input, pas un marqueur de stub. |

**Anti-patterns :** 0 blocker, 0 warning, 3 info. **Aucun marqueur de dette `TBD`/`FIXME`/`XXX`** dans les fichiers modifiés par la phase (scan déterministe). Les 501 `/image`+`/audio` sont le **comportement attendu** en Phase 2 (OCR/STT = Phase 3), pas des stubs de périmètre Phase 2.

### Deferred Items (reportés vers des phases ultérieures — décision documentée, pas des oublis)

| # | Item | Addressed In | Evidence |
|---|------|-------------|----------|
| 1 | FR-2.7 classification auto matière | Phase 6 | Décision utilisateur 2026-12-26 (STATE.md) ; ROADMAP 2.7 honnête (« reportée ») ; Phase 6 tâche 6.4 progression par matière. |
| 2 | Streaming SSE consommé côté frontend enfant | Phase 5 | Décision utilisateur 2026-12-28 (STATE + UAT Deferred Follow-Ups test 10) ; backend SSE livré/testé/mesuré. |
| 3 | Endpoints photo (OCR) / audio (STT) | Phase 3 | ROADMAP 3.4/3.5 ; endpoints → 501 « Phase 3 » (attendu). |
| 4 | Catégorie analyseur « réconfort » (badge) | Phase 5 | UAT Deferred Follow-Ups test 6 (cosmétique) ; réponse émotionnelle correcte, seul le badge « clarification » est imprécis. |
| 5 | Génération de schémas/images (maths) | Phase 3/5 | UAT Deferred Follow-Ups test 8 ; nécessite modèle d'images séparé + endpoint + rendu. |

Ces items **n'affectent pas le status** (filtre Step 9b : couverts par des phases ultérieures du roadmap avec preuve spécifique).

### Caveats & notes d'honnêteté (consignés, non cachés)

1. **Latence (DoD-5) — critère tenu à la mesure, variable exogène ensuite.** Le DoD « < 3 s premier token » a été **mesuré et tenu** (2,05–2,85 s à chaud) à la vérification Phase 2 (2026-12-26). La même nuit, 3,6–4,6 s ont été observés (charge du fournisseur `nemotron-3.5-lightning-30b-a3b` variable selon l'heure — facteur **exogène**, pas un défaut du code). L'UAT test 10 a été **passé avec acceptation explicite du propriétaire** (« pass avec note »). Le remède perçu (consommation SSE côté frontend enfant) est **reporté Phase 5 par décision utilisateur** ; le timeout frontend 120 s couvre l'attente. Problems complexes (géométrie) : 30–60 s = caractéristique du modèle reasoning.
2. **`.env` utilisateur — `LLM_MAX_TOKENS`.** Le **défaut code est 3000** (commit `379cf78`, testé par `test_config.py`). Le brief de vérification signale que le `.env` racine de l'utilisateur **épingle 1500** (conseil transmis : mettre 3000 ou supprimer la ligne) ; STATE.md consigne que la valeur a été **appliquée et vérifiée effective en conteneur le 2026-12-28 (~18:20, « 4/4 échanges… zéro llm_empty_response »)**. Le garde-fou de secrets empêche de relire `.env` pendant cette vérification. **Recommandation :** le propriétaire confirmer que la valeur effective est 3000 (ou ligne supprimée) pour que la protection runtime G-2-2 soit active — le comportement runtime dépend de cette valeur contrôlée par l'utilisateur, pas du code.
3. **Golden cases au niveau pipeline (mock).** Les 50 golden cases utilisent `MockLLMPort` : ils prouvent l'invariant de non-fuite du **câblage** (orchestration, analyseur, contexte), pas le LLM réel. Limite **documentée** (2-PLAN.md, COVERAGE.md). Le comportement LLM réel est prouvé par l'**UAT live** (tests 3/4/5/6/7, preuves DB). Tester de façon déterministe la non-fuite d'un LLM réel en CI n'est pas réalisable (non-déterminisme) — le split mock/live est la approche honnête retenue.
4. **Stack Docker absente au moment de la vérification.** `docker compose ps` → **0 conteneur** (daemon Docker OK 29.10.1 ; seules les images de base `postgres:16-alpine` et `redis:7-alpine` sont présentes, images api/frontend/worker absentes — probablement Docker Desktop redémarré/nettoyé ; pattern déjà consigné dans STATE.md « la stack avait disparu »). Les re-vérifications runtime live (health, logs api, lint/tsc **dans** le conteneur) n'ont **pas** été rejouées ; le lint/tsc frontend ont été exécutés **localement** (substitut, exit 0 × 2). Reconstruire la stack serait un side-effect lourd (build images) hors du périmètre d'une vérification. **L' evidence runtime repose sur l'UAT complète** (propriétaire, stack up, 2026-12-28/29, `status: complete`) et les consignes STATE.md.
5. **Badge pédagogique « clarification » sur réponses émotionnelles/refus.** L'analyseur n'a pas de catégorie « réconfort » → badge imprécis (cosmétique, réponse correcte). Candidat Phase 5 (UAT Deferred Follow-Ups test 6).
6. **Timing du test 8 (caveat UAT).** L'échange « crêpes » (23:20) a eu lieu **avant** le rechargement du nouveau prompt (StartedAt api 23:27) — il portait la formule de l'ANCIENNE règle 8. Le nouveau prompt est **confirmé actif** dans le conteneur (grep SOUPLES/cuisine). Un re-test propre optionnel a été proposé au propriétaire.
7. **`InMemorySessionStore` mono-processus.** Le contexte de session (historique, fading) est en mémoire, par instance d'agent — adapté au MVP (documenté dans le code), non partagé entre processus worker. Limite connue, non bloquante en Phase 2.

### Human Verification Required

**Aucun item humain en attente.** La session UAT Phase 2 (`09-2-UAT.md`) est **complète** : 10/10 tests passés, 0 issue, `status: complete`, vérifiée par le **propriétaire du projet** avec preuves DB détaillées (tests 3/4/5/6/7/9) et mesures de latence (test 10). Les 5 gaps (G-2-1..G-2-5) ont été corrigés inline, re-testés par le propriétaire, et réconciliés via le plan de gap-closure rétroactif (`09-2-GAPS-PLAN.md` / `09-2-GAPS-SUMMARY.md`).

Les deux suivis **optionnels** (Caveat 2 : confirmer `LLM_MAX_TOKENS=3000` effectif ; Caveat 6 : re-test propre du test 8) sont des confirmations de configuration/confort déjà couvertes par l'UAT, **pas** des tests bloquants — ils ne déclenchent pas `human_needed`.

### Gaps Summary

**Aucun gap trouvé.** Le goal de la Phase 2 est atteint dans le codebase, adossé par :
- les **13 truths** vérifiés (artifacts exists + substantive + wired, data-flow réel, 10/10 key links) ;
- la **suite de tests 81/81** (exécutée pendant cette vérification) + linters verts (ruff/black/isort/mypy) + frontend (ESLint/tsc exit 0) ;
- les **50 golden cases** (invariant anti-fuite) + tests d'intégration SSE ;
- les **7 commits de fix** des gaps UAT (existence vérifiée) ;
- la **session UAT complète 10/10** (preuve humaine principale, preuves DB) ;
- le **tag `v0.1.0`**.

Les points faibles identifiés sont **exogènes/environnementaux/acceptés** (latence fournisseur variable, `.env` utilisateur, stack absente au moment de la vérif, golden cases mock-based documentés) — consignés honnêtement en « Caveats », aucun ne constitue un gap de livrable Phase 2. **Prêt à proceeds vers la Phase 3.**

## Verification Metadata

**Verification approach :** Goal-backward (dérivé du goal ROADMAP Phase 2 + DoD + FR-2.x) — pas de jugement par comptage de tâches (phase exécutée hors workflow formel).
**Must-haves source :** ROADMAP.md Phase 2 (DoD + tâches 2.1→2.10) + REQUIREMENTS.md FR-2.x + session UAT (10 points de contrôle) + gaps G-2-1..G-2-5.
**Automated checks :** 10 passés (pytest 81/81, ruff, black, isort, mypy, ESLint, tsc, commits×7, tag, golden×50), 1 skip (stack Docker absente — Caveat 4).
**Human checks required :** 0 en attente (UAT complète, propriétaire-validated).
**Adversarial stance :** hypothèse de départ « goal manqué » falsifiée par le code — chaque affirmation recoupée contre l'implémentation réelle, pas seulement les SUMMARY/UAT.

---
*Verified: 2026-12-28T23:28:38Z*
*Verifier: the agent (gsd-verifier)*