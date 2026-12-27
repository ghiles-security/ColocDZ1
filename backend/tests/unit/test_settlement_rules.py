import pytest

from app.core.errors import ConflictError, DomainValidationError, PermissionDeniedError
from app.models.enums import SettlementStatus
from app.services.settlement_rules import (
    SettlementParties,
    assert_amount_within,
    assert_transition,
    max_settlement_amount,
)

DEBTOR, CREDITOR, OTHER = 2, 1, 3
PARTIES = SettlementParties(DEBTOR, CREDITOR, DEBTOR)
PROPOSE, CONFIRME, ANNULE = SettlementStatus


@pytest.mark.parametrize(
    ("target", "actor", "owner"),
    [
        (CONFIRME, CREDITOR, False),
        (CONFIRME, OTHER, True),
        (ANNULE, DEBTOR, False),
        (ANNULE, CREDITOR, False),
        (ANNULE, OTHER, True),
    ],
)
def test_allowed_transitions(target: SettlementStatus, actor: int, owner: bool) -> None:
    assert_transition(PROPOSE, target, PARTIES, actor, owner)


@pytest.mark.parametrize(
    ("target", "actor", "owner"),
    [
        (CONFIRME, DEBTOR, False),
        (CONFIRME, DEBTOR, True),  # créateur du groupe ET débiteur
        (CONFIRME, OTHER, False),
        (ANNULE, OTHER, False),
    ],
)
def test_forbidden_actors(target: SettlementStatus, actor: int, owner: bool) -> None:
    with pytest.raises(PermissionDeniedError):
        assert_transition(PROPOSE, target, PARTIES, actor, owner)


@pytest.mark.parametrize("current", [CONFIRME, ANNULE])
@pytest.mark.parametrize("target", [PROPOSE, CONFIRME, ANNULE])
def test_final_states_cannot_change(current: SettlementStatus, target: SettlementStatus) -> None:
    with pytest.raises(ConflictError):
        assert_transition(current, target, PARTIES, CREDITOR, True)


@pytest.mark.parametrize(
    ("debtor", "creditor", "paying", "receiving", "expected"),
    [
        (-500, 800, 0, 0, 500),
        (-800, 500, 0, 0, 500),
        (-500, 800, 200, 0, 300),
        (-500, 500, 0, 450, 50),
        (-500, 500, 500, 500, 0),
        (300, 500, 0, 0, 0),
        (-300, -200, 0, 0, 0),
    ],
)
def test_maximum_amount(
    debtor: int, creditor: int, paying: int, receiving: int, expected: int
) -> None:
    assert max_settlement_amount(debtor, creditor, paying, receiving) == expected


def test_amount_cannot_exceed_the_maximum() -> None:
    assert_amount_within(500, 500)
    with pytest.raises(DomainValidationError, match=r"dépasse le maximum"):
        assert_amount_within(501, 500)
    with pytest.raises(DomainValidationError, match=r"Aucun remboursement"):
        assert_amount_within(1, 0)
