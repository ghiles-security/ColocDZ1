from concurrent.futures import ThreadPoolExecutor

import pytest


@pytest.fixture
def indebted(flat):  # type: ignore[no-untyped-def]
    """Amine a payé 3 000 DA pour trois : Sara et Karim lui doivent 1 000 DA chacun."""
    assert flat.spend(flat.amine, "3000").status_code == 201
    return flat


def proposed_id(response) -> int:  # type: ignore[no-untyped-def]
    assert response.status_code == 201, response.text
    return response.json()["settlement"]["id"]


def test_full_lifecycle(indebted) -> None:
    flat = indebted
    settlement_id = proposed_id(flat.propose(flat.sara, flat.amine, "1000"))
    assert flat.nets()[flat.sara.id] == -100_000  # une proposition ne change aucun solde

    assert flat.transition(flat.sara, settlement_id, "CONFIRME").status_code == 403
    confirmed = flat.transition(flat.amine, settlement_id, "CONFIRME")
    assert confirmed.status_code == 200
    assert confirmed.json()["settlement"]["confirmedByUserId"] == flat.amine.id
    assert flat.nets() == {flat.amine.id: 100_000, flat.sara.id: 0, flat.karim.id: -100_000}

    for status in ("CONFIRME", "ANNULE"):
        assert flat.transition(flat.amine, settlement_id, status).status_code == 409


def test_partial_payment_then_the_rest(indebted) -> None:
    flat = indebted
    first = proposed_id(flat.propose(flat.sara, flat.amine, "400.50"))
    flat.transition(flat.amine, first, "CONFIRME")
    assert flat.nets()[flat.sara.id] == -59_950
    assert flat.propose(flat.sara, flat.amine, "599.51").status_code == 422
    rest = proposed_id(flat.propose(flat.sara, flat.amine, "599.50"))
    flat.transition(flat.amine, rest, "CONFIRME")
    assert flat.nets()[flat.sara.id] == 0


def test_overpayment_and_wrong_direction_are_refused(indebted) -> None:
    flat = indebted
    refused = flat.propose(flat.sara, flat.amine, "1000.01")
    assert refused.status_code == 422
    assert "1000.00 DZD" in refused.json()["error"]
    assert flat.propose(flat.amine, flat.sara, "1").status_code == 422
    assert flat.propose(flat.sara, flat.karim, "1").status_code == 422
    assert flat.propose(flat.sara, flat.sara, "1").status_code == 422
    assert flat.propose(flat.sara, flat.amine, "0").status_code == 422


def test_pending_proposals_block_duplicates_until_cancelled(indebted) -> None:
    flat = indebted
    settlement_id = proposed_id(flat.propose(flat.sara, flat.amine, "1000"))
    assert flat.propose(flat.sara, flat.amine, "1000").status_code == 422
    transfer = next(
        t for t in flat.summary()["simplifiedTransfers"] if t["fromUserId"] == flat.sara.id
    )
    assert (transfer["amountDzdCentimes"], transfer["proposableDzdCentimes"]) == (100_000, 0)

    assert flat.transition(flat.karim, settlement_id, "ANNULE").status_code == 403
    assert flat.transition(flat.amine, settlement_id, "ANNULE").status_code == 200
    proposed_id(flat.propose(flat.sara, flat.amine, "1000"))


def test_owner_cannot_confirm_a_payment_he_owes(flat) -> None:
    flat.spend(flat.sara, "300")
    settlement_id = proposed_id(flat.propose(flat.amine, flat.sara, "100"))
    assert flat.transition(flat.amine, settlement_id, "CONFIRME").status_code == 403
    assert flat.transition(flat.sara, settlement_id, "CONFIRME").status_code == 200


def test_confirmation_rechecks_a_debt_that_has_changed(indebted) -> None:
    flat = indebted
    settlement_id = proposed_id(flat.propose(flat.sara, flat.amine, "1000"))
    expense = flat.amine.get(flat.path).json()["expenses"][0]
    assert flat.amine.delete(f"{flat.path}/expenses/{expense['id']}").status_code == 200
    assert flat.transition(flat.amine, settlement_id, "CONFIRME").status_code == 409
    assert set(flat.nets().values()) == {0}
    assert flat.transition(flat.amine, settlement_id, "ANNULE").status_code == 200


def test_simultaneous_proposals_cannot_exceed_the_debt(indebted) -> None:
    flat = indebted
    with ThreadPoolExecutor(8) as pool:
        codes = list(
            pool.map(lambda _: flat.propose(flat.sara, flat.amine, "1000").status_code, range(8))
        )
    assert sorted(codes) == [201] + [422] * 7


def test_simultaneous_confirmations_pay_only_once(indebted) -> None:
    flat = indebted
    settlement_id = proposed_id(flat.propose(flat.sara, flat.amine, "1000"))
    with ThreadPoolExecutor(8) as pool:
        codes = list(
            pool.map(
                lambda _: flat.transition(flat.amine, settlement_id, "CONFIRME").status_code,
                range(8),
            )
        )
    assert sorted(codes) == [200] + [409] * 7
    assert flat.nets()[flat.sara.id] == 0


def test_following_the_plan_settles_everyone(flat) -> None:
    flat.spend(flat.amine, "48000")
    flat.spend(flat.sara, "10000")
    flat.spend(flat.karim, "24", originalCurrency="EUR", participantUserIds=[flat.amine.id])
    by_id = {actor.id: actor for actor in (flat.amine, flat.sara, flat.karim)}
    for transfer in flat.summary()["simplifiedTransfers"]:
        debtor, creditor = by_id[transfer["fromUserId"]], by_id[transfer["toUserId"]]
        amount = f"{transfer['amountDzdCentimes'] / 100:.2f}"
        settlement_id = proposed_id(flat.propose(debtor, creditor, amount))
        assert flat.transition(creditor, settlement_id, "CONFIRME").status_code == 200
    assert set(flat.nets().values()) == {0}
    assert flat.summary()["simplifiedTransfers"] == []
