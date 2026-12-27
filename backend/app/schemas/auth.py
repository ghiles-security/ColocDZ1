from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field

from app.core.security import BCRYPT_MAX_BYTES
from app.schemas.base import ApiModel, RawText, RequestModel, Text


def _fits_bcrypt(value: str) -> str:
    if len(value.encode()) > BCRYPT_MAX_BYTES:
        raise ValueError("Mot de passe trop long (72 octets au maximum).")
    return value


Email = Annotated[EmailStr, Field(max_length=120), AfterValidator(str.lower)]


class RegisterIn(RequestModel):
    full_name: Annotated[Text, Field(min_length=2, max_length=80)]
    email: Email
    # Un mot de passe est conservé tel quel, espaces compris.
    password: Annotated[RawText, Field(min_length=8), AfterValidator(_fits_bcrypt)]


class LoginIn(RequestModel):
    email: Email
    password: Annotated[RawText, Field(min_length=1, max_length=1000)]


class UserOut(ApiModel):
    id: int
    full_name: str
    email: str
    created_at: datetime


class AuthOut(ApiModel):
    user: UserOut
    token: str


class MeOut(ApiModel):
    user: UserOut


class UsersOut(ApiModel):
    users: list[UserOut]
