"""Arithmétique exacte. Reprend tous les cas des anciens tests TypeScript, et les étend."""

import random
from decimal import Decimal

import pytest

from app.core.errors import DomainValidationError
from app.services.money import (
    convert_to_dzd,
    format_centimes,
    parse_centimes,
    parse_rate_micros,
    rate_to_micros,
    split_equal,
    split_exact,
    split_percentage,
)


def amounts(shares) -> list[int]:  # type: ignore[no-untyped-def]
    return [share.share_dzd_centimes for share in shares]


@pytest.mark.parametrize(
    ("text", "centimes"),
    [
        ("19.99", 1999),
        ("1250,5", 125050),
        ("0.01", 1),
        ("0.29", 29),  # 0.29 * 100 vaut 28.999999999999996 en float
        ("1 250.50", 125050),
        ("10.500", 1050),
        (48000, 4_800_000),
    ],
)
def test_parses_amounts_exactly(text: str | int, centimes: int) -> None:
    assert parse_centimes(text) == centimes


@pytest.mark.parametrize(
    "text", ["10.123", "-5", "abc", "", "1e5", "NaN", "Infinity", "1.2.3", "٣", "9" * 15]
)
def test_rejects_invalid_amounts(text: str) -> None:
    with pytest.raises(DomainValidationError):
        parse_centimes(text)


def test_formats_centimes() -> None:
    assert [format_centimes(c) for c in (1999, 333334, 5, -150)] == [
        "19.99",
        "3333.34",
        "0.05",
        "-1.50",
    ]


def test_equal_split_between_three_members_loses_no_centime() -> None:
    assert amounts(split_equal(1_000_000, [1, 2, 3])) == [333_334, 333_333, 333_333]


def test_equal_split_of_one_centime() -> None:
    assert amounts(split_equal(1, [1, 2, 3])) == [1, 0, 0]


def test_equal_split_ignores_repeated_participants_and_requires_one() -> None:
    assert amounts(split_equal(100, [1, 1, 2])) == [50, 50]
    with pytest.raises(DomainValidationError):
        split_equal(100, [])


def test_exact_split_must_match_the_total() -> None:
    assert amounts(split_exact(100_000, [(1, 60_000), (2, 40_000)])) == [60_000, 40_000]
    with pytest.raises(DomainValidationError):
        split_exact(100_000, [(1, 50_000), (2, 49_999)])
    with pytest.raises(DomainValidationError):
        split_exact(100, [(1, 50), (1, 50)])
    with pytest.raises(DomainValidationError):
        split_exact(100, [])


@pytest.mark.parametrize(
    "percentages",
    [
        [3333, 3333, 3333],  # 99,99 % : trois tiers arrondis
        [3333, 3333, 3334],
        [1667] * 6,  # 100,02 %
        [1429] * 7,  # 100,03 %
        [10_000, 0],
        [6250, 2500, 1250],
    ],
)
def test_percentages_rounded_for_display_still_cover_the_exact_total(
    percentages: list[int],
) -> None:
    for total in (1, 100_001, 1_000_000):
        shares = split_percentage(total, list(enumerate(percentages, start=1)))
        assert sum(amounts(shares)) == total


@pytest.mark.parametrize("percentages", [[5000, 4000], [3333, 3333], [0, 0], [9998, 0], [6000] * 2])
def test_percentages_really_different_from_100_are_rejected(percentages: list[int]) -> None:
    with pytest.raises(DomainValidationError):
        split_percentage(100_000, list(enumerate(percentages, start=1)))


def test_percentages_give_remainder_to_the_largest_fraction() -> None:
    # 1,01 DZD : 50,5 / 25,25 / 25,25 centimes -> le centime restant va au premier.
    assert amounts(split_percentage(101, [(1, 5000), (2, 2500), (3, 2500)])) == [51, 25, 25]


def test_converts_with_exact_rounding() -> None:
    assert convert_to_dzd(2400, 150_390_000) == 360_936
    assert convert_to_dzd(1000, 138_825_000) == 138_825
    assert convert_to_dzd(1, 1_500_000) == 2  # 1,5 centime arrondi au supérieur
    with pytest.raises(DomainValidationError):
        convert_to_dzd(1, 1)


def test_rate_keeps_six_decimals() -> None:
    assert parse_rate_micros("150,39") == 150_390_000
    assert rate_to_micros(Decimal("0.0000015")) == 2
    with pytest.raises(DomainValidationError):
        parse_rate_micros("0")


def test_every_split_preserves_the_total_on_random_inputs() -> None:
    generator = random.Random(2026)
    for _ in range(500):
        total = generator.randint(1, 10**9)
        members = list(range(1, generator.randint(2, 12)))
        equal = amounts(split_equal(total, members))
        assert sum(equal) == total
        assert max(equal) - min(equal) <= 1

        cuts = sorted(generator.randint(0, 10_000) for _ in members[1:])
        bps = [b - a for a, b in zip([0, *cuts], [*cuts, 10_000], strict=True)]
        shares = amounts(split_percentage(total, list(zip(members, bps, strict=True))))
        assert sum(shares) == total
        for share, weight in zip(shares, bps, strict=True):
            assert abs(share * 10_000 - total * weight) < 10_000  # moins d'un centime d'écart
