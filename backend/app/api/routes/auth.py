from fastapi import APIRouter, status

from app.api.deps import AuthServiceDep, CurrentUser
from app.schemas.auth import AuthOut, LoginIn, MeOut, RegisterIn, UserOut, UsersOut

router = APIRouter(tags=["Authentification"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED, summary="Créer un compte")
def register(data: RegisterIn, auth: AuthServiceDep) -> AuthOut:
    user, token = auth.register(data.full_name, data.email, data.password)
    return AuthOut(user=UserOut.model_validate(user), token=token)


@router.post("/auth/login", summary="Se connecter et obtenir un JWT")
def login(data: LoginIn, auth: AuthServiceDep) -> AuthOut:
    user, token = auth.login(data.email, data.password)
    return AuthOut(user=UserOut.model_validate(user), token=token)


@router.get("/auth/me", summary="Profil de l'utilisateur connecté")
def me(user: CurrentUser) -> MeOut:
    return MeOut(user=UserOut.model_validate(user))


@router.get("/users/search", summary="Chercher parmi ses connaissances, ou par email exact")
def search_users(user: CurrentUser, auth: AuthServiceDep, q: str = "") -> UsersOut:
    found = auth.search_users(user.id, q)
    return UsersOut(users=[UserOut.model_validate(item) for item in found])
