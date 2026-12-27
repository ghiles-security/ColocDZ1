"""Toutes les erreurs sortent au même format : {"error": "message en français"}."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, InterfaceError, OperationalError
from starlette.exceptions import HTTPException

from app.core.errors import AppError

logger = logging.getLogger(__name__)

FIELD_MESSAGES = {
    "fullName": "Nom complet requis (2 à 80 caractères).",
    "email": "Adresse email invalide.",
    "memberEmails": "Une des adresses email est invalide.",
    "password": "Mot de passe requis (8 caractères minimum).",
    "name": "Nom du groupe requis (2 à 100 caractères).",
    "description": "Description invalide : trop courte ou trop longue.",
    "originalAmount": "Montant invalide : envoyez un nombre sous forme de texte.",
    "amountDzd": "Montant invalide : envoyez un nombre sous forme de texte.",
    "expenseDate": "Date invalide (format AAAA-MM-JJ).",
    "originalCurrency": "Devise non prise en charge.",
    "from": "Devise non prise en charge.",
    "status": "Statut cible invalide (CONFIRME ou ANNULE attendu).",
    "note": "Note trop longue (240 caractères maximum).",
}


def _validation_message(error: dict[str, Any]) -> str:
    if error["type"] == "value_error" and error["loc"][-1] != "email":
        cause = error.get("ctx", {}).get("error")
        if isinstance(cause, ValueError):
            return str(cause)
    for part in reversed(error["loc"]):
        if part in FIELD_MESSAGES:
            return FIELD_MESSAGES[part]
    return f"Donnée invalide : {'.'.join(str(part) for part in error['loc'][1:]) or 'requête'}."


def _response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": message})


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _response(exc.status_code, exc.message)

    @app.exception_handler(RequestValidationError)
    def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        error = exc.errors()[0]
        if error["type"] == "json_invalid":
            return _response(400, "Le corps de la requête n'est pas un JSON valide.")
        if error["loc"][0] == "path":
            return _response(400, "Identifiant invalide.")
        return _response(422, _validation_message(error))

    @app.exception_handler(HTTPException)
    def handle_http(_: Request, exc: HTTPException) -> JSONResponse:
        messages = {404: "Ressource introuvable.", 405: "Méthode HTTP non autorisée."}
        return _response(exc.status_code, messages.get(exc.status_code, str(exc.detail)))

    @app.exception_handler(IntegrityError)
    def handle_integrity(_: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Contrainte SQL violée : %s", exc.orig)
        return _response(409, "Cette opération est en conflit avec des données existantes.")

    @app.exception_handler(InterfaceError)
    @app.exception_handler(OperationalError)
    def handle_database_down(_: Request, exc: OperationalError) -> JSONResponse:
        logger.error("Base de données indisponible : %s", exc.orig)
        return _response(503, "Base de données momentanément indisponible. Réessayez.")

    @app.exception_handler(Exception)
    def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.error("Erreur inattendue", exc_info=exc)
        return _response(500, "Erreur interne du serveur.")
