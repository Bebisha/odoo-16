import logging
import threading

from .constants import DATABASES
from ..utils import load_backend

logger = logging.getLogger(__name__)


class ConnectionHandler:
    """Database connection handler.

    Load the appropriate database backend as per the project configuration and
    initiate the connection. Each connection will be shared in the current thread to
    ensure the connection is only creating once per thread.
    """

    def __init__(self):
        self._params = {}
        self.db = None
        self.app = None
        self._connections = threading.local()
        self._cursors = threading.local()

    def _get_connection(self):
        if hasattr(self._connections, self.app):
            conn = getattr(self._connections, self.app)
            return conn

        conn = self.create_connection()
        setattr(self._connections, self.app, conn)
        return conn

    def _get_cursor(self):
        if hasattr(self._cursors, self.app):
            cursor = getattr(self._cursors, self.app)
            return cursor

        cursor = self.create_cursor()
        setattr(self._cursors, self.app, cursor)
        return cursor

    def create_connection(self):
        backend = load_backend(self.db)
        return backend(self._params)

    def create_cursor(self):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
        except Exception:
            self.close_connection()
            conn = self._get_connection()
            cursor = conn.cursor()
        return cursor

    def __getitem__(self, db_config):
        self._params = db_config.to_dict()
        self.db = self._params["BACKEND"]
        self.app = self._params["APP_CODE"]
        return self._get_cursor()

    def all(self):
        return [
            getattr(self._connections, alias)
            for alias in DATABASES
            if hasattr(self._connections, alias)
        ]

    def close_all(self):
        for conn in self.all():
            conn.close()

    def close_connection(self, app=None):
        if not app:
            app = self.app
        delattr(self._connections, app)

    def close_cursor(self, app):
        delattr(self._cursors, app)
