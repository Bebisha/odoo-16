import pymssql
from ..base import BaseBackend


class Backend(BaseBackend):

    Database = pymssql

    def executed_query(self, cursor):
        return ""

    def get_db_settings(self):
        return {
            "database": self._settings["DATABASE"],
            "server": self._settings["HOST"],
            "user": self._settings["USER"],
            "password": self._settings["PASSWORD"],
            "as_dict": True
        }

    def get_new_connection(self, params):
        return self.Database.connect(**params)

    def is_usable(self):
        return True
