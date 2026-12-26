# Devoirs IA - Point d'entrée FastAPI
# Application principale avec middleware, routes, lifecycle

from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import router as api_v1_router
from app.bootstrap import bootstrap_admin
from app.config import settings
from app.database import close_db, init_db
from app.middleware.correlation import CorrelationMiddleware
from app.middleware.logging import LoggingMiddleware
from app.workers.celery_app import celery_app

# Configuration logging structuré
# Renderer JSON en production, console lisible en développement
_renderer: Any = (
    structlog.processors.JSONRenderer()
    if settings.ENVIRONMENT == "production"
    else structlog.dev.ConsoleRenderer()
)

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        _renderer,
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Gestion du cycle de vie de l'application"""
    # Startup
    logger.info(
        "starting_application",
        environment=settings.ENVIRONMENT,
        version=settings.APP_VERSION,
    )

    # Initialiser DB
    await init_db()
    logger.info("database_initialized")

    # Bootstrap admin (création compte admin par défaut)
    await bootstrap_admin()

    # Vérifier connexion Redis/Celery
    try:
        celery_app.control.inspect().ping()
        logger.info("celery_connected")
    except Exception as e:
        logger.warning("celery_not_available", error=str(e))

    yield

    # Shutdown
    logger.info("shutting_down_application")
    await close_db()
    logger.info("database_closed")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API Devoirs IA - Assistant pédagogique multimodal pour enfants",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    openapi_url="/openapi.json" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Middlewares (ordre important: le dernier ajouté = le plus externe)
app.add_middleware(CorrelationMiddleware)  # Correlation ID en premier
app.add_middleware(LoggingMiddleware)  # Logging requests/responses

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Correlation-ID"],
)


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "Une erreur inattendue s'est produite",
            "correlation_id": getattr(request.state, "correlation_id", None),
        },
    )


# Health check (sans auth, pour Docker/load balancer)
@app.get("/health", tags=["health"])
async def health_check() -> dict:
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


# Routes API v1
app.include_router(api_v1_router, prefix="/api/v1")


# Root endpoint
@app.get("/", tags=["root"])
async def root() -> dict:
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs" if settings.ENVIRONMENT != "production" else "disabled",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
        log_config=None,  # Utilise structlog
    )
