import logging
import time

logger = logging.getLogger(__name__)


class BaseBackend:
    """Base database backend which handles the database requirements.

    Can overide get_db_settings, get_new_connection according to the database reqs.
    End of the day, backend will use the curresponding `client.connect(**parms)` method.

    Usage Example:
        >>> class Backend(BaseBackend):
        ...
        ...     def get_db_settings(self):
        ...         # returns the appropriate client params.
        ...         return {}
        ...
        ...     def get_new_connection(self, params):
        ...         return client.connect(**params)  # NOQA
        >>>
    """

    Database = None

    def __init__(self, settings=None):
        self._settings = settings
        self.connection = None
        self._cursor = None

    def executed_query(self, cursor):
        raise NotImplementedError(
            "Subclasses should implement `executed_query` method."
        )

    def get_db_settings(self):
        raise NotImplementedError(
            "Subclasses should implement `get_db_settings` method."
        )

    @property
    def db_proxy(self):
        from ..utils import CursorProxy
        return CursorProxy

    def connect(self):
        self.connection = self.get_new_connection(self.get_db_settings())

    def ensure_connection(self):
        if self.connection is None:
            self.connect()

    def get_new_connection(self, params):
        raise NotImplementedError(
            "Subclasses should implement `get_new_connection` method."
        )

    def cursor(self, *args, **kwargs):
        logger.info("Cursor is creating.")
        start = time.monotonic()
        self.ensure_connection()
        cursor = self.db_proxy(self.connection.cursor(*args, **kwargs), self)
        end = time.monotonic()
        duration = end - start
        logger.info("Cursor duration taken %s" % duration)
        return cursor

    def close(self):
        if self.connection is not None:
            self.connection.close()
        return None

    def is_usable(self):
        raise NotImplementedError("Subclasses should implement `is_usable` method.")
