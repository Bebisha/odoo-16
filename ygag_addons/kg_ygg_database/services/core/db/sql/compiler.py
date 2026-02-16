import logging

from .utils import cursor_iter

logger = logging.getLogger(__name__)


class SQLCompiler:
    """SQL compiler class which will be responsible for the query execution.

    Class which takes query and connection as arguments and construct SQL query from a
    Query object and execute the query. Also, the final results will be lazy.
    """

    WHERE = "AND %(pk)s > %(last_id)s ORDER BY %(pk)s ASC LIMIT %(batch_size)s"
    ORDER_BY = "ORDER BY %(pk)s ASC LIMIT %(batch_size)s"

    def __init__(self, query, using):
        self.query = query
        self.using = using

    def get_sql(self):
        if hasattr(self.query, "raw_query"):
            return self.query.raw_query
        return None

    def execute(self, query):
        from .. import connections
        cursor = connections[self.using]
        try:
            cursor.execute(query)
        except Exception as e:
            connections.close_cursor(self.using.app_code)
            cursor = connections[self.using]
            cursor.execute(query)
        return cursor

    def compile(self, col_count, iter_size, result_type):
        base_query = self.get_sql()
        cursor = self.execute(base_query)
        if result_type == "single":
            val = cursor.fetchone()
            if val:
                return val[0:col_count]
            return val
        elif result_type == "all":
            return cursor.fetchall()
        else:
            return cursor_iter(cursor, [], col_count, iter_size)
