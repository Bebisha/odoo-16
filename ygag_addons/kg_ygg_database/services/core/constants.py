DATE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
MIN_MAX_QUERY = (
    "SELECT MIN(%(pk)s), MAX(%(pk)s) FROM %(table_name)s WHERE %(date_filter)s"
)
