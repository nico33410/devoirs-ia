# CONVENTIONS.md — Conventions de code

> Projet : **Devoirs IA** — Assistant pédagogique multimodal pour enfants (backend FastAPI + frontend React/Vite/TypeScript).
> Référence : codebase `G:\code\devoirs`.
> Ce document décrit les conventions observées dans le code existant. À consulter avant toute modification.

---

## 1. Présentation & stack

| Couche | Technologie | Fichier de référence |
|--------|-------------|----------------------|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Pydantic Settings, Alembic | `backend/app/main.py` |
| Auth | JWT (HS256), bcrypt, OAuth2PasswordBearer | `backend/app/api/v1/auth.py` |
| LLM | NVIDIA NIM via client OpenAI-compatible | `backend/app/services/nvidia_client.py` |
| Tâches de fond | Celery + Redis | `backend/app/workers/celery_app.py` |
| Frontend | React 18, Vite, TypeScript strict, Tailwind CSS, Zustand, react-hook-form + zod | `frontend/package.json`, `frontend/vite.config.ts` |
| Tests backend | pytest, pytest-asyncio, pytest-cov, pytest-mock, httpx | `backend/requirements-dev.txt` |
| Tests frontend (E2E) | Playwright | `.github/workflows/ci.yml` |
| Lint / format backend | ruff, black, isort, mypy | `backend/requirements-dev.txt`, CI |
| Lint / type frontend | ESLint + @typescript-eslint, `tsc --noEmit` | `frontend/package.json`, CI |

