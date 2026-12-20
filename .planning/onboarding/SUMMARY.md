# ONBOARDING SUMMARY — Devoirs IA (AI Homework Assistant)

## État actuel

| Élément | Statut | Détails |
|---------|--------|---------|
| Dépôt Git | ✅ Initialisé | `git init` fait sur `G:\code\devoirs` |
| `.planning/PROJECT.md` | ✅ Existe | Vision, valeur proposition, stack, architecture, succès MVP |
| `.planning/REQUIREMENTS.md` | ✅ Existe | 7 domaines fonctionnels, NFR, modèle de données, endpoints API, critères d'acceptation |
| `.planning/ROADMAP.md` | ✅ Existe | 7 phases, 10-17 semaines, 7 milestones, ressources, risques |
| `.planning/STATE.md` | ✅ Existe | Décisions log, contexte pédagogique/sécurité, statut phase 0, questions ouvertes |
| `.planning/config.json` | ✅ Existe | `autoCommit: true`, `requireDiscussionBeforePlan: true`, `requirePlanBeforeExecute: true` |
| `.planning/codebase/` | ⏳ En cours | 2/7 documents écrits (CONVENTIONS.md, TESTING.md) |
| `.planning/onboarding/` | ✅ Créé | Ce fichier (SUMMARY.md) |

## Ce qui a été fait (cette session)

1. **Vérification du dossier** — Projet brownfield existant avec backend FastAPI, frontend React/Vite, Docker, tests, migrations Alembic.
2. **`git init`** — Dépôt Git initialisé (prérequis manquant pour `autoCommit` dans config.json).
3. **`gsd-map-codebase`** — 4 agents déployés en parallèle pour produire 7 documents dans `.planning/codebase/` :
   - ✅ `CONVENTIONS.md` (307 lignes) — agent quality
   - ✅ `TESTING.md` (178 lignes) — agent quality
   - ⏳ `STACK.md` + `INTEGRATIONS.md` — agent tech (en cours)
   - ⏳ `ARCHITECTURE.md` + `STRUCTURE.md` — agent arch (en cours)
   - ⏳ `CONCERNS.md` — agent concerns (en cours)

## Prochaines commandes recommandées

Dans l'ordre du flux GSD :

1. **Attendre la fin du codebase map** — vérifier que les 7 documents existent dans `.planning/codebase/`, puis committer.
2. **`/gsd-discuss-phase 1`** — Clarifier l'approche technique de la Phase 1 (Foundation & Infrastructure).
3. **`/gsd-plan-phase 1`** — Créer le plan détaillé PLAN.md avec tâches atomiques.
4. **`/gsd-execute-phase 1`** — Implémentation de la Phase 1.

## Questions ouvertes (depuis STATE.md / REQUIREMENTS.md)

1. Modèle NVIDIA exact (Nemotron-3-Ultra vs Llama-3.1-70B vs Nemotron-4) ?
2. Hébergement cible connu ? (VPS spécifique, cloud provider)
3. TTS voix premium (ElevenLabs) ou local suffit ?
4. Nombre d'enfants cibles simultanés pour dimensionnement ?

## Contexte clé à retenir

- **Règle absolue** : l'IA ne donne JAMAIS la réponse directe (guidage socratique uniquement).
- **Sécurité** : 7 catégories de risque, alerte email temps réel, contexte éducatif = pas d'alerte.
- **Déploiement** : `docker-compose up -d` doit tout lancer (backend, frontend, db, redis, workers).
- **Stack** : Python FastAPI + SQLAlchemy + Alembic, React/Vite/Tailwind, NVIDIA NIM, Whisper, Tesseract, Celery/Redis, SQLite→PostgreSQL.
