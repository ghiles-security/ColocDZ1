from concurrent.futures import ThreadPoolExecutor

import pytest


def test_group_lifecycle(flat, register) -> None:
    groups = flat.sara.get("/groups").json()["groups"]
    assert [(g["name"], g["memberCount"], g["expenseCount"]) for g in groups] == [
        ("Coloc Test", 3, 0)
    ]
    nadia = register("Nadia")
    added = flat.sara.post(f"{flat.path}/members", {"email": nadia.email})
    assert added.status_code == 201
    assert len(added.json()["members"]) == 4
    assert flat.sara.post(f"{flat.path}/members", {"email": nadia.email}).status_code == 409
    assert flat.amine.delete(f"{flat.path}/members/{nadia.id}").status_code == 200
    assert nadia.get(flat.path).status_code == 403


def test_unknown_emails_are_reported(flat) -> None:
    created = flat.amine.post("/groups", {"name": "Test", "memberEmails": ["x@example.com"]})
    assert created.status_code == 404
    assert "x@example.com" in created.json()["error"]
    assert flat.amine.post(f"{flat.path}/members", {"email": "x@example.com"}).status_code == 404


def test_outsider_cannot_read_or_change_anything(flat, register) -> None:
    flat.spend(flat.amine, "300")
    settlement = flat.propose(flat.sara, flat.amine, "100").json()["settlement"]
    expense = flat.amine.get(flat.path).json()["expenses"][0]
    bob = register("Bob")
    attempts = [
        bob.get(flat.path),
        bob.delete(flat.path),
        bob.post(f"{flat.path}/members", {"email": bob.email}),
        bob.delete(f"{flat.path}/members/{flat.sara.id}"),
        flat.spend(bob, "10"),
        bob.delete(f"{flat.path}/expenses/{expense['id']}"),
        flat.propose(flat.sara, flat.amine, "10", by=bob),
        flat.transition(bob, settlement["id"], "CONFIRME"),
    ]
    assert [r.status_code for r in attempts] == [403] * len(attempts)


def test_resources_cannot_be_reached_through_another_group(flat) -> None:
    """Sara crée son propre groupe et tente d'y manipuler les données de la colocation."""
    flat.spend(flat.amine, "300")
    expense = flat.amine.get(flat.path).json()["expenses"][0]
    settlement = flat.propose(flat.karim, flat.amine, "100").json()["settlement"]
    other = flat.sara.post("/groups", {"name": "Groupe de Sara"}).json()["group"]["id"]
    assert flat.sara.delete(f"/groups/{other}/expenses/{expense['id']}").status_code == 404
    transition = flat.sara.patch(
        f"/groups/{other}/settlements/{settlement['id']}/transition", {"status": "CONFIRME"}
    )
    assert transition.status_code == 404


def test_only_the_owner_manages_members_and_deletes(flat) -> None:
    assert flat.sara.delete(f"{flat.path}/members/{flat.karim.id}").status_code == 403
    assert flat.sara.delete(flat.path).status_code == 403
    assert flat.amine.delete(f"{flat.path}/members/{flat.amine.id}").status_code == 409
    assert flat.sara.delete(f"{flat.path}/members/{flat.sara.id}").status_code == 200
    assert flat.amine.delete(f"{flat.path}/members/{flat.sara.id}").status_code == 404


def test_member_with_financial_activity_cannot_be_removed(flat) -> None:
    flat.spend(flat.amine, "100", participantUserIds=[flat.sara.id])
    assert flat.amine.delete(f"{flat.path}/members/{flat.sara.id}").status_code == 409
    assert flat.amine.delete(f"{flat.path}/members/{flat.karim.id}").status_code == 200


def test_deleting_a_group_removes_its_content(flat) -> None:
    flat.spend(flat.amine, "300")
    flat.propose(flat.sara, flat.amine, "100")
    assert flat.amine.delete(flat.path).status_code == 200
    assert flat.amine.get(flat.path).status_code == 404
    assert flat.sara.get("/groups").json()["groups"] == []


def test_adding_the_same_member_simultaneously(flat, register) -> None:
    nadia = register("Nadia")
    with ThreadPoolExecutor(6) as pool:
        codes = list(
            pool.map(
                lambda _: flat.amine.post(
                    f"{flat.path}/members", {"email": nadia.email}
                ).status_code,
                range(6),
            )
        )
    assert sorted(codes) == [201] + [409] * 5


@pytest.mark.parametrize(
    ("path", "code"),
    [("/groups/0", 400), ("/groups/abc", 400), ("/groups/99999999999", 400), ("/groups/999", 404)],
)
def test_bad_identifiers(flat, path, code) -> None:
    response = flat.amine.get(path)
    assert response.status_code == code
    assert response.json()["error"]
