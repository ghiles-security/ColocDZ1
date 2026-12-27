from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import DbSession

router = APIRouter(tags=["Système"])


@router.get("/health", summary="Le serveur est-il réveillé ? (sans accès à la base)")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "colocdz-api"}


@router.get("/health/ready", summary="La base répond-elle ? (503 sinon)")
def ready(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
