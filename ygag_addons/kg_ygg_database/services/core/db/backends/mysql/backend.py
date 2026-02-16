from mysql import connector

from .....core.utils.encoding import force_str
from ..base import BaseBackend


class Backend(BaseBackend):

    Database = connector

    def executed_query(self, cursor):
        return force_str(getattr(cursor, "_executed", None), errors="replace")

    def get_db_settings(self):
        return {
            "database": self._settings["DATABASE"],
            "host": self._settings["HOST"],
            "port": self._settings["PORT"],
            "user": self._settings["USER"],
            "password": self._settings["PASSWORD"],
        }

    def get_new_connection(self, params):
        return self.Database.connect(**params)

    def cursor(self, *args, **kwargs):
        return super().cursor(buffered=True)

    def is_usable(self):
        try:
            self.connection.ping()
        except connector.Error:
            return False
        return True
