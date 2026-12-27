"""Données de démonstration : python -m app.db.seed

Ne fait rien si la base contient déjà un utilisateur. Passe par les vrais services,
donc par les mêmes règles métier que l'API.
"""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import RateUnavailableError
from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models import (
    Currency,
    ExpenseCategory,
    GroupCategory,
    PaymentMethod,
    SettlementStatus,
    SplitMode,
    User,
)
from app.schemas.expense import ExactShareIn, ExpenseIn
from app.services.exchange_rate_service import ExchangeRateService, LiveRate
from app.services.expense_service import ExpenseService
from app.services.group_service import GroupService
from app.services.settlement_service import SettlementService

DEMO_PASSWORD = "ColocDZ2026!"  # public par nature : comptes fictifs listés dans le README
# Taux d'exemple. Les dépenses concernées sont marquées MANUAL, jamais « Frankfurter ».
DEMO_EUR_RATE = "150.39"

DEMO_USERS = {
    "amine": "Amine Benali",
    "sara": "Sara Mansouri",
    "karim": "Karim Boudiaf",
    "yasmine": "Yasmine Khelifi",
    "mehdi": "Mehdi Ziani",
}


class _OfflineRateClient:
    """Le seed ne dépend pas du réseau : il utilise le taux d'exemple ci-dessus."""

    def fetch(self, currency: Currency) -> LiveRate:
        raise RateUnavailableError(f"Pas d'appel réseau pendant le seed ({currency}).")


def seed_if_empty(db: Session) -> bool:
    if db.scalar(select(func.count()).select_from(User)):
        return False

    password_hash = hash_password(DEMO_PASSWORD)
    users = {
        key: User(full_name=name, email=f"{key}@colocdz.dz", password_hash=password_hash)
        for key, name in DEMO_USERS.items()
    }
    db.add_all(users.values())
    db.commit()
    ids = {key: user.id for key, user in users.items()}

    _seed_flat(db, ids)
    _seed_trip(db, ids)
    return True


def _expense(
    db: Session,
    group_id: int,
    payer_id: int,
    description: str,
    category: ExpenseCategory,
    amount: str,
    day: date,
    participants: list[int],
    currency: Currency = Currency.DZD,
) -> None:
    ExpenseService(db, ExchangeRateService(db, _OfflineRateClient())).create(
        group_id,
        payer_id,
        ExpenseIn(
            description=description,
            category=category,
            paid_by_user_id=payer_id,
            original_currency=currency,
            original_amount=amount,
            expense_date=day,
            split_mode=SplitMode.EQUAL,
            participant_user_ids=participants,
            manual_rate=DEMO_EUR_RATE,
        ),
    )


def _seed_flat(db: Session, ids: dict[str, int]) -> None:
    amine, sara, karim, yasmine = (ids[k] for k in ("amine", "sara", "karim", "yasmine"))
    group = GroupService(db).create(
        amine,
        "Coloc Bab Ezzouar F3",
        "Appartement étudiants USTHB — loyer, charges Sonelgaz/SEAAL, fibre et courses communes.",
        GroupCategory.COLOCATION,
        ["sara@colocdz.dz", "karim@colocdz.dz", "yasmine@colocdz.dz"],
    )
    everyone = [amine, sara, karim, yasmine]
    _expense(
        db,
        group.id,
        amine,
        "Loyer Décembre + Charges immeuble",
        ExpenseCategory.LOYER,
        "48000",
        date(2026, 12, 1),
        everyone,
    )
    # 10 000 DA / 3 : 3 333,34 + 3 333,33 + 3 333,33
    _expense(
        db,
        group.id,
        sara,
        "Courses hebdomadaires (Superette & Légumes)",
        ExpenseCategory.COURSES,
        "10000",
        date(2026, 12, 3),
        [sara, karim, yasmine],
    )
    _expense(
        db,
        group.id,
        karim,
        "Serveur VPS & Nom de domaine PFE",
        ExpenseCategory.FACTURES,
        "24",
        date(2026, 12, 4),
        [amine, sara, karim],
        Currency.EUR,
    )
    # Parts personnalisées : Karim a un chauffage électrique.
    ExpenseService(db, ExchangeRateService(db, _OfflineRateClient())).create(
        group.id,
        yasmine,
        ExpenseIn(
            description="Facture Sonelgaz Électricité & Gaz (T4)",
            category=ExpenseCategory.FACTURES,
            paid_by_user_id=yasmine,
            original_amount="4250",
            expense_date=date(2026, 12, 5),
            split_mode=SplitMode.EXACT,
            exact_shares=[
                ExactShareIn(user_id=amine, amount_dzd="1000"),
                ExactShareIn(user_id=sara, amount_dzd="1000"),
                ExactShareIn(user_id=karim, amount_dzd="1250"),
                ExactShareIn(user_id=yasmine, amount_dzd="1000"),
            ],
        ),
    )

    settlements = SettlementService(db)
    paid = settlements.propose(
        group.id,
        yasmine,
        yasmine,
        amine,
        "6000",
        PaymentMethod.BARIDIMOB,
        "Avance part loyer décembre via BaridiMob",
    )
    settlements.transition(group.id, amine, paid.id, SettlementStatus.CONFIRME)
    settlements.propose(
        group.id,
        karim,
        karim,
        amine,
        "5000",
        PaymentMethod.ESPECES,
        "Remise en main propre devant la fac",
    )


def _seed_trip(db: Session, ids: dict[str, int]) -> None:
    amine, yasmine, mehdi = (ids[k] for k in ("amine", "yasmine", "mehdi"))
    group = GroupService(db).create(
        yasmine,
        "Week-end Béjaïa & Cap Carbon",
        "Sortie post-examens à Béjaïa — carburant, hébergement et restauration.",
        GroupCategory.VOYAGE,
        ["amine@colocdz.dz", "mehdi@colocdz.dz"],
    )
    everyone = [amine, yasmine, mehdi]
    _expense(
        db,
        group.id,
        yasmine,
        "Réservation Appartement Corniche",
        ExpenseCategory.LOYER,
        "85",
        date(2026, 12, 2),
        everyone,
        Currency.EUR,
    )
    _expense(
        db,
        group.id,
        mehdi,
        "Carburant Aller-Retour + Péage",
        ExpenseCategory.TRANSPORT,
        "3900",
        date(2026, 12, 6),
        everyone,
    )
    _expense(
        db,
        group.id,
        amine,
        "Dîner Poissonnerie du Port",
        ExpenseCategory.RESTAURATION,
        "6600",
        date(2026, 12, 6),
        everyone,
    )


def main() -> None:
    with get_session_factory()() as db:
        created = seed_if_empty(db)
    print("Données de démonstration créées." if created else "Base déjà remplie : rien à faire.")


if __name__ == "__main__":
    main()
