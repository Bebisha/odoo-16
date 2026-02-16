import random

from .compiler import SQLCompiler


class Query:
    """Query class for building SQL queries in pythonic objects.

    Build a SQL with the curresponding compiler class. Also, able to provide the raw
    SQL queries to the class. This will let us hide the constant SQL approach and db
    connection management from the main part.

    Usage Example:
        >>> query = Query.from_raw("SELECT * from gifts_gift;")
        ... query.execute()
        >>>
    """

    compiler_class = SQLCompiler

    def __init__(self, raw_query=None, pk=None):
        self._count = False
        self.pk = pk
        if raw_query:
            self.raw_query = raw_query

    @classmethod
    def from_raw(cls, raw_query, pk=None):
        return cls(raw_query, pk=pk)

    def execute(self, using, col_count=50, iter_size=10, result_type="cursor"):
        compiler = self.compiler_class(self, using)
        return compiler.compile(col_count, iter_size, result_type)
