# Devoirs IA - Configuration centrale
# Utilise Pydantic Settings pour validation et valeurs par défaut

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Défauts du fournisseur LLM si rien n'est configuré dans le .env
# (meta/llama-3.1-70b-instruct est EOL depuis 2026-08-26 — HTTP 410 Gone)
DEFAULT_LLM_BASE_URL = "https://integrate.api.nvidia.com/v1"
DEFAULT_LLM_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"


class Settings(BaseSettings):
    """Configuration de l'application chargées depuis .env"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -------------------------------------------
    # Application
    # -------------------------------------------
    ENVIRONMENT: str = Field(
        default="development", description="development|staging|production"
    )
    LOG_LEVEL: str = Field(default="INFO", description="DEBUG|INFO|WARNING|ERROR")
    APP_NAME: str = "Devoirs IA"
    APP_VERSION: str = "0.1.0"

    # -------------------------------------------
    # Fournisseur LLM — toute API compatible OpenAI
    # -------------------------------------------
    # NVIDIA NIM, OpenRouter, Groq, Together, Mistral, Ollama local...
    # Priorité : LLM_* ; repli automatique sur l'héritage NVIDIA_*
    # (rétro-compatibilité). Presets par fournisseur dans .env.example.
    LLM_API_KEY: str = Field(default="", description="Clé API du fournisseur LLM")
    LLM_BASE_URL: str = Field(
        default="",
        description="URL OpenAI-compatible (ex: https://openrouter.ai/api/v1)",
    )
    LLM_MODEL: str = Field(
        default="", description="Identifiant du modèle chez le fournisseur"
    )
    LLM_TIMEOUT: float = Field(
        default=60.0, description="Timeout requêtes LLM (secondes)"
    )
    LLM_MAX_RETRIES: int = Field(default=3)
    LLM_MAX_TOKENS: int = Field(
        default=3000,
        ge=256,
        description=(
            "Budget de tokens PAR RÉPONSE LLM (la réflexion interne des modèles "
            "reasoning est incluse). 500 : bulles vides (bug G-2-2) ; 1500 : "
            "réponses courtes de l'enfant dans un problème complexe → réflexion "
            "non terminée → vide ; 3000 validé par expérience A/B (2026-12-28, "
            "nemotron-3.5-lightning)."
        ),
    )
    LLM_TEMPERATURE: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description=(
            "Créativité des réponses pédagogiques (0 = déterministe, 2 = très créatif)"
        ),
    )

    # --- Hérité (déprécié) : repli si LLM_* non défini ---
    # Conservé pour ne pas casser les .env existants (NVIDIA_API_KEY etc.).
    NVIDIA_API_KEY: str = Field(default="")
    NVIDIA_BASE_URL: str = Field(default="")
    NVIDIA_MODEL: str = Field(default="")

    @model_validator(mode="after")
    def resolve_llm_provider(self) -> "Settings":
        """Résout la config LLM effective : LLM_* prioritaire sur l'héritage NVIDIA_*."""
        if not self.LLM_API_KEY:
            self.LLM_API_KEY = self.NVIDIA_API_KEY
        if not self.LLM_BASE_URL:
            self.LLM_BASE_URL = self.NVIDIA_BASE_URL or DEFAULT_LLM_BASE_URL
        if not self.LLM_MODEL:
            self.LLM_MODEL = self.NVIDIA_MODEL or DEFAULT_LLM_MODEL
        if not self.LLM_API_KEY:
            raise ValueError(
                "LLM_API_KEY est requis (ou NVIDIA_API_KEY en héritage) — "
                "voir .env.example pour les presets fournisseurs"
            )
        return self

    # -------------------------------------------
    # Database
    # -------------------------------------------
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///./data/app.db")
    DATABASE_ECHO: bool = Field(default=False, description="Log SQL queries")

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str, info) -> str:
        """Rejette SQLite en production, impose PostgreSQL"""
        env = info.data.get("ENVIRONMENT", "development")
        if env == "production" and v.startswith("sqlite"):
            raise ValueError(
                "SQLite n'est pas autorisé en production. Utilisez PostgreSQL."
            )
        return v

    # -------------------------------------------
    # Redis / Celery
    # -------------------------------------------
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    CELERY_BROKER_URL: str = Field(default="")
    CELERY_RESULT_BACKEND: str = Field(default="")

    @field_validator("CELERY_BROKER_URL", mode="before")
    @classmethod
    def set_celery_broker(cls, v: str, info) -> str:
        return v or info.data.get("REDIS_URL", "redis://localhost:6379/0")

    @field_validator("CELERY_RESULT_BACKEND", mode="before")
    @classmethod
    def set_celery_result(cls, v: str, info) -> str:
        return v or info.data.get("REDIS_URL", "redis://localhost:6379/0")

    # -------------------------------------------
    # Auth / JWT
    # -------------------------------------------
    JWT_SECRET: str = Field(..., description="Secret JWT (min 64 chars)")
    JWT_ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30)

    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """Valide que JWT_SECRET fait au moins 64 caractères"""
        if len(v) < 64:
            raise ValueError(
                "JWT_SECRET doit faire au minimum 64 caractères (openssl rand -hex 32)"
            )
        # Vérifier qu'on n'utilise pas la valeur par défaut du .env.example
        if v in (
            "very_long_random_string",
            "CHANGE_ME",
            "changeme",
            "secret",
            "default",
        ):
            raise ValueError("JWT_SECRET ne peut pas être une valeur par défaut")
        return v

    @field_validator("JWT_ALGORITHM")
    @classmethod
    def validate_jwt_algorithm(cls, v: str) -> str:
        """Force HS256 pour éviter la confusion d'algorithme"""
        if v != "HS256":
            raise ValueError("JWT_ALGORITHM doit être HS256")
        return v

    # -------------------------------------------
    # Admin Bootstrap
    # -------------------------------------------
    ADMIN_EMAIL: str = Field(default="", description="Email administrateur principal")
    ADMIN_PASSWORD: str = Field(
        default="",
        description=(
            "Mot de passe admin (OPTIONNEL — spec §12 : si vide, un mot de passe "
            "fort est généré et affiché une seule fois dans les logs au 1er démarrage)"
        ),
    )
    ADMIN_FULL_NAME: str = Field(
        default="Administrateur", description="Nom complet admin"
    )
    ADMIN_BOOTSTRAP_DISABLED: bool = Field(
        default=False, description="Désactiver bootstrap auto"
    )

    # Validateur conditionnel pour ADMIN_EMAIL et ADMIN_PASSWORD selon ADMIN_BOOTSTRAP_DISABLED
    @model_validator(mode="after")
    def validate_admin_bootstrap(self):
        """Valide email et password admin seulement si bootstrap activé"""
        if not self.ADMIN_BOOTSTRAP_DISABLED:
            if not self.ADMIN_EMAIL or "@" not in self.ADMIN_EMAIL:
                raise ValueError(
                    "ADMIN_EMAIL invalide ou manquant (requis si ADMIN_BOOTSTRAP_DISABLED=false)"
                )
            # Spec §12 (FR-15) : ADMIN_PASSWORD est OPTIONNEL — la chaîne vide est
            # autorisée ; dans ce cas le bootstrap génère un mot de passe fort et
            # l'affiche une seule fois dans les logs. Les règles de force ne
            # s'appliquent QUE si une valeur est fournie.
            if self.ADMIN_PASSWORD:
                if len(self.ADMIN_PASSWORD) < 16:
                    raise ValueError(
                        "ADMIN_PASSWORD doit faire au minimum 16 caractères"
                    )
                # Vérifier qu'on n'utilise pas une valeur par défaut
                if self.ADMIN_PASSWORD in (
                    "Chang3MeN0w!SecurePassword123",
                    "changeme",
                    "password",
                    "admin123",
                    "admin",
                ):
                    raise ValueError(
                        "ADMIN_PASSWORD ne peut pas être une valeur par défaut"
                    )
        return self

    # -------------------------------------------
    # Email / Alertes
    # -------------------------------------------
    SMTP_HOST: str = Field(default="")
    SMTP_PORT: int = Field(default=587)
    SMTP_USER: str = Field(default="")
    SMTP_PASSWORD: str = Field(default="")
    SMTP_USE_TLS: bool = Field(default=True)
    ALERT_FROM_EMAIL: str = Field(default="alertes@devoirs-ia.local")
    ALERT_ADMIN_EMAIL: str = Field(
        default="", description="Email admin pour alertes système"
    )

    # -------------------------------------------
    # Content Moderation
    # -------------------------------------------
    MODERATION_THRESHOLD: float = Field(default=0.7, ge=0.0, le=1.0)
    MODERATION_CATEGORIES: List[str] = Field(
        default=[
            "sexual",
            "drugs",
            "alcohol",
            "harassment",
            "violence",
            "self_harm",
            "radicalization",
        ]
    )
    # Seuils par catégorie (override global)
    MODERATION_THRESHOLDS: dict = Field(default_factory=dict)

    # -------------------------------------------
    # OCR / STT
    # -------------------------------------------
    OCR_LANGUAGE: str = Field(default="fra")
    OCR_DPI: int = Field(default=300)
    WHISPER_MODEL: str = Field(default="base")
    WHISPER_CPP_PATH: str = Field(default="/usr/local/bin/whisper-cli")
    WHISPER_MODELS_DIR: str = Field(default="/app/models/whisper")

    # -------------------------------------------
    # File Upload
    # -------------------------------------------
    MAX_UPLOAD_SIZE: int = Field(default=10 * 1024 * 1024, description="10 MB")
    ALLOWED_IMAGE_TYPES: List[str] = Field(
        default=["image/jpeg", "image/png", "image/webp", "application/pdf"]
    )
    ALLOWED_AUDIO_TYPES: List[str] = Field(
        default=["audio/wav", "audio/mpeg", "audio/ogg", "audio/webm"]
    )
    UPLOAD_DIR: Path = Field(default=Path("./data/uploads"))

    # -------------------------------------------
    # Frontend / CORS
    # -------------------------------------------
    FRONTEND_URL: str = Field(default="http://localhost:3000")
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"]
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v: str | List[str], info) -> List[str]:
        if isinstance(v, str):
            origins = [origin.strip() for origin in v.split(",")]
        else:
            origins = list(v)

        # Origines de développement ajoutées hors production uniquement
        # (les laisser en production serait une mauvaise configuration CORS)
        env = info.data.get("ENVIRONMENT", "development")
        if env != "production":
            dev_origins = [
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://0.0.0.0:5173",
            ]
            for origin in dev_origins:
                if origin not in origins:
                    origins.append(origin)

        return origins

    @field_validator("FRONTEND_URL")
    @classmethod
    def validate_frontend_url(cls, v: str, info) -> str:
        """Valide que FRONTEND_URL utilise HTTPS en production"""
        env = info.data.get("ENVIRONMENT", "development")
        if env == "production" and v.startswith("http://"):
            raise ValueError("FRONTEND_URL doit utiliser HTTPS en production")
        return v

    # -------------------------------------------
    # Pédagogie / IA
    # -------------------------------------------
    SYSTEM_PROMPT_PATH: Path = Field(default=Path("./app/prompts/system_prompt.txt"))
    FEW_SHOT_EXAMPLES_PATH: Path = Field(default=Path("./app/prompts/few_shot.yaml"))
    MAX_CONVERSATION_HISTORY: int = Field(
        default=20, description="Nombre max tours conservés"
    )
    ENABLE_RECITATION_MODE: bool = Field(default=True)
    ENABLE_FADING_GUIDANCE: bool = Field(default=True)

    # -------------------------------------------
    # Monitoring
    # -------------------------------------------
    ENABLE_METRICS: bool = Field(default=True)
    METRICS_PORT: int = Field(default=9090)

    # -------------------------------------------
    # Chemins
    # -------------------------------------------
    BASE_DIR: Path = Field(default=Path(__file__).resolve().parent.parent.parent)
    DATA_DIR: Path = Field(default=Path("./data"))
    LOGS_DIR: Path = Field(default=Path("./logs"))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Créer dossiers nécessaires
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Retourne les settings (cached pour performance)"""
    return Settings()


# Instance globale pour import facile
settings = get_settings()
