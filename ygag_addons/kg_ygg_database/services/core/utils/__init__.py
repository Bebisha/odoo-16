import itertools
import time
from datetime import datetime, date

import pytz


def get_row_from_result(results):
    """
    This will be a syntactic sugar to avoid multiple loops and indentations.
    """
    for rows in results:
        for row in rows:
            yield row


def get_or_create(env, model, pattern, defaults=None, limit=1):
    """
    Odoo helper function to get or create a record for the provided params.
    """
    created = False
    if record := env[model].sudo().search([pattern], limit=limit):
        return created, record

    record = env[model].sudo().create(defaults) if defaults else record
    created = True
    return created, record


def first(env, model, func):
    """
    Get first record from the given model.
    """
    records = env[model].sudo().search([]).filtered(func)
    for record in records:
        return record


def update_to_naive_date_time(value):
    """
    Update the datetime to naive.
    """
    return value.replace(tzinfo=None) if value else False


def convert_to_utc(x_date, local_tz, min=True):
    """
    Converts date to naive UTC date
    """
    local_timezone = pytz.timezone(local_tz)

    # Localize the naive datetimes to the local timezone
    if min:
        x_date_localized = local_timezone.localize(
            datetime.combine(x_date, datetime.min.time())
        )
    else:
        x_date_localized = local_timezone.localize(
            datetime.combine(x_date, datetime.max.time())
        )

    # Convert the localized datetime to UTC
    x_date_utc = x_date_localized.astimezone(pytz.utc)

    # Remove the timezone information (i.e., make them naive in UTC)
    x_date_utc_naive = x_date_utc.replace(tzinfo=None)

    return x_date_utc_naive


def convert_to_user_timezone(input_date, user_timezone):
    """
    Converts a UTC date or datetime to the user's timezone.

    :param input_date: A date or datetime field in UTC.
    :param user_timezone: Odoo user time zone from env.
    :return: The date or datetime adjusted to the user's timezone.
    """
    local_tz = pytz.timezone(user_timezone)

    if isinstance(input_date, datetime):
        # Convert datetime from UTC to user's timezone
        input_date_utc = input_date.replace(tzinfo=pytz.UTC)
        return input_date_utc.astimezone(local_tz)
    elif isinstance(input_date, date):
        # If input is a date, return it as-is (no timezone info for dates)
        return input_date
    else:
        raise ValueError("Input must be a date or datetime object.")


def concurrent_write(self, vals):
    """Method to prevent concurrent write issues.

    This function will retry if there is any concurrent write issues
    occurred during write. Function will roll back the transaction and retry
    until the write gets completed.
    """
    import odoo
    import psycopg2

    self.env.cr.commit()
    while True:
        try:
            self.write(vals)
            break
        except psycopg2.OperationalError as e:
            if e.code in odoo.service.model.PG_CONCURRENCY_ERRORS_TO_RETRY:
                self.env.cr.rollback()
                time.sleep(.1)
            else:
                raise


def chunks(iterable, size=10):
    """
    Yield an iterable chunk by chunk.
    """
    it = iter(iterable)
    chunk = tuple(itertools.islice(it, size))
    while chunk:
        yield chunk
        chunk = tuple(itertools.islice(it, size))
