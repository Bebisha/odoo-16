from .tasks import GroupGift, ClientTransactionData
from ..core.handler import IHandler


class GroupGiftHandler(IHandler):
    TASKS = [GroupGift, ClientTransactionData]
