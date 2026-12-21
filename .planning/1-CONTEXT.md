# CONTEXT: Phase 1 - Foundation & Infrastructure

## Phase Reference
- **Phase**: 1
- **Name**: Foundation & Infrastructure
- **Duration**: 1-2 semaines
- **Dependencies**: None (first phase)
- **SPEC**: `.planning/1-SPEC.md` (Admin Bootstrap)

---

## Decisions Locked

### 1. Database Choice
**Decision**: SQLite pour Phase 1 (`sqlite+aiosqlite:///./data/app.db`)
**Rationale**: 
- Zero-config, fichier unique, idéal pour dev/Docker
- Tests ultra-rapides avec `:memory:`
- SQLAlchemy + Alembic DB-agnostiques → migration PostgreSQL Phase 7 trivial
- Volume Docker `./data:/app/data` pour persistance

**Mitigation limites SQLite**:
- `native_enum=False` sur tous les enums (modèles)
- 1 seul writer → API single-instance en Phase 1
- Index GIN/JSONB reportés Phase 7

---

### 2. Admin Bootstrap (SPEC 1-SPEC.md)

#### 2.1 Variables d'Environnement
```env
# .env.example
ADMIN_EMAIL=admin@votredomaine.com
ADMIN_PASSWORD=Chang3MeN0w!SecurePassword123
ADMIN_FULL_NAME="Administrateur Principal"
ADMIN_BOOTSTRAP_DISABLED=false
```
**Note**: `ADMIN_INTERACTIVE` **SUPPRIMÉ** (incompatible Docker/stdin)

#### 2.2 Algorithme Bootstrap
```python
# backend/app/bootstrap.py
async def bootstrap_admin() -> None:
    async with get_session() as db:
        # 1. Lock optimiste - check + insert atomique
        result = await db.execute(
            select(User)
            .where(User.is_admin == True)
            .with_for_update(nowait=True)
        )
        if result.scalar_one_or_none():
            return
        
        # 2. Lecture config env
        email = os.getenv("ADMIN_EMAIL")
        password = os.getenv("ADMIN_PASSWORD")
        full_name = os.getenv("ADMIN_FULL_NAME", "Administrateur")
        
        if not email or not password:
            logger.warning("admin_bootstrap_skipped", reason="missing_env_vars")
            return
        
        # 3. Validation mot de passe
        if len(password) < 16:
            logger.warning("admin_bootstrap_weak_password", length=len(password))
        
        # 4. Création admin
        admin = User(
            email=email,
            password_hash=get_password_hash(password),
            full_name=full_name,
            is_verified=True,
            is_active=True,
            is_admin=True,
            must_change_password=True,  # Rotation forcée 1ère connexion
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        
        # 5. Logs hybrides
        logger.info("admin_created", email=admin.email, user_id=str(admin.id))
        print(f"✅ Admin créé : {admin.email} (ID: {admin.id})")
        print("   ⚠️  CHANGEZ LE MOT DE PASSE À LA PREMIÈRE CONNEXION !")
```

#### 2.3 Intégration
- Appel dans `lifespan()` de `backend/app/main.py` : `await bootstrap_admin()`
- Après `init_db()`, avant `yield`

#### 2.4 Modèle User - Nouveau Champ
```python
# backend/app/models/user.py
must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)
```
→ Migration Alembic auto-générée

#### 2.5 Protection Doublon (Race Condition)
- **Phase 1 (SQLite)**: `SELECT FOR UPDATE` + lock applicatif (1 seul writer)
- **Phase 7 (PostgreSQL)**: Index unique partiel `WHERE is_admin=true` + `ON CONFLICT DO NOTHING`

#### 2.6 Notification Email Admin
**Décision**: ❌ Non pour MVP
- Variables SMTP pas garanties au premier démarrage
- Logs Docker (`docker-compose logs api`) suffisants pour ops
- À ajouter Phase 6 avec interface admin

---

### 3. API Changement Mot de Passe + First-Login

#### 3.1 Endpoint Backend
```python
# backend/app/api/v1/auth.py
POST /auth/change-password
Body: {current_password, new_password, confirm_password}
Response: 204 No Content
```
- Vérifie `current_password` via bcrypt
- Hash `new_password`
- Met `must_change_password = false`
- Commit

#### 3.2 Frontend - Route Dédiée
```typescript
// Route: /first-login (protégée, requireAuth=true)
// Page: FirstLoginPage.tsx
// Formulaire: current_password, new_password (x2), validation Zod
// Succès → redirect /dashboard
```

#### 3.3 Intercepteur AuthContext
```typescript
// Dans refreshUser() ou useEffect après login
if (user.must_change_password) {
  navigate('/first-login', { replace: true })
  return
}
```

---

### 4. Tests Bootstrap

#### 4.1 Stratégie: SQLite Fichier Temporaire
- **Pas de mock** (teste vrai SQL, vraies contraintes)
- **Pas de testcontainers** (lourd, lent)
- Fichier `.db` temporaire via `tempfile.NamedTemporaryFile`
- Override `get_session` dependency pour tests

