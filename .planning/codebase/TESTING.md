# TESTING.md — Stratégie de tests

> Projet : **Devoirs IA**.
> Référence : codebase `G:\code\devoirs`.
> Ce document recense les frameworks, fichiers de tests, configuration, commandes de lancement et conventions de tests observés.

---

## 1. Frameworks et outils

| Couche | Framework / outil | Version | Fichier de déclaration |
|--------|-------------------|---------|------------------------|
| Backend (unitaires) | **pytest** | `==8.2.1` | `backend/requirements-dev.txt` |
| Backend (async) | **pytest-asyncio** | `==0.23.3` | `backend/requirements-dev.txt` |
| Backend (couverture) | **pytest-cov** | `==4.1.0` | `backend/requirements-dev.txt` |
| Backend (mocks) | **pytest-mock** | `==3.13.0` | `backend/requirements-dev.txt` |
| Backend (HTTP client) | **httpx** | `==0.27.0` | `backend/requirements-dev.txt` |
| Frontend (E2E) | **Playwright** | — | `.github/workflows/ci.yml` (`npx playwright test`) |

Mode async pytest : `asyncio_mode = auto` dans `pytest.ini` (les tests `async def` sont reconnus sans `@pytest.mark.asyncio`, mais le décorateur est conservé par convention dans les tests existants).

---

## 2. Configuration pytest

Fichier : `backend/pytest.ini` (3 lignes) :

```ini
[pytest]
asyncio_mode = auto
testpaths = tests
```

- `testpaths = tests` : pytest collecte dans `backend/tests/`.
- Lancez pytest depuis le dossier `backend/` (working-directory CI : `./backend`).

---

## 3. Fixtures partagées (`backend/tests/conftest.py`)

Fichier : `backend/tests/conftest.py` (99 lignes). Fixtures principales :

| Fixture | Portée | Rôle |
|---------|--------|------|
| `temp_db_path` | session | Crée un fichier SQLite temporaire (`.db`) pour les tests. |
| `temp_db` | function | Crée une base SQLite temporaire par test (fichier physique, pas `:memory:`, pour supporter les transactions), crée les tables via `Base.metadata.create_all`, et override `app.dependency_overrides[get_session]`. Yields une `async_sessionmaker`. Nettoie (dispose engine, supprime le fichier). |
| `db_session` | function | Retourne une session `AsyncSession` pour le test courant (wrapper sur `temp_db`). |
| `test_settings` | — | Instance `Settings` de test (ENVIRONMENT="test", clés factices, DB sqlite in-memory, Redis DB 1). |
| `reset_singleton_settings` | autouse, function | Vide le cache `lru_cache` de `app.config.get_settings` avant et après chaque test pour éviter les fuites de configuration entre tests. |

Pattern d'override de dépendance observé dans `temp_db` :

```python
async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

app.dependency_overrides[get_session] = override_get_session
```

---

## 4. Fichiers de tests existants

### `backend/tests/test_bootstrap_admin.py` (153 lignes)

Quatre tests, tous marqués `@pytest.mark.asyncio` :

1. `test_bootstrap_creates_admin` — vérifie que `bootstrap_admin(session)` crée un admin avec les bons flags (`is_admin`, `is_verified`, `is_active`, `must_change_password`, `full_name`, `email`).
2. `test_bootstrap_idempotent` — double appel de `bootstrap_admin` dans la même session ; vérifie qu'un seul admin existe (`len(admins) == 1`).
3. `test_bootstrap_disabled` — `ADMIN_BOOTSTRAP_DISABLED=True` ; aucun admin créé.
4. `test_bootstrap_skipped_missing_env` — `ADMIN_EMAIL=""` / `ADMIN_PASSWORD=""` ; aucun admin créé.

Pattern récurrent dans chaque test :

- Construire un `Settings(...)` de test.
- `get_settings.cache_clear()` puis monkeypatch `app.config.get_settings = lambda: test_settings`.
- Appeler `bootstrap_admin(session)` (avec ou sans session).
- Requête de vérification : `await session.execute(select(User).where(User.is_admin == True))` puis `scalar_one_or_none()` / `scalars().all()`.
- `try/finally` pour restaurer `app.config.get_settings`.

