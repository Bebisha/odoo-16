def cursor_iter(cursor, sentinel, col_count, limit):
    for rows in iter((lambda: cursor.fetchmany(limit)), sentinel):
        yield rows if col_count is None else [r[:col_count] for r in rows]
