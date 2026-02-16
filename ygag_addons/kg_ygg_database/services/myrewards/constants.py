CURRENCY_QUERY = "SELECT id, iso_code FROM currencies_currency WHERE id = %s"
COUNTRY_QUERY = "SELECT id, iso_code FROM countries_country WHERE id = %s"
MIN_MAX_QUERY = (
    "SELECT MIN(%(pk)s), MAX(%(pk)s) FROM %(table_name)s WHERE %(date_filter)s"
)
