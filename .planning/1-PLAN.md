# PLAN: Phase 1 - Foundation & Infrastructure

## Phase Reference
- **Phase**: 1
- **SPEC**: `.planning/1-SPEC.md`
- **CONTEXT**: `.planning/1-CONTEXT.md`
- **Duration**: 1-2 semaines
- **Max Parallel Waves**: 2

## Execution Status (mis à jour 2026-12-24)

**Phase 1 : TERMINÉE** — confirmée par l'audit 2026-12-24 : smoke test bootstrap admin sur DB fraîche ✅, 13/13 tests ✅, ruff/black/isort/mypy ✅, API démarrée (uvicorn + /health 200) ✅.
Non re-vérifiés cette session : stack Docker Compose complète, E2E Playwright frontend, GitHub Actions (les fixes 2026-12-24 debloquent au passage le build Docker — conflit httpx).
Post-audit : la tâche **1.11.7 / spec §12** (mot de passe admin généré + loggé une fois) n'est pas couverte par ce plan — à planifier dans une prochaine phase.

---

## Task Decomposition (Atomic, 1 task = 1 commit)

### Wave 1: Database & Models (Foundation)
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| ~~**1.1**~~ | ~~Ajouter champ `must_change_password` sur modèle User~~ | `backend/app/models/user.py` | - | ~~Migration générée, champ présent~~ |
| **1.2** | Générer migration Alembic pour `must_change_password` | `backend/alembic/versions/..._add_must_change_password.py` | 1.1 | `alembic upgrade head` passe, colonne en DB |
| **1.3** | Vérifier modèles existants (User, Child, Session, Interaction, Alert, Progression) | `backend/app/models/*.py` | - | Import OK, relations cohérentes |

### Wave 2: Admin Bootstrap (Core Feature)
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **2.1** | Créer module `backend/app/bootstrap.py` avec logique bootstrap | `backend/app/bootstrap.py` | 1.2 | Import OK, fonction `bootstrap_admin()` exposée |
| **2.2** | Intégrer bootstrap dans `lifespan()` de `main.py` | `backend/app/main.py` | 2.1 | Appel `await bootstrap_admin()` après `init_db()` |
| **2.3** | Ajouter variables ADMIN_* dans `.env.example` | `.env.example` | - | Variables documentées avec exemples |
| **2.4** | Ajouter variables ADMIN_* dans `config.py` (Settings) | `backend/app/config.py` | 2.3 | `settings.ADMIN_EMAIL` accessible |
| **2.5** | Test unitaire : bootstrap crée admin (variables env) | `backend/tests/test_bootstrap_admin.py` | 2.1, 4.1 | Test passe, admin créé avec flags corrects |
| **2.6** | Test unitaire : bootstrap idempotent (double appel) | `backend/tests/test_bootstrap_admin.py` | 2.5 | Test passe, 1 seul admin |
| **2.7** | Test unitaire : bootstrap désactivé (ADMIN_BOOTSTRAP_DISABLED) | `backend/tests/test_bootstrap_admin.py` | 2.5 | Test passe, pas de création |

### Wave 3: Password Change API + First-Login Frontend
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **3.1** | Ajouter endpoint `POST /auth/change-password` | `backend/app/api/v1/auth.py` | 1.2 | Endpoint répond 204, met à jour hash + flag |
| **3.2** | Test unitaire : change-password (succès, échec MDP actuel) | `backend/tests/test_auth.py` | 3.1 | Tests passent |
| **3.3** | Créer page `FirstLoginPage.tsx` (formulaire rotation MDP) | `frontend/src/pages/auth/FirstLoginPage.tsx` | 3.1 | Page affiche formulaire, validation Zod |
| **3.4** | Ajouter route `/first-login` protégée dans `App.tsx` | `frontend/src/App.tsx` | 3.3 | Route accessible seulement si auth |
| **3.3** | Modifier `AuthContext.tsx` : redirect si `must_change_password` | `frontend/src/contexts/AuthContext.tsx` | 3.1 | Redirect automatique vers `/first-login` |
| **3.4** | Test E2E : login admin → first-login → dashboard | `frontend/tests/e2e/first-login.spec.ts` | 3.3, 3.4 | Flux complet fonctionne |

### Wave 4: Configuration & CI/CD
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **4.1** | Fixture `temp_db` + override `get_session` pour tests | `backend/tests/conftest.py` | 1.2 | Fixtures utilisables par tests bootstrap/auth |
| **4.2** | Configuration CI/CD GitHub Actions | `.github/workflows/ci.yml` | - | Lint, type-check, tests, build passent |
| **4.3** | Vérifier `docker-compose.yml` complet (api, worker, worker-heavy, frontend, db, redis) | `docker-compose.yml` | - | `docker-compose up -d` → tous services healthy |
| **4.4** | Vérifier `docker-compose.override.yml` (dev hot reload) | `docker-compose.override.yml` | - | `docker-compose -f ... up` → reload fonctionne |

