from .tasks import (
    Order,
    CorporateCategory,
    CorporateRegion,
    Corporate,
    StoresBrand,
)
from ..core.handler import IHandler


class MyRewardsHandler(IHandler):
    TASKS = [Order, CorporateCategory, CorporateRegion, Corporate, StoresBrand]
