from fastapi import APIRouter, status

from app.api.deps import CurrentUser, PathId, SettlementServiceDep
from app.schemas.settlement import (
    SettlementIn,
    SettlementOut,
    SettlementResultOut,
    TransitionIn,
)

router = APIRouter(prefix="/groups/{group_id}/settlements", tags=["Règlements"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Proposer un règlement")
def propose_settlement(
    group_id: PathId, data: SettlementIn, user: CurrentUser, service: SettlementServiceDep
) -> SettlementResultOut:
    settlement = service.propose(
        group_id,
        user.id,
        data.from_user_id,
        data.to_user_id,
        data.amount_dzd,
        data.method,
        data.note,
    )
    return SettlementResultOut(settlement=SettlementOut.model_validate(settlement))


@router.patch("/{settlement_id}/transition", summary="Confirmer ou annuler un règlement")
def transition_settlement(
    group_id: PathId,
    settlement_id: PathId,
    data: TransitionIn,
    user: CurrentUser,
    service: SettlementServiceDep,
) -> SettlementResultOut:
    settlement = service.transition(group_id, user.id, settlement_id, data.status)
    return SettlementResultOut(settlement=SettlementOut.model_validate(settlement))
