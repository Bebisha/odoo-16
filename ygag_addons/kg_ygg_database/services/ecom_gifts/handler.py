from .tasks import Gift, GiftSpendLogEntry
from ..core.handler import IHandler


class EcomGiftsHandler(IHandler):
    TASKS = [Gift, GiftSpendLogEntry]
