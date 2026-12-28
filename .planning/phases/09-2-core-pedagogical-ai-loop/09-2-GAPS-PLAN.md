---
gap_closure: true
gap_ids: [G-2-1, G-2-2, G-2-3, G-2-4, G-2-5]
phase: 09-2-core-pedagogical-ai-loop
created: 2026-12-29
note: "Documentation rétroactive : les 5 gaps de la session UAT ont été diagnostiqués et corrigés INLINE pendant la session (diagnostics complets dans chaque entrée de 09-2-UAT.md). Ce plan formalise la clôture pour la réconciliation (#1921) — aucun travail restant."
---

# Gap Closure — Phase 09-2 (réconciliation rétroactive)

## Objectif

Permettre la réconciliation des gaps G-2-1..G-2-5 (corrigés inline, vérifiés par
re-test utilisateur + preuves DB + 81/81 tests backend) via le mécanisme standard
`gap_closure: true` + `gap_ids`.

## Gaps et fixes (déjà appliqués pendant la session UAT)

| Gap | Cause racine (résumé) | Fix | Commit(s) |
|-----|----------------------|-----|-----------|
| G-2-1 | L'intercepteur axios 401 faisait refresh+retry sur `/auth/login` → session fantôme au chargement suivant | Exclure `/auth/login\|register\|refresh` du refresh+retry | `24a11b8` |
| G-2-2 | Budget LLM 500 tokens → le modèle reasoning épuisait le budget en réflexion interne → contenu vide → bulle « clarification » vide | Budget 1500 + `EMPTY_RESPONSE_FALLBACK`, puis 3000 (expérience A/B) ; `LLM_MAX_TOKENS`/`LLM_TEMPERATURE` devenus configurables | `9a8f966`, `d208807`, `379cf78` |
| G-2-3 | Timeout axios global frontend 30 s < latence réelle du modèle reasoning (30-60 s) → ECONNABORTED alors que le backend terminait | Timeout dédié 120 s sur `interactionsApi` (text/image/audio) | `b067c6d` |
| G-2-4 | Message enfant ajouté à l'UI après réception de la réponse (disparu en cas d'erreur) + asymétrie timeouts (frontend 120 s vs pire cas backend ~360 s) | UI optimiste (message avant l'appel) ; recommandation `.env` `LLM_MAX_RETRIES=1` + `LLM_TIMEOUT=55` transmise à l'utilisateur | `e190012` |
| G-2-5 | Aucune règle émotionnelle dans le prompt système → « ça ne va pas » renvoyait vers les devoirs | Section « QUAND L'ENFANT NE VA PAS » (empathie → pause ludique → prévenir ses parents → porte ouverte) + exemple few-shot + règle « toujours français », 3 sources synchronisées | `bbb9ccc` |

## Vérification (déjà effectuée)

- 81/81 tests backend, ruff/black/isort/mypy verts à chaque commit.
- Re-test utilisateur complet : session UAT 10/10 passed, 0 issues (`09-2-UAT.md`, status complete).
- Preuves DB consignées dans les notes de chaque test de `09-2-UAT.md`.

## Travail restant

Aucun — documentation rétroactive uniquement (les fixes sont dans `main`, taggé et poussé).