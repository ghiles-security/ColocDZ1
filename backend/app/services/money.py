"""Arithmétique financière exacte : Decimal à l'entrée, centimes entiers ensuite.

Aucun float n'intervient. 1 DZD = 100 centimes ; 100,00 % = 10 000 points de base (bps).
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.core.errors import DomainValidationError

RATE_SCALE = 1_000_000  # un taux est stocké en millionièmes
FULL_PERCENTAGE_BPS = 10_000
MAX_CENTIMES = 10**13  # 100 milliards DZD : reste exact aussi côté JavaScript

_DECIMAL_PATTERN = re.compile(r"\d{1,15}(\.\d+)?", re.ASCII)


@dataclass(frozen=True)
class ShareAmount:
    user_id: int
    share_dzd_centimes: int
    percentage_bps: int | None = None


def _parse_decimal(value: str | int, label: str) -> Decimal:
    normalized = re.sub(r"\s+", "", str(value)).replace(",", ".", 1)
    if not _DECIMAL_PATTERN.fullmatch(normalized):
        raise DomainValidationError(f"{label} invalide : nombre positif attendu.")
    return Decimal(normalized)


def parse_centimes(value: str | int, label: str = "Montant") -> int:
    """« 1250,50 » -> 125050. Refuse plus de deux décimales plutôt que d'arrondir."""
    scaled = _parse_decimal(value, label) * 100
    if scaled != scaled.to_integral_value():
        raise DomainValidationError(f"{label} : deux décimales au maximum.")
    if scaled > MAX_CENTIMES:
        raise DomainValidationError(f"{label} trop élevé.")
    return int(scaled)


def rate_to_micros(rate: Decimal) -> int:
    """150.39 -> 150390000, arrondi au millionième le plus proche."""
    micros = int((rate * RATE_SCALE).to_integral_value(rounding=ROUND_HALF_UP))
    if not 0 < micros <= MAX_CENTIMES:
        raise DomainValidationError("Le taux de change est hors limites.")
    return micros


def parse_rate_micros(value: str | int) -> int:
    return rate_to_micros(_parse_decimal(value, "Taux de change"))


def format_centimes(centimes: int) -> str:
    sign = "-" if centimes < 0 else ""
    whole, fraction = divmod(abs(centimes), 100)
    return f"{sign}{whole}.{fraction:02d}"


def convert_to_dzd(original_centimes: int, rate_micros: int) -> int:
    """Produit exact en entiers, puis arrondi au centime le plus proche."""
    result = (original_centimes * rate_micros + RATE_SCALE // 2) // RATE_SCALE
    if not 0 < result <= MAX_CENTIMES:
        raise DomainValidationError("Le montant converti en DZD est hors limites.")
    return result


def split_equal(total: int, user_ids: Sequence[int]) -> list[ShareAmount]:
    """Division entière ; les centimes restants vont un par un aux premiers participants."""
    unique_ids = list(dict.fromkeys(user_ids))
    if not unique_ids:
        raise DomainValidationError("Au moins un participant est requis.")
    base, remainder = divmod(total, len(unique_ids))
    return [
        ShareAmount(user_id, base + (1 if index < remainder else 0))
        for index, user_id in enumerate(unique_ids)
    ]


def split_exact(total: int, shares: Sequence[tuple[int, int]]) -> list[ShareAmount]:
    """Montants choisis par l'utilisateur : leur somme doit égaler le total."""
    _reject_duplicates([user_id for user_id, _ in shares])
    actual = sum(amount for _, amount in shares)
    if actual != total:
        raise DomainValidationError(
            f"La somme des parts ({format_centimes(actual)} DZD) doit égaler exactement "
            f"le montant payé ({format_centimes(total)} DZD)."
        )
    return [ShareAmount(user_id, amount) for user_id, amount in shares]


def split_percentage(total: int, shares: Sequence[tuple[int, int]]) -> list[ShareAmount]:
    """Méthode du plus grand reste (Hamilton).

    Un pourcentage arrondi à deux décimales s'écarte de sa valeur réelle d'au plus
    0,5 bps. Avec n participants, un total comme 99,99 % (3 x 33,33) est donc légitime
    si l'écart à 100 % ne dépasse pas n x 0,5 bps. Les parts sont calculées au prorata
    du total saisi : leur somme égale toujours exactement le montant de la dépense.
    """
    _reject_duplicates([user_id for user_id, _ in shares])
    total_bps = sum(bps for _, bps in shares)
    active = sum(1 for _, bps in shares if bps > 0)
    if active == 0 or 2 * abs(total_bps - FULL_PERCENTAGE_BPS) > active:
        raise DomainValidationError(
            "La somme des pourcentages doit être égale à 100 % "
            f"(actuellement {format_centimes(total_bps)} %)."
        )

    floors = [total * bps // total_bps for _, bps in shares]
    remainders = [total * bps % total_bps for _, bps in shares]
    missing = total - sum(floors)
    by_remainder = sorted(range(len(shares)), key=lambda i: (-remainders[i], i))
    for index in by_remainder[:missing]:
        floors[index] += 1

    return [
        ShareAmount(user_id, amount, bps)
        for (user_id, bps), amount in zip(shares, floors, strict=True)
    ]


def _reject_duplicates(user_ids: Sequence[int]) -> None:
    if not user_ids:
        raise DomainValidationError("Aucune part définie.")
    if len(set(user_ids)) != len(user_ids):
        raise DomainValidationError("Membre dupliqué dans la répartition.")
