import random
from itertools import combinations

import pytest

from app.services.debt_simplifier import (
    EXACT_LIMIT,
    ExpenseEntry,
    Transfer,
    compute_balances,
    compute_direct_debts,
    simplify_debts,
)

A, B, C, D = 1, 2, 3, 4


def minimum_transfers(nets: list[int]) -> int:
    """Oracle indépendant : essaie récursivement tous les sous-groupes de somme nulle."""

    def max_groups(items: tuple[int, ...]) -> int:
        if not items:
            return 0
        first, rest = items[0], items[1:]
        best = 0
        for size in range(len(rest) + 1):
            for chosen in combinations(range(len(rest)), size):
                if first + sum(rest[i] for i in chosen) == 0:
                    others = tuple(v for i, v in enumerate(rest) if i not in chosen)
                    best = max(best, 1 + max_groups(others))
        return best

    active = tuple(net for net in nets if net)
    return len(active) - max_groups(active)


def assert_settles(nets: dict[int, int], transfers: list[Transfer]) -> None:
    remaining = dict(nets)
    for transfer in transfers:
        assert transfer.amount > 0
        assert transfer.from_user_id != transfer.to_user_id
        remaining[transfer.from_user_id] += transfer.amount
        remaining[transfer.to_user_id] -= transfer.amount
    assert all(net == 0 for net in remaining.values())


def test_transitive_debt_becomes_one_transfer() -> None:
    """Exemple du sujet : A doit 500 DA à B, B doit 500 DA à C, donc A paie C."""
    expenses = [ExpenseEntry(B, 50_000, [(A, 50_000)]), ExpenseEntry(C, 50_000, [(B, 50_000)])]
    balances = compute_balances([A, B, C], expenses, [])
    assert len(compute_direct_debts(expenses, [])) == 2
    plan = simplify_debts({u: b.net for u, b in balances.items()})
    assert plan.transfers == [Transfer(A, C, 50_000)]


def test_circular_debts_cancel_out() -> None:
    expenses = [
        ExpenseEntry(B, 100, [(A, 100)]),
        ExpenseEntry(C, 100, [(B, 100)]),
        ExpenseEntry(A, 100, [(C, 100)]),
    ]
    balances = compute_balances([A, B, C], expenses, [])
    assert simplify_debts({u: b.net for u, b in balances.items()}).transfers == []


def test_crossed_debts_and_a_member_who_owes_nothing() -> None:
    expenses = [
        ExpenseEntry(A, 90_000, [(A, 30_000), (B, 30_000), (C, 30_000)]),
        ExpenseEntry(B, 60_000, [(A, 30_000), (B, 30_000)]),
    ]
    balances = compute_balances([A, B, C, D], expenses, [])
    nets = {u: b.net for u, b in balances.items()}
    assert nets == {A: 30_000, B: 0, C: -30_000, D: 0}
    assert simplify_debts(nets).transfers == [Transfer(C, A, 30_000)]


def test_greedy_would_miss_this_optimum() -> None:
    """L'ancienne version proposait 5 virements ici ; 4 suffisent."""
    nets = dict(enumerate([-800, 300, 500, -400, 200, 200], start=1))
    plan = simplify_debts(nets)
    assert_settles(nets, plan.transfers)
    assert len(plan.transfers) == 4
    assert plan.is_optimal


def test_plan_is_the_true_minimum_on_random_groups() -> None:
    generator = random.Random(42)
    for _ in range(300):
        nets = [generator.randint(-6, 6) for _ in range(generator.randint(1, 7))]
        nets.append(-sum(nets))
        by_user = dict(enumerate(nets, start=1))
        plan = simplify_debts(by_user)
        assert_settles(by_user, plan.transfers)
        assert len(plan.transfers) == minimum_transfers(nets), nets


def test_large_groups_fall_back_to_the_heuristic() -> None:
    nets = {user: user for user in range(1, 21)}
    nets[21] = -sum(nets.values())
    plan = simplify_debts(nets)
    assert len(nets) > EXACT_LIMIT
    assert not plan.is_optimal
    assert_settles(nets, plan.transfers)
    assert len(plan.transfers) <= len(nets) - 1


def test_direct_debts_stay_consistent_with_balances_after_a_simplified_payment() -> None:
    """A paie C directement alors qu'il devait à B : C doit désormais transmettre à B."""
    expenses = [ExpenseEntry(B, 100, [(A, 100)]), ExpenseEntry(C, 40, [(B, 40)])]
    settlements = [Transfer(A, C, 40)]
    balances = compute_balances([A, B, C], expenses, settlements)
    from_debts = dict.fromkeys([A, B, C], 0)
    for debt in compute_direct_debts(expenses, settlements):
        from_debts[debt.from_user_id] -= debt.amount
        from_debts[debt.to_user_id] += debt.amount
    assert from_debts == {u: b.net for u, b in balances.items()}


def test_inconsistent_data_is_never_silently_accepted() -> None:
    with pytest.raises(RuntimeError):
        compute_balances([A, B], [ExpenseEntry(A, 100, [(B, 99)])], [])
    with pytest.raises(ValueError):
        simplify_debts({A: 1})
