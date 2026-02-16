from .tasks.orders_order import OrdersOrder
from .tasks.top_up import CorporateAccountTopUp
from .tasks.master_data import (
    Currency,
    Country,
    Corporate,
    CorporateRegion,
    Exchangerate,
    CorporateCategory,
    CorporateBusinessLevelCategory,
    CorporateBusinessLevelSubcategory,
    StoresBrand,
)
from ..core.handler import IHandler


class RewardsHandler(IHandler):
    TASKS = [
        OrdersOrder,
        CorporateAccountTopUp,
        Currency,
        Country,
        Corporate,
        CorporateRegion,
        Exchangerate,
        CorporateCategory,
        CorporateBusinessLevelCategory,
        CorporateBusinessLevelSubcategory,
        StoresBrand,
    ]
