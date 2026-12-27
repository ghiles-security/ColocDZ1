"""Types communs. L'API parle camelCase (JavaScript), le Python reste en snake_case."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
from pydantic.alias_generators import to_camel

MAX_DB_INTEGER = 2**31 - 1


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class RequestModel(ApiModel):
    """Base des corps de requête. Les champs inconnus sont ignorés."""


def _reject_unstorable(value: object) -> object:
    """PostgreSQL refuse le caractère NUL et l'UTF-8 invalide : erreur 422 et non 500."""
    if isinstance(value, str) and ("\x00" in value or not _is_valid_utf8(value)):
        raise ValueError("Le texte contient des caractères interdits.")
    return value


def _is_valid_utf8(value: str) -> bool:
    try:
        value.encode()
    except UnicodeEncodeError:
        return False
    return True


def _strip(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


RawText = Annotated[str, BeforeValidator(_reject_unstorable)]  # conservé tel quel
Text = Annotated[RawText, BeforeValidator(_strip)]
EntityId = Annotated[int, Field(ge=1, le=MAX_DB_INTEGER)]
# Montants reçus en texte ("1250.50") ou entier : jamais en float.
DecimalInput = Annotated[str, Field(max_length=40)] | Annotated[int, Field(strict=True)]


class DeletedOut(ApiModel):
    deleted: bool = True


class ErrorOut(ApiModel):
    error: str