### Wave 5: Documentation & Polish
| Task ID | Description | Files | Depends On | Verification |
|---------|-------------|-------|------------|--------------|
| **5.1** | Mettre à jour README.md avec instructions admin bootstrap | `README.md` | 2.3 | Section "Premier déploiement" claire |
| **5.2** | Vérifier healthchecks sur tous services | `docker-compose.yml`, `backend/app/main.py` | 4.3 | `/health` répond 200 sur api, frontend, db, redis |
| **5.3** | Test intégration complet : `docker-compose up -d` → admin créé → login → first-login → dashboard | - | 2.7, 3.4, 4.3 | Flux complet fonctionne sans erreur |

---

## Dependency Graph

```
1.1 → 1.2 → 2.1 → 2.2
              ↓
         2.3 → 2.4
              ↓
         2.5 → 2.6 → 2.7
              ↓
         3.1 → 3.2
              ↓
         3.3 → 3.4 → 3.5
              ↓
         4.1 (parallel avec 3.x)
              ↓
         4.2 → 4.3 → 4.4
              ↓
         5.1 → 5.2 → 5.3
```

---

## Wave Execution Plan

### Wave 1 (Parallel) - Foundation
- **1.1** Model User + **1.3** Vérification modèles
- **1.2** Migration (après 1.1)

### Wave 2 (Sequential) - Admin Bootstrap Core
- **2.1** Module bootstrap
- **2.2** Intégration main.py
- **2.3** Variables .env.example
- **2.4** Config Settings
- **4.1** Fixtures tests (parallel avec 2.x)
- **2.5** Test création → **2.6** Test idempotent → **2.7** Test disabled

### Wave 3 (Parallel) - Password API + Frontend
- **3.1** Endpoint change-password + **3.2** Tests
- **3.3** Page FirstLogin + **3.4** Route + **3.5** AuthContext redirect
- **3.6** Test E2E

### Wave 4 - CI/CD & Docker
- **4.2** GitHub Actions
- **4.3** Docker Compose prod
- **4.4** Docker Compose dev

### Wave 5 - Polish & Integration
- **5.1** README
- **5.2** Healthchecks
- **5.3** Test intégration complet

---

## Verification Checklist (Definition of Done Phase 1)

### Infrastructure
- [ ] `docker-compose up -d` → API :8000, Frontend :3000, DB accessible, Redis accessible
- [ ] `GET /health` → 200 sur api, frontend, db, redis
- [ ] Healthchecks Docker passent (api, worker, worker-heavy, frontend, db, redis)

### Auth & Admin
- [ ] `POST /auth/register` → crée parent (is_verified=false) + JWT
- [ ] `POST /auth/login` → JWT parent vérifié
- [ ] **Admin Bootstrap** : variables env → admin créé (logs visibles `docker-compose logs api`)
- [ ] **First Login** : admin connecté → redirect `/first-login` → MDP changé → `/dashboard`
- [ ] `POST /auth/change-password` → 204, hash mis à jour, `must_change_password=false`

### Tests
- [ ] `pytest backend/tests/` → tous passent, couverture > 80% modules core
- [ ] Tests bootstrap : création, idempotent, disabled
- [ ] Tests auth : register, login, refresh, change-password
- [ ] Test E2E frontend : first-login flux complet

### CI/CD
- [ ] GitHub Actions : lint (ruff, black, isort), type-check (mypy), tests, build images
- [ ] Build Docker api, frontend réussis

### Documentation
- [ ] README.md : section "Premier déploiement" avec variables ADMIN_*
- [ ] `.env.example` : toutes variables documentées

---

## Risk Mitigation

| Risque | Mitigation |
|--------|------------|
| Migration Alembic échoue | Test migration sur SQLite temp avant commit |
| Bootstrap ne se déclenche pas | Log structuré au démarrage, healthcheck vérifie admin existe |
| First-login redirect boucle | Guard dans AuthContext : check une seule fois par session |
| Tests flaky (DB) | Fixture `temp_db` avec cleanup garanti (`try/finally`) |
| Docker build lent | Cache layers optimisés, multi-stage, `.dockerignore` |

---

## Rollback Plan

Si blocage critique :
1. `git revert` sur commit fautif
2. `ADMIN_BOOTSTRAP_DISABLED=true` → redéployer sans bootstrap
3. Migration down : `alembic downgrade -1` (si schéma cassé)
4. Docker : `docker-compose down -v` → clean restart

---

## Next Steps

1. **Execute Phase 1** : `/gsd-execute-phase 1` → implémentation par vagues
2. **Verify Phase 1** : `/gsd-verify-work 1` → validation UAT
3. **Phase 2** : `/gsd-discuss-phase 2` → Core Pedagogical AI Loop

---

*Generated by GSD Plan Phase - Phase 1 Foundation*
*Ready for `/gsd-execute-phase 1`*