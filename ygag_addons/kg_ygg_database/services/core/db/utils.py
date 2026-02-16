import contextlib
import logging
import time

from .backends.constants import MSSQL_BACKEND, MYSQL_BACKEND, POSTGRES_BACKEND
from .backends import MySQL, MsSQL, PostGreSQL
from ...core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)


def _db_backends():
    return {
        MSSQL_BACKEND: MsSQL,
        MYSQL_BACKEND: MySQL,
        POSTGRES_BACKEND: PostGreSQL,
    }


def load_backend(db_type):
    try:
        return _db_backends()[db_type]
    except (KeyError, ImportError):
        raise ImproperlyConfigured("Provided database parameters is not valid.")


class CursorProxy:
    """A proxy around database cursor.

    Proxy which log the last executed queries and duration time.
    """

    def __init__(self, cursor, db):
        self.cursor = cursor
        self.db = db

    def __getattr__(self, attr):
        return getattr(self.cursor, attr)

    def __iter__(self):
        yield from self.cursor

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            self.cursor.close()
        except self.db.Database.Error:
            pass

    @contextlib.contextmanager
    def debug_sql(self):
        start = time.monotonic()
        try:
            yield
        finally:
            stop = time.monotonic()
            duration = stop - start
            logger.info("(%.3f) %s;" % (duration, self.db.executed_query(self)))

    def execute(self, sql, params=None):
        with self.debug_sql():
            return self.cursor.execute(sql, params)

    def executemany(self, sql, param_list):
        with self.debug_sql():
            return self.cursor.executemany(sql, param_list)
