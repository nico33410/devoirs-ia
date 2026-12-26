# Devoirs IA - API v1 Router
# Point d'entrée principal pour toutes les routes v1

from fastapi import APIRouter

from app.api.v1 import alerts, auth, children, dashboard, interactions, sessions

router = APIRouter()

# Inclure les sous-routers
router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(children.router, prefix="/children", tags=["children"])
router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
router.include_router(
    interactions.router, prefix="/interactions", tags=["interactions"]
)
router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
