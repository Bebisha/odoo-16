from .tasks import CorporatePayment, ActivationCodeOrder, CorporateRegion, Corporate
from ..core.handler import IHandler


class GiftShopHandler(IHandler):
    TASKS = [CorporatePayment, ActivationCodeOrder, CorporateRegion, Corporate]
