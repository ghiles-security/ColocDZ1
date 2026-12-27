"""Soldes nets et simplification du graphe de dettes. Logique pure, sans base ni HTTP.

Convention : solde > 0 = créditeur (on lui doit), solde < 0 = débiteur (il doit).

Principe de l'optimum. Si n membres ont un solde non nul et qu'on les répartit en k
sous-groupes dont la somme vaut zéro, chaque sous-groupe de taille m se règle en m - 1
virements, soit n - k au total. Minimiser les virements revient à maximiser k.
Ce problème est NP-difficile : on le résout exactement jusqu'à EXACT_LIMIT soldes,
au-delà on garde l'heuristique gloutonne (au plus n - 1 virements).
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

EXACT_LIMIT = 12  # 2^12 x 12, soit environ 49 000 opérations


@dataclass
class MemberBalance:
    user_id: int
    total_paid: int = 0
    total_share: int = 0
    settlements_paid: int = 0
    settlements_received: int = 0

    @property
    def net(self) -> int:
        return (
            self.total_paid - self.total_share + self.settlements_paid - self.settlements_received
        )


@dataclass(frozen=True)
class ExpenseEntry:
    payer_id: int
    amount: int
    shares: Sequence[tuple[int, int]]  # (user_id, centimes)


@dataclass(frozen=True)
class Transfer:
    from_user_id: int
    to_user_id: int
    amount: int


@dataclass(frozen=True)
class SimplifiedPlan:
    transfers: list[Transfer]
    is_optimal: bool


def compute_balances(
    member_ids: Iterable[int],
    expenses: Iterable[ExpenseEntry],
    confirmed_settlements: Iterable[Transfer],
) -> dict[int, MemberBalance]:
    balances = {user_id: MemberBalance(user_id) for user_id in member_ids}
    for expense in expenses:
        balances[expense.payer_id].total_paid += expense.amount
        for user_id, amount in expense.shares:
            balances[user_id].total_share += amount
    for settlement in confirmed_settlements:
        balances[settlement.from_user_id].settlements_paid += settlement.amount
        balances[settlement.to_user_id].settlements_received += settlement.amount

    drift = sum(balance.net for balance in balances.values())
    if drift != 0:
        raise RuntimeError(f"Invariant violé : la somme des soldes vaut {drift} centimes.")
    return balances


def compute_direct_debts(
    expenses: Iterable[ExpenseEntry], confirmed_settlements: Iterable[Transfer]
) -> list[Transfer]:
    """Dettes brutes, avant simplification : chaque participant doit sa part au payeur.

    Un remboursement réduit la dette directe correspondante. S'il la dépasse (il suivait
    le plan simplifié), l'excédent devient une créance inverse : le graphe reste cohérent
    avec les soldes nets.
    """
    debts: defaultdict[tuple[int, int], int] = defaultdict(int)
    for expense in expenses:
        for user_id, amount in expense.shares:
            if user_id != expense.payer_id and amount > 0:
                debts[user_id, expense.payer_id] += amount
    for settlement in confirmed_settlements:
        pair = (settlement.from_user_id, settlement.to_user_id)
        reduction = min(debts[pair], settlement.amount)
        debts[pair] -= reduction
        debts[pair[1], pair[0]] += settlement.amount - reduction
    transfers = [Transfer(a, b, amount) for (a, b), amount in debts.items() if amount > 0]
    return sorted(transfers, key=lambda t: (-t.amount, t.from_user_id, t.to_user_id))


def simplify_debts(net_balances: dict[int, int]) -> SimplifiedPlan:
    remaining = {user_id: net for user_id, net in net_balances.items() if net != 0}
    if sum(remaining.values()) != 0:
        raise ValueError("La somme des soldes doit être nulle.")

    # Phase 1 : deux soldes opposés s'annulent en un virement. Cela ne fait jamais
    # perdre l'optimum : isoler {a, -a} ne diminue pas le nombre de sous-groupes nuls.
    transfers = _match_opposites(remaining)

    # Phase 2 : partition optimale en sous-groupes de somme nulle, puis glouton dans chacun.
    entries = sorted(remaining.items())
    is_optimal = len(entries) <= EXACT_LIMIT
    groups = _zero_sum_partition(entries) if is_optimal else [entries]
    for group in groups:
        transfers.extend(_settle_greedily(group))

    transfers.sort(key=lambda t: (-t.amount, t.from_user_id, t.to_user_id))
    return SimplifiedPlan(transfers, is_optimal)


def _match_opposites(remaining: dict[int, int]) -> list[Transfer]:
    """Retire de `remaining` les paires (débiteur, créditeur) de même montant."""
    creditors: defaultdict[int, list[int]] = defaultdict(list)
    for user_id, net in sorted(remaining.items(), reverse=True):
        if net > 0:
            creditors[net].append(user_id)

    transfers = []
    for user_id, net in sorted(remaining.items()):
        if net < 0 and creditors[-net]:
            creditor_id = creditors[-net].pop()
            transfers.append(Transfer(user_id, creditor_id, -net))
            del remaining[user_id], remaining[creditor_id]
    return transfers


def _zero_sum_partition(entries: Sequence[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    """Programmation dynamique sur les sous-ensembles, en O(2^n x n).

    best[mask] = nombre maximal de sous-ensembles de somme nulle rencontrés en
    construisant `mask` élément par élément. Le bit i de `mask` représente entries[i].
    """
    n = len(entries)
    if n == 0:
        return []
    size = 1 << n
    sums = [0] * size
    best = [0] * size
    last = [0] * size
    for mask in range(1, size):
        low = (mask & -mask).bit_length() - 1
        sums[mask] = sums[mask & (mask - 1)] + entries[low][1]
        best_previous = -1
        for i in range(n):
            if mask >> i & 1 and best[mask ^ (1 << i)] > best_previous:
                best_previous = best[mask ^ (1 << i)]
                last[mask] = i
        best[mask] = best_previous + (1 if sums[mask] == 0 else 0)

    # On remonte le chemin : chaque masque de somme nulle ouvre un nouveau sous-groupe.
    groups: list[list[tuple[int, int]]] = []
    mask = size - 1
    while mask:
        if sums[mask] == 0:
            groups.append([])
        groups[-1].append(entries[last[mask]])
        mask ^= 1 << last[mask]
    return groups


def _settle_greedily(group: Sequence[tuple[int, int]]) -> list[Transfer]:
    """Plus gros débiteur vers plus gros créditeur : au plus len(group) - 1 virements."""
    debtors = [[-net, user_id] for user_id, net in group if net < 0]
    creditors = [[net, user_id] for user_id, net in group if net > 0]
    transfers = []
    while debtors and creditors:
        debtors.sort(key=lambda d: (-d[0], d[1]))
        creditors.sort(key=lambda c: (-c[0], c[1]))
        debtor, creditor = debtors[0], creditors[0]
        amount = min(debtor[0], creditor[0])
        transfers.append(Transfer(debtor[1], creditor[1], amount))
        debtor[0] -= amount
        creditor[0] -= amount
        if debtor[0] == 0:
            debtors.pop(0)
        if creditor[0] == 0:
            creditors.pop(0)
    return transfers
