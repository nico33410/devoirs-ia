# Devoirs IA - Middleware Correlation ID
# Ajoute un correlation_id à chaque requête pour traçabilité

import uuid
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class CorrelationMiddleware(BaseHTTPMiddleware):
    """Middleware qui ajoute/génère un correlation_id pour chaque requête"""

    HEADER_NAME = "X-Correlation-ID"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Récupérer ou générer correlation ID
        correlation_id = request.headers.get(self.HEADER_NAME) or str(uuid.uuid4())

        # Stocker dans request.state pour accès dans handlers
        request.state.correlation_id = correlation_id

        # Traiter la requête
        response = await call_next(request)

        # Ajouter dans headers de réponse
        response.headers[self.HEADER_NAME] = correlation_id

        return response