Langue du code et des commentaires : **français** (docstrings, messages d'erreur visibles, logs).

---

## 2. Backend — Python

### 2.1 Style et formatage

- **black** : format de référence (ligne ~88 cols, double-quotes par défaut). Vérifié en CI via `black --check .`.
- **ruff** : lint (remplace flake8/pylint). Vérifié en CI via `ruff check .`.
- **isort** : tri des imports. Vérifié en CI via `isort --check-only .`.
- **mypy** : vérification statique des types, cible `app/`. Vérifié en CI via `mypy app/`.

Fichiers de config : pas de `pyproject.toml` / `.ruff.toml` / `mypy.ini` détectés à la racine ; les outils sont configurés via CLI dans la CI (voir `.github/workflows/ci.yml`).

### 2.2 Nommage (naming)

| Élément | Convention | Exemple |
|---------|------------|---------|
| Modules / fichiers | `snake_case` | `auth.py`, `nvidia_client.py`, `correlation.py` |
| Packages | `snake_case` | `app/`, `app/api/v1/`, `app/models/`, `app/services/` |
| Classes | `PascalCase` | `User`, `NVIDIAClient`, `CorrelationMiddleware`, `Settings` |
| Fonctions / méthodes | `snake_case` | `get_session()`, `bootstrap_admin()`, `chat_completion()` |
| Constantes de module | `UPPER_SNAKE_CASE` | `HEADER_NAME = "X-Correlation-ID"` |
| Instances globales (singletons) | `snake_case` | `settings = get_settings()`, `nvidia_client = NVIDIAClient()`, `engine`, `async_session_maker` |
| Routes API | kebab-case dans l'URL, `snake_case` pour la fonction | `/auth/login`, `async def login(...)` |
| Variables / attributs | `snake_case` | `correlation_id`, `process_time_ms`, `password_hash` |
| Types union | `X | Y` (Python 3.10+) | `str | None`, `AsyncGenerator[...]` |

### 2.3 Structure des fichiers (backend)

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # Point d'entrée FastAPI (app, lifespan, middlewares, exception handlers, routes)
│   ├── config.py            # Settings Pydantic (BaseSettings) + get_settings() (lru_cache) + instance globale `settings`
│   ├── database.py          # Base (DeclarativeBase), engine, session maker, get_session / get_db, init_db / close_db
│   ├── bootstrap.py         # bootstrap_admin() — création auto du compte admin au démarrage
│   ├── api/
│   │   ├── __init__.py      # agrège les sous-routers v1 (router = APIRouter(), include_router(...))
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── auth.py      # routes auth (register, login, refresh, me, change-password, forgot/reset password)
│   │       ├── children.py
│   │       ├── sessions.py
│   │       ├── interactions.py
│   │       ├── alerts.py
│   │       └── dashboard.py
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── correlation.py   # CorrelationMiddleware (X-Correlation-ID)
│   │   └── logging.py       # LoggingMiddleware (log structuré requête/réponse)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py          # User (SQLAlchemy 2.0 Mapped[mapped_column])
│   │   ├── child.py, session.py, interaction.py, alert.py, progression.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── nvidia_client.py # client LLM haut niveau + modération
│   │   └── pedagogical_agent.py
│   ├── workers/
│   │   └── celery_app.py
│   └── prompts/
│       ├── system_prompt.txt
│       └── few_shot.yaml
├── tests/
│   ├── conftest.py          # fixtures partagées pytest
│   └── test_bootstrap_admin.py
├── pytest.ini               # [pytest] asyncio_mode = auto ; testpaths = tests
├── requirements.txt
└── requirements-dev.txt     # pytest, ruff, black, isort, mypy, pre-commit
```

### 2.4 Modèles SQLAlchemy (pattern observé)

- Base déclarative : `class Base(DeclarativeBase)` dans `database.py`.
- Colonnes typées avec `Mapped[...]` et `mapped_column(...)` (SQLAlchemy 2.0).
- `id` : `uuid.UUID`, PK, `default=uuid.uuid4`.
- Timestamps : `created_at` / `updated_at` avec `server_default=func.now()` et `onupdate=func.now()`.
- Relations : `relationship(..., back_populates=..., cascade="all, delete-orphan", lazy="selectin")`.
- `__repr__` défini sur chaque modèle (ex: `f"<User(id={self.id}, email={self.email})>"`).

Exemple (`app/models/user.py`):
```python
class User(Base):
    """Parent / Utilisateur principal"""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"
```

### 2.5 Routes API FastAPI

- Préfixe global : `/api/v1` (appliqué dans `main.py` via `app.include_router(api_v1_router, prefix="/api/v1")`).
- Chaque sous-router a son propre préfixe et ses `tags` (ex: `prefix="/auth", tags=["auth"]`).
- Dépendance DB injectée : `db: Annotated[AsyncSession, Depends(get_db)]`.
- Utilisateur courant : `current_user: Annotated[User, Depends(get_current_user)]` avec `oauth2_scheme`.
- `response_model` et `status_code` précisés sur chaque route (ex: `status.HTTP_201_CREATED`).
- Docstring courte en français sur chaque route (`"""Inscription d'un nouveau parent"""`).

Exemple (`app/api/v1/auth.py`):
```python
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    """Inscription d'un nouveau parent"""
    ...
```

### 2.6 Schémas Pydantic et structure des réponses API

- Schémas d'entrée/sortie : classes `BaseModel` (Pydantic v2), validation avec `Field`, `EmailStr`, `field_validator`.
- `UserResponse` utilise `class Config: from_attributes = True` pour la sérialisation depuis un ORM object.
- Réponse d'erreur globale (handler `Exception`) : corps JSON `{ "error", "message", "correlation_id" }`.
- Réponses d'erreur FastAPI standards : `HTTPException(status_code=..., detail="...")`.
- En-tête de traçabilité : `X-Correlation-ID` (généré par `CorrelationMiddleware`, exposé via CORS `expose_headers`).

### 2.7 Gestion d'erreurs et exceptions

- Handler global dans `main.py` (`@app.exception_handler(Exception)`) : loggue l'exception avec `logger.exception(...)` et retourne 500 avec `correlation_id`.
- Dans les routes : `try/except Exception` autour de la logique métier, re-raise des `HTTPException` connues, sinon lever `HTTPException(500, detail="Erreur interne...")`.
- `bootstrap_admin` avale les exceptions au démarrage (`except Exception: ... pass`) pour ne pas faire échouer l'API, avec `logger.error(...)`.
- Validation mot de passe admin : avertissement (`logger.warning`) si < 16 caractères, pas de blocage.

### 2.8 Middleware

- Implémentés avec `starlette.middleware.base.BaseHTTPMiddleware`, méthode `async def dispatch(self, request, call_next)`.
- Ordre d'ajout dans `main.py` (important : le dernier ajouté = le plus externe) :
  1. `CorrelationMiddleware` — stocke `request.state.correlation_id`, renvoie `X-Correlation-ID` en réponse.
  2. `LoggingMiddleware` — log début/fin de requête (+ durée ms) avec `structlog`.
  3. `CORSMiddleware` (FastAPI) — origines depuis `settings.CORS_ORIGINS`.

Exemple (`app/middleware/correlation.py`):
```python
class CorrelationMiddleware(BaseHTTPMiddleware):
    HEADER_NAME = "X-Correlation-ID"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        correlation_id = request.headers.get(self.HEADER_NAME) or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers[self.HEADER_NAME] = correlation_id
        return response
```

### 2.9 Logging (structlog)

- Configuration centralisée dans `main.py` (`structlog.configure(...)`).
- Processeurs : `filter_by_level`, `add_logger_name`, `add_log_level`, `PositionalArgumentsFormatter`, `TimeStamper(fmt="iso")`, `StackInfoRenderer`, `format_exc_info`, `UnicodeDecoder`, puis `JSONRenderer` en production / `ConsoleRenderer` autrement.
- `logger = structlog.get_logger()` en haut de chaque module.
- Clés de log usuelles : `correlation_id`, `method`, `path`, `status_code`, `process_time_ms`, `error`, `user_id`, `email`.
- Niveaux : `logger.info`, `logger.warning`, `logger.error`, `logger.exception` (avec traceback).
- `LOG_LEVEL` pilotable via settings (défaut `INFO`).

### 2.10 Configuration (pydantic-settings)

- Classe `Settings(BaseSettings)` avec `model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")`.
- Champs typés avec `Field(default=..., description="...")` ; champs obligatoires sans défaut (`NVIDIA_API_KEY`, `JWT_SECRET`).
- Validateurs de champ avec `@field_validator(..., mode="before")` (ex: `CORS_ORIGINS` accepte str ou liste, `CELERY_*` fallback sur `REDIS_URL`).
- Accès : instance globale `settings = get_settings()` où `get_settings()` est décorée `@lru_cache` (cache entre les appels, vidé dans les tests via `get_settings.cache_clear()`).
- `Settings.__init__` crée les dossiers `DATA_DIR`, `LOGS_DIR`, `UPLOAD_DIR`.

### 2.11 Type hints

- Python 3.10+ : union `X | Y` (éviter `Optional[X]` sauf dans les modèles SQLAlchemy hérités — observé `Optional[str]` dans `user.py`).
- `Annotated[T, Depends(...)]` pour les dépendances FastAPI.
- `AsyncGenerator[AsyncSession, None]` pour les generators de session.
- `dict` / `list` natifs (pep 585) plutôt que `Dict` / `List` dans les signatures récentes (mix observé dans `nvidia_client.py` : `List[Dict[str, str]]` et `Dict[str, Any] | AsyncGenerator[...]`).

### 2.12 Docstrings et commentaires

- En-tête de fichier : `# Devoirs IA - <sujet>` + `# <description courte>`.
- Docstring sur chaque classe (`"""..."""`) et fonction publique.
- Style Google-ish résumé : `Args:`, `Returns:` optionnel.
- Commentaires en français, sections délimitées par `# -------------------------------------------` dans `config.py`.

### 2.13 Imports

- Ordre : stdlib, tiers (`fastapi`, `sqlalchemy`, `pydantic`, `structlog`...), locaux (`app....`).
- Import local différé dans `init_db()` pour enregistrer les modèles (`from app.models import user, child, ...  # noqa: F401`).
- `noqa: F401` pour les imports utilisés uniquement pour leur effet de bord (enregistrement des modèles).

---

## 3. Frontend — TypeScript / React

### 3.1 Style et typage

- **TypeScript strict** : `"strict": true`, `noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`, `isolatedModules` (`frontend/tsconfig.json`).
- Alias `@/*` → `src/*` (tsconfig `paths` + vite `resolve.alias`).
- **ESLint** (`eslint ^8.56`, `@typescript-eslint/eslint-plugin ^6.21`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`). Script : `eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0`.
- Type check : `npx tsc --noEmit` (dans `build`: `tsc && vite build`).
- Prettier n'est pas listé dans `package.json` ; le formatage est géré par ESLint. Ne pas ajouter Prettier sans mettre à jour la CI.

### 3.2 Nommage

| Élément | Convention | Exemple |
|---------|------------|---------|
| Fichiers composants/pages | `PascalCase.tsx` | `AuthContext.tsx`, `App.tsx`, `main.tsx` |
| Fichiers modules/services/hooks | `camelCase.ts` | `api.ts`, `useAuthStorage.ts`, `usePasswordValidation.ts` |
| Dossiers | `camelCase` ou kebab | `src/components/`, `src/services/`, `src/types/`, `src/hooks/`, `src/contexts/`, `src/pages/` |
| Composants / interfaces / types | `PascalCase` | `User`, `ChildWithStats`, `DashboardOverviewResponse`, `AuthContext` |
| Fonctions / variables / hooks | `camelCase` | `extractErrorMessage`, `getAuthTokens`, `useAuthStorage` |
| Constantes | `camelCase` ou `UPPER_CASE` | `API_BASE_URL`, `VITE_API_BACKEND` |
| Types union littéraux | `'a' \| 'b'` | `SchoolLevel`, `Subject`, `SessionStatus`, `AlertLevel` |

### 3.3 Structure des fichiers (frontend)

```
frontend/
├── index.html
├── package.json
├── tsconfig.json / tsconfig.node.json
├── vite.config.ts             # Vite + @vitejs/plugin-react + VitePWA + alias '@'
├── postcss.config.js
├── tailwind.config.js
├── public/
└── src/
    ├── main.tsx               # point d'entrée React
    ├── App.tsx                # routage (react-router-dom)
    ├── index.css              # Tailwind directives
    ├── components/            # composants UI réutilisables
    ├── pages/                 # pages protégées/publiques (routes)
    ├── services/
    │   └── api.ts             # instance axios + interceptors (auth + refresh 401) + extractErrorMessage + namespaces authApi, childrenApi, sessionsApi, interactionsApi, alertsApi, dashboardApi
    ├── hooks/
    │   ├── useAuthStorage.ts  # lecture/écriture tokens (localStorage)
    │   └── usePasswordValidation.ts
    ├── contexts/
    │   ├── AuthContext.tsx    # état auth global (zustand-like / context)
    │   └── ChildrenContext.tsx
    └── types/
        └── index.ts           # interfaces User, Child, Session, Interaction, Alert, Progression + types union + ApiResponse<T>, PaginatedResponse<T>, form types
```

### 3.4 Types TypeScript

- Interfaces exportées depuis `src/types/index.ts`, imports via `import type { ... }`.
- Réponses API typées génériquement : `api.get<ChildWithStats[]>('/children')`, `api.post<{ access_token; refresh_token }>(...)`.
- Types de réponse d'erreur : `ApiErrorResponse` avec `detail: string | { type; loc; msg; input }[]` (forme FastAPI).
- `extractErrorMessage(error)` : extrait un message lisible sans fuire la structure interne.

### 3.5 Service API (axios)

- Instance unique : `export const api = axios.create({ baseURL, headers: {'Content-Type': 'application/json'}, timeout: 30000 })`.
- Intercepteur requête : ajoute `Authorization: Bearer <access_token>` depuis `useAuthStorage`.
- Intercepteur réponse : sur 401, tente un refresh via `/auth/refresh` ; en cas d'échec, `clearAuthTokens()` et redirection `/login`.
- Chaque domaine a son objet exporté (`authApi`, `childrenApi`, `sessionsApi`, ...), fonctions typées avec generics axios.

### 3.6 État et formulaires

- État global via React Context (`AuthContext`, `ChildrenContext`) ; `zustand` est listé en dépendance mais pas observé utilisé dans `src/`.
- Formulaires : `react-hook-form` + `@hookform/resolvers` + `zod` pour la validation (dépendances installées).

---

## 4. CI / Workflows (`.github/workflows/ci.yml`)

Jobs (déclenché sur push/PR `main` et `develop`) :

1. **lint-and-typecheck** (Python 3.12 + Node 20) : `ruff check .`, `black --check .`, `isort --check-only .`, `mypy app/`, `npm run lint`, `npx tsc --noEmit`.
2. **backend-tests** : PostgreSQL 16 + Redis 7 en services, Alembic `upgrade head`, puis `pytest tests/ -v --cov=app --cov-report=xml --cov-report=term-missing --cov-fail-under=80`, upload Codecov.
3. **frontend-tests (E2E)** : `npm run build`, `npx playwright install --with-deps chromium`, `npx playwright test`, upload `playwright-report`.
4. **security-scan** : `pip-audit`, `npm audit`, Trivy fs scan (SARIF → codeql).
5. **docker-build** (après succès des jobs précédents, uniquement sur `main`) : build/push des images api, worker, worker-heavy, frontend sur GHCR.
6. **deploy-staging** / **deploy-production** (placeholder, approbation manuelle pour prod).

---

## 5. Règles générales

- Langue : français pour docstrings, commentaires, messages d'erreur utilisateur et noms de variables métiers.
- Pas de commit, pas de modification de fichiers existants depuis ce document (il est descriptif).
- Toute nouvelle dépendance doit être ajoutée aux fichiers de requirements / package.json correspondants et reflétée dans la CI.
- Secrets : jamais en dur ; utiliser `settings` (backend) / variables d'environnement `VITE_*` (frontend) ; `.env.example` comme modèle, `.env` ignoré par git.
