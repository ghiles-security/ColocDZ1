from fastapi import APIRouter, status

from app.api.deps import CurrentUser, GroupServiceDep, PathId
from app.api.presenters import present_group_detail
from app.schemas.base import DeletedOut
from app.schemas.group import (
    GroupCreatedOut,
    GroupDetailOut,
    GroupIn,
    GroupOut,
    GroupsOut,
    GroupSummaryOut,
    MemberIn,
    MemberOut,
    MembersOut,
)

router = APIRouter(prefix="/groups", tags=["Groupes et membres"])


@router.get("", summary="Lister mes groupes")
def list_groups(user: CurrentUser, service: GroupServiceDep) -> GroupsOut:
    return GroupsOut(
        groups=[
            GroupSummaryOut(
                **GroupOut.model_validate(group).model_dump(),
                member_count=member_count,
                expense_count=expense_count,
                total_dzd_centimes=total,
            )
            for group, member_count, expense_count, total in service.list_for_user(user.id)
        ]
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Créer un groupe")
def create_group(data: GroupIn, user: CurrentUser, service: GroupServiceDep) -> GroupCreatedOut:
    group = service.create(user.id, data.name, data.description, data.category, data.member_emails)
    return GroupCreatedOut(group=GroupOut.model_validate(group))


@router.get("/{group_id}", summary="Détail, soldes et plan de remboursement")
def get_group(group_id: PathId, user: CurrentUser, service: GroupServiceDep) -> GroupDetailOut:
    return present_group_detail(service.get_detail(group_id, user.id))


@router.delete("/{group_id}", summary="Supprimer un groupe (créateur seulement)")
def delete_group(group_id: PathId, user: CurrentUser, service: GroupServiceDep) -> DeletedOut:
    service.delete(group_id, user.id)
    return DeletedOut()


@router.post(
    "/{group_id}/members", status_code=status.HTTP_201_CREATED, summary="Ajouter un membre"
)
def add_member(
    group_id: PathId, data: MemberIn, user: CurrentUser, service: GroupServiceDep
) -> MembersOut:
    members = service.add_member(group_id, user.id, data.email)
    return MembersOut(members=[MemberOut.model_validate(m) for m in members])


@router.delete("/{group_id}/members/{user_id}", summary="Retirer un membre ou quitter le groupe")
def remove_member(
    group_id: PathId, user_id: PathId, user: CurrentUser, service: GroupServiceDep
) -> MembersOut:
    members = service.remove_member(group_id, user.id, user_id)
    return MembersOut(members=[MemberOut.model_validate(m) for m in members])
