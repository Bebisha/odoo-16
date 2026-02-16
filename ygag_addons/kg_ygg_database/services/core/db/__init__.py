from .backends.handler import ConnectionHandler
from .sql.query import Query

__all__ = ["connections", "Query"]

connections = ConnectionHandler()
