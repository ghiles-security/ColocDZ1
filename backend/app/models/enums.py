from enum import StrEnum


class GroupCategory(StrEnum):
    COLOCATION = "COLOCATION"
    VOYAGE = "VOYAGE"
    EVENEMENT = "EVENEMENT"
    PROJET = "PROJET"


class MemberRole(StrEnum):
    OWNER = "OWNER"
    MEMBER = "MEMBER"


class ExpenseCategory(StrEnum):
    LOYER = "LOYER"
    COURSES = "COURSES"
    FACTURES = "FACTURES"
    TRANSPORT = "TRANSPORT"
    RESTAURATION = "RESTAURATION"
    AUTRE = "AUTRE"


class SplitMode(StrEnum):
    EQUAL = "EQUAL"
    EXACT = "EXACT"
    PERCENTAGE = "PERCENTAGE"


class Currency(StrEnum):
    DZD = "DZD"
    EUR = "EUR"
    USD = "USD"
    GBP = "GBP"
    CAD = "CAD"
    MAD = "MAD"
    TND = "TND"


class RateSource(StrEnum):
    NATIVE = "NATIVE"  # dépense saisie en DZD, aucune conversion
    FRANKFURTER_LIVE = "FRANKFURTER_LIVE"  # taux lu à l'instant sur l'API
    FRANKFURTER_CACHE = "FRANKFURTER_CACHE"  # taux de l'API encore frais en base
    FALLBACK_CACHE = "FALLBACK_CACHE"  # API en panne : dernier taux connu, périmé
    MANUAL = "MANUAL"  # API en panne et cache vide : taux saisi par l'utilisateur


class SettlementStatus(StrEnum):
    PROPOSE = "PROPOSE"
    CONFIRME = "CONFIRME"
    ANNULE = "ANNULE"


class PaymentMethod(StrEnum):
    ESPECES = "ESPECES"
    BARIDIMOB = "BARIDIMOB"
    CCP = "CCP"
    VIREMENT = "VIREMENT"
