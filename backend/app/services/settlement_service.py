from sqlalchemy.orm import Session

from app.core.errors import ConflictError, DomainValidationError, NotFoundError
from app.models import MemberRole, PaymentMethod, Settlement, SettlementStatus
from app.repositories.settlement_repository import SettlementRepository
from app.services.group_service import GroupService
from app.services.money import format_centimes, parse_centimes
from app.services.settlement_rules import (
    SettlementParties,
    assert_amount_within,
    assert_transition,
)


class SettlementService:
    """Toutes les écritures verrouillent d'abord le groupe (SELECT ... FOR UPDATE).

    Deux demandes simultanées sont ainsi traitées l'une après l'autre : la seconde
    recalcule les soldes après la première et ne peut pas rembourser deux fois.
    """

    def __init__(self, db: Session) -> None:
        self._db = db
        self._groups = GroupService(db)
        self._settlements = SettlementRepository(db)

    def propose(
        self,
        group_id: int,
        actor_id: int,
        from_user_id: int,
        to_user_id: int,
        amount_dzd: str | int,
        method: PaymentMethod,
        note: str,
    ) -> Settlement:
        self._groups.require_member(group_id, actor_id, lock=True)
        if from_user_id == to_user_id:
            raise DomainValidationError(
                "Le débiteur et le bénéficiaire doivent être deux personnes différentes."
            )
        amount = parse_centimes(amount_dzd)
        if amount == 0:
            raise DomainValidationError("Le montant du règlement doit être supérieur à 0.")

        finances = self._groups.get_finances(group_id)
        if not {from_user_id, to_user_id} <= finances.balances.keys():
            raise DomainValidationError("Les deux personnes doivent être membres du groupe.")
        assert_amount_within(
            amount, finances.max_amount(from_user_id, to_user_id, include_pending=True)
        )

        settlement = self._settlements.add(
            Settlement(
                group_id=group_id,
                from_user_id=from_user_id,
                to_user_id=to_user_id,
                amount_dzd_centimes=amount,
                method=method,
                note=note,
                proposed_by_user_id=actor_id,
            )
        )
        self._db.commit()
        return settlement

    def transition(
        self, group_id: int, actor_id: int, settlement_id: int, target: SettlementStatus
    ) -> Settlement:
        _, member = self._groups.require_member(group_id, actor_id, lock=True)
        settlement = self._settlements.find_in_group(group_id, settlement_id)
        if settlement is None:
            raise NotFoundError("Règlement introuvable.")

        assert_transition(
            settlement.status,
            target,
            SettlementParties(
                settlement.from_user_id, settlement.to_user_id, settlement.proposed_by_user_id
            ),
            actor_id,
            actor_is_owner=member.role is MemberRole.OWNER,
        )

        if target is SettlementStatus.CONFIRME:
            # La dette a pu diminuer depuis la proposition (dépense supprimée, par exemple).
            maximum = self._groups.get_finances(group_id).max_amount(
                settlement.from_user_id, settlement.to_user_id, include_pending=False
            )
            if settlement.amount_dzd_centimes > maximum:
                raise ConflictError(
                    "La dette a changé depuis cette proposition : elle ne permet plus que "
                    f"{format_centimes(maximum)} DZD. Annulez ce règlement et proposez-en un autre."
                )
            settlement.confirmed_by_user_id = actor_id

        settlement.status = target
        self._db.commit()
        self._db.refresh(settlement)
        return settlement
