from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, ExpenseServiceDep, PathId, RateServiceDep
from app.models.enums import Currency
from app.schemas.base import DeletedOut
from app.schemas.expense import ExpenseCreatedOut, ExpenseIn, ExpenseOut, RateOut
from app.services.money import convert_to_dzd, parse_centimes

router = APIRouter(tags=["Dépenses et taux de change"])


@router.get("/rates/convert", summary="Taux du jour vers le DZD et aperçu de conversion")
def convert(
    user: CurrentUser,
    rates: RateServiceDep,
    from_currency: Annotated[Currency, Query(alias="from")] = Currency.EUR,
    amount: Annotated[str | None, Query(max_length=40)] = None,
    refresh: bool = False,
) -> RateOut:
    centimes = parse_centimes(amount) if amount else 0
    rate = rates.get_rate(from_currency, force_refresh=refresh)
    return RateOut(
        base_currency=rate.base_currency,
        rate_micros=rate.rate_micros,
        rate_date=rate.rate_date,
        rate_source=rate.rate_source,
        converted_dzd_centimes=convert_to_dzd(centimes, rate.rate_micros) if centimes else None,
    )


@router.post(
    "/groups/{group_id}/expenses",
    status_code=status.HTTP_201_CREATED,
    summary="Ajouter une dépense partagée",
)
def create_expense(
    group_id: PathId, data: ExpenseIn, user: CurrentUser, service: ExpenseServiceDep
) -> ExpenseCreatedOut:
    expense = service.create(group_id, user.id, data)
    return ExpenseCreatedOut(expense=ExpenseOut.model_validate(expense))


@router.put(
    "/groups/{group_id}/expenses/{expense_id}",
    summary="Modifier une dépense partagée",
)
def update_expense(
    group_id: PathId,
    expense_id: PathId,
    data: ExpenseIn,
    user: CurrentUser,
    service: ExpenseServiceDep,
) -> ExpenseCreatedOut:
    expense = service.update(group_id, user.id, expense_id, data)
    return ExpenseCreatedOut(expense=ExpenseOut.model_validate(expense))


@router.delete("/groups/{group_id}/expenses/{expense_id}", summary="Supprimer une dépense")
def delete_expense(
    group_id: PathId, expense_id: PathId, user: CurrentUser, service: ExpenseServiceDep
) -> DeletedOut:
    service.delete(group_id, user.id, expense_id)
    return DeletedOut()
