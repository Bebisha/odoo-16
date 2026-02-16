from .tasks import Currency, OwnerEntity, ExchangeRate, Company, Brand
from ..core.handler import IHandler


class MerchantConsoleHandler(IHandler):
    TASKS = [Currency, OwnerEntity, ExchangeRate, Company, Brand]
