from .tasks import (
    SalesOrder,
    StoreBrand,
    CorporateRegion,
    CorporateCategory,
    CorporatePurchaseRequest,
    BusinessLevelCorporateCategory,
    BusinessLevelCorporateSubcategory,
    Corporate,
    CorporatePayment,
)
from ..core.handler import IHandler


class LegacyHandler(IHandler):
    TASKS = [
        SalesOrder,
        StoreBrand,
        CorporateRegion,
        CorporateCategory,
        CorporatePurchaseRequest,
        BusinessLevelCorporateCategory,
        BusinessLevelCorporateSubcategory,
        Corporate,
        CorporatePayment,
    ]
