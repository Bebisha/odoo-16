from .tasks import Order, ClientTransactionData
from ..core.handler import IHandler


class EcomOrdersHandler(IHandler):
    TASKS = [Order, ClientTransactionData]
