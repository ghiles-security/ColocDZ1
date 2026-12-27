"""Machine à états des règlements et plafond des montants. Logique pure."""

from dataclasses import dataclass

from app.core.errors import ConflictError, DomainValidationError, PermissionDeniedError
from app.models.enums import SettlementStatus
from app.services.money import format_centimes

ALLOWED_TRANSITIONS: dict[SettlementStatus, frozenset[SettlementStatus]] = {
    SettlementStatus.PROPOSE: frozenset({SettlementStatus.CONFIRME, SettlementStatus.ANNULE}),
    SettlementStatus.CONFIRME: frozenset(),
    SettlementStatus.ANNULE: frozenset(),
}


@dataclass(frozen=True)
class SettlementParties:
    from_user_id: int
    to_user_id: int
    proposed_by_user_id: int


def assert_transition(
    current: SettlementStatus,
    target: SettlementStatus,
    parties: SettlementParties,
    actor_id: int,
    actor_is_owner: bool,
) -> None:
    """Vérifie la transition (409), puis le droit de l'acteur (403)."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ConflictError(
            f"Transition interdite : un règlement « {current} » ne peut pas passer à « {target} »."
        )

    if target is SettlementStatus.CONFIRME:
        # Un débiteur ne valide jamais son propre paiement, même s'il a créé le groupe.
        if actor_id == parties.from_user_id:
            raise PermissionDeniedError(
                "Le débiteur ne peut pas confirmer son propre remboursement."
            )
        if actor_id != parties.to_user_id and not actor_is_owner:
            raise PermissionDeniedError(
                "Seul le bénéficiaire ou le créateur du groupe peut confirmer la réception."
            )
        return

    involved = {parties.from_user_id, parties.to_user_id, parties.proposed_by_user_id}
    if actor_id not in involved and not actor_is_owner:
        raise PermissionDeniedError(
            "Seules les personnes concernées ou le créateur du groupe peuvent annuler ce règlement."
        )


def max_settlement_amount(
    debtor_net: int, creditor_net: int, debtor_pending: int = 0, creditor_pending: int = 0
) -> int:
    """Le plus petit de : ce que le débiteur doit encore, ce que le créditeur attend encore.

    `*_pending` retranche les propositions en attente, pour empêcher les doublons.
    """
    return max(0, min(-debtor_net - debtor_pending, creditor_net - creditor_pending))


def assert_amount_within(amount: int, maximum: int) -> None:
    if amount <= maximum:
        return
    if maximum == 0:
        raise DomainValidationError(
            "Aucun remboursement possible entre ces deux membres : la dette est nulle "
            "ou déjà couverte par un règlement en attente."
        )
    raise DomainValidationError(
        f"Le règlement ({format_centimes(amount)} DZD) dépasse le maximum possible "
        f"entre ces deux membres ({format_centimes(maximum)} DZD)."
    )
