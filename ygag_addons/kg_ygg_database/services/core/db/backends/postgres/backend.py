import psycopg2

from ..base import BaseBackend


class Backend(BaseBackend):
    """
    Postgresql database backend.
    """

    Database = psycopg2

    def executed_query(self, cursor):
        if cursor.query is not None:
            return cursor.query.decode()
        return None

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

    def is_usable(self):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except psycopg2.Error:
            return False
        return True