#### 4.2 Cas de Test (3 minimum)
```python
# backend/tests/test_bootstrap_admin.py
async def test_bootstrap_creates_admin(temp_db, monkeypatch):
    # Variables env → admin créé avec bons flags
    
async def test_bootstrap_idempotent(temp_db, monkeypatch):
    # Double appel → 1 seul admin
    
async def test_bootstrap_disabled(temp_db, monkeypatch):
    # ADMIN_BOOTSTRAP_DISABLED=true → pas de création
```

---

### 5. Modèle NVIDIA par Défaut
**Décision**: `meta/llama-3.1-70b-instruct`
```env
NVIDIA_MODEL=meta/llama-3.1-70b-instruct
# Alternatives configurables: nvidia/nemotron-3-ultra, nvidia/nemotron-4-340b-instruct
```
**Raison**: Meilleur rapport coût/perf FR, contexte 128K (historique conversation)

---

### 6. Fichiers à Créer/Modifier (Récapitulatif)

| Fichier | Action | Status |
|---------|--------|--------|
| `backend/app/models/user.py` | Ajout `must_change_password` | 🔄 À faire |
| `backend/app/bootstrap.py` | **Nouveau** - Logique bootstrap | 🔄 À faire |
| `backend/app/main.py` | Import + `await bootstrap_admin()` dans lifespan | 🔄 À faire |
| `backend/alembic/versions/...` | Migration auto (alembic revision --autogenerate) | 🔄 À faire |
| `.env.example` | Variables ADMIN_* + NVIDIA_MODEL | 🔄 À faire |
| `backend/tests/test_bootstrap_admin.py` | **Nouveau** - 3 tests | 🔄 À faire |
| `backend/tests/conftest.py` | Fixture `temp_db` + override `get_session` | 🔄 À faire |
| `backend/app/api/v1/auth.py` | Endpoint `POST /auth/change-password` | 🔄 À faire |
| `frontend/src/pages/auth/FirstLoginPage.tsx` | **Nouveau** - Page rotation MDP | 🔄 À faire |
| `frontend/src/App.tsx` | Route `/first-login` protégée | 🔄 À faire |
| `frontend/src/contexts/AuthContext.tsx` | Redirect si `must_change_password` | 🔄 À faire |

---

### 7. CI/CD (Phase 1 - Task 1.10)
```yaml
# .github/workflows/ci.yml
- lint: ruff, black --check, isort --check
- type-check: mypy
- tests: pytest --cov=app --cov-fail-under=80
- build: docker build (api, frontend)
```

---

### 8. Architecture Codes Existants (Réutilisables)

| Module | Fichier | Utilisation Phase 1 |
|--------|---------|---------------------|
| Config | `app/config.py` | Settings Pydantic, `.env` loading |
| DB | `app/database.py` | AsyncEngine, sessionmaker, `get_session` |
| Models | `app/models/*.py` | User, Child, Session, Interaction, Alert, Progression |
| Auth | `app/api/v1/auth.py` | JWT, register, login, refresh, `get_current_user` |
| NVIDIA Client | `app/services/nvidia_client.py` | `AsyncOpenAI` wrapper, `moderate_content()` |
| Pedagogical Agent | `app/services/pedagogical_agent.py` | Prompt système, few-shots, `process_message()` |
| Workers | `app/workers/celery_app.py` | Celery config, queues (default, heavy, moderation, email) |
| Middleware | `app/middleware/*.py` | Correlation ID, Structured Logging |
| Frontend Auth | `src/contexts/AuthContext.tsx` | JWT storage, login/register/logout, token refresh |
| Frontend Children | `src/contexts/ChildrenContext.tsx` | Liste enfants, sélection, CRUD |
| Frontend API | `src/services/api.ts` | Axios client + interceptors |

---

### 9. Out of Scope (Explicite)

| Item | Phase |
|------|-------|
| Interface web admin (validation parents) | 6 |
| Multi-admin / rôles granulaires | 6 |
| Codes d'invitation | Alternative séparée |
| SSO / LDAP / OAuth | Hors MVP |
| Rotation auto MDP après X jours | v2 |
| PostgreSQL production | 7 |
| Monitoring Prometheus/Grafana | 7 |
| Backup/Restore automatisé | 7 |

---

### 10. Definition of Done Phase 1

- [ ] `docker-compose up -d` → API :8000, Frontend :3000, DB accessible
- [ ] `POST /auth/register` → crée parent (is_verified=false) + JWT
- [ ] `POST /auth/login` → JWT parent vérifié
- [ ] `GET /health` → 200 OK sur tous services
- [ ] **Admin Bootstrap** : variables env → admin créé (logs visibles)
- [ ] **First Login** : admin connecté → `/first-login` → MDP changé → `/dashboard`
- [ ] Couverture tests > 80% modules core (config, models, auth, bootstrap)
- [ ] CI/CD GitHub Actions : lint, type-check, tests, build images passent

---

### 11. Next Steps

1. **Plan Phase** (`/gsd-plan-phase 1`) → Génère `1-PLAN.md` avec tâches atomiques, dépendances, estimation
2. **Execute Phase** (`/gsd-execute-phase 1`) → Implémentation parallèle par vagues

---

*Generated by GSD Discuss Phase - Phase 1 Foundation*
*All decisions locked for planner/executor agents*