Répertoire de tests : `backend/tests/` (contient uniquement `conftest.py` et `test_bootstrap_admin.py` à ce jour).

---

## 5. Conventions d'écriture des tests (observées)

- Décorateur `@pytest.mark.asyncio` sur chaque test `async def` (même si `asyncio_mode = auto`).
- Nommage : `test_<fonctionnalité>_<scénario>` en snake_case, docstring en français (`"""Test que..."""`).
- Assertions avec messages explicites : `assert admin is not None, "Admin devrait etre cree"`.
- Isolation : chaque test recrée sa base via la fixture `temp_db` ; pas de partage d'état entre tests.
- Pas de `httpx.AsyncClient` / `TestClient` utilisé dans les tests existants (httpx est listé en devDependencies pour de futurs tests d'API).
- Les tests appellent directement la couche métier (`bootstrap_admin`) plutôt que les routes HTTP (tests de service, pas d'intégration HTTP pour l'instant).

---

## 6. Couverture de code

- Outil : `pytest-cov`.
- Seuil CI : `--cov-fail-under=80` (la CI échoue si la couverture du package `app` descend sous 80 %).
- Rapports générés en CI : `--cov-report=xml` (pour Codecov) et `--cov-report=term-missing` (affichage terminal des lignes manquantes).
- Couverture ciblée : `--cov=app`.

---

## 7. Commandes de lancement

### Local (backend)

Depuis `G:\code\devoirs\backend` :

```bash
# Tous les tests
pytest

# Avec détails et couverture
pytest -v --cov=app --cov-report=term-missing

# Un fichier précis
pytest tests/test_bootstrap_admin.py -v

# Un test précis
pytest tests/test_bootstrap_admin.py::test_bootstrap_creates_admin -v
```

Prérequis : `pip install -r requirements.txt && pip install -r requirements-dev.txt`.

### CI (backend) — `.github/workflows/ci.yml` job `backend-tests`

```bash
pytest tests/ -v --cov=app --cov-report=xml --cov-report=term-missing --cov-fail-under=80
```

Variables d'environnement injectées en CI : `DATABASE_URL=sqlite+aiosqlite:///:memory:`, `REDIS_URL=redis://localhost:6379/1`, `NVIDIA_API_KEY=test-key`, `JWT_SECRET=...`, `ADMIN_EMAIL=...`, `ADMIN_PASSWORD=...`, `ADMIN_BOOTSTRAP_DISABLED=false`.

### Frontend (E2E) — CI job `frontend-tests`

```bash
# Depuis G:\code\devoirs\frontend
npm ci
npm run build
npx playwright install --with-deps chromium
npx playwright test
```

Variable d'environnement : `VITE_API_URL=http://localhost:8000`.
Rapport uploadé en artifact : `frontend/playwright-report` (rétention 7 jours).

---

## 8. Checklist avant d'ajouter un test

- [ ] Placer le fichier dans `backend/tests/` (nom `test_*.py`).
- [ ] Marquer `@pytest.mark.asyncio` si le test est `async def`.
- [ ] Utiliser la fixture `db_session` ou `temp_db` pour l'accès DB (isolation garantie).
- [ ] Vider/restaurer `app.config.get_settings` si on monkeypatch la config.
- [ ] Docstring en français décrivant le scénario testé.
- [ ] Assertions avec messages explicites.
- [ ] Vérifier que la couverture globale reste ≥ 80 % (`--cov-fail-under=80`).

---

## 9. Références aux fichiers sources

- `backend/pytest.ini` — configuration pytest.
- `backend/tests/conftest.py` — fixtures `temp_db`, `db_session`, `test_settings`, `reset_singleton_settings`.
- `backend/tests/test_bootstrap_admin.py` — 4 tests de référence (bootstrap admin).
- `backend/requirements-dev.txt` — pytest, pytest-asyncio, pytest-cov, pytest-mock, httpx, ruff, black, isort, mypy.
- `backend/app/main.py` — `app` (FastAPI) et `get_session` sur lesquels les fixtures s'appuient.
- `backend/app/config.py` — `get_settings()` (lru_cache) vidé par `reset_singleton_settings`.
- `.github/workflows/ci.yml` — jobs `backend-tests` (pytest + coverage + Codecov) et `frontend-tests` (Playwright E2E).
