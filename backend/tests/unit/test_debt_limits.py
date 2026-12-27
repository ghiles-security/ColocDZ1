import pytest

from app.services.debt_simplifier import (
    EXACT_LIMIT,
    ExpenseEntry,
    compute_balances,
    simplify_debts,
)


def _net_after_transfers(balances: dict[int, int], transfers) -> dict[int, int]:
    result = dict(balances)
    for t in transfers:
        result[t.from_user_id] += t.amount
        result[t.to_user_id] -= t.amount
    return result


def test_simplify_debts_empty_and_zero_balances():
    plan_empty = simplify_debts({})
    assert plan_empty.transfers == []
    assert plan_empty.is_optimal is True

    plan_zeros = simplify_debts({1: 0, 2: 0, 3: 0})
    assert plan_zeros.transfers == []
    assert plan_zeros.is_optimal is True


def test_simplify_debts_raises_on_nonzero_sum():
    with pytest.raises(ValueError, match="La somme des soldes doit être nulle"):
        simplify_debts({1: 100, 2: -50})


def test_simplify_debts_exact_at_limit():
    # EXACT_LIMIT = 12 soldes non nuls sans paires opposées
    balances = {i: 100 + i for i in range(1, EXACT_LIMIT)}
    balances[EXACT_LIMIT] = -sum(balances.values())

    plan = simplify_debts(balances)

    assert plan.is_optimal is True
    assert len(plan.transfers) <= EXACT_LIMIT - 1
    assert all(v == 0 for v in _net_after_transfers(balances, plan.transfers).values())


def test_simplify_debts_greedy_above_limit():
    # 13 soldes non nuls sans paires opposées -> dépasse EXACT_LIMIT
    count = EXACT_LIMIT + 1
    balances = {i: 100 + i for i in range(1, count)}
    balances[count] = -sum(balances.values())

    plan = simplify_debts(balances)

    assert plan.is_optimal is False
    assert len(plan.transfers) <= count - 1
    assert all(v == 0 for v in _net_after_transfers(balances, plan.transfers).values())


def test_compute_balances_raises_on_invariant_violation():
    expense = ExpenseEntry(payer_id=1, amount=1000, shares=[(1, 400), (2, 400)])
    with pytest.raises(RuntimeError, match="Invariant violé"):
        compute_balances([1, 2], [expense], [])
