"""Point d'entrée : uvicorn app.main:app"""

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.error_handlers import register_error_handlers
from app.api.routes import auth, expenses, groups, health, settlements
from app.core.config import get_settings
from app.schemas.base import ErrorOut

ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: {"model": ErrorOut, "description": "Requête mal formée"},
    401: {"model": ErrorOut, "description": "Non authentifié"},
    403: {"model": ErrorOut, "description": "Accès refusé"},
    404: {"model": ErrorOut, "description": "Ressource introuvable"},
    409: {"model": ErrorOut, "description": "Conflit avec l'état actuel"},
    422: {"model": ErrorOut, "description": "Données invalides"},
}


def create_app() -> FastAPI:
    app = FastAPI(
        title="ColocDZ API",
        version="2.0.0",
        description="Dépenses partagées en DZD et simplification des dettes.",
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_error_handlers(app)
    app.add_api_route("/", lambda: RedirectResponse("/docs"), include_in_schema=False)
    app.include_router(health.router)
    for module in (auth, groups, expenses, settlements):
        app.include_router(module.router, prefix="/api", responses=ERROR_RESPONSES)
    return app


app = create_app()
