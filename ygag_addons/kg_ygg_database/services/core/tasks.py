import logging
import time
from datetime import datetime

from .constants import MIN_MAX_QUERY
from ..core.db import Query

logger = logging.getLogger(__name__)


class TaskBase:
    """Task base class with some default properties and helper methods.

    Abstraction for tasks which is executed in the handlers. After inheriting from
    TaskBase, we have only a query() method which will be executed and a save() method
    to process the execution result and save int to the odoo database. Also, each task
    have a ITER_SIZE and COL_COUNT for memory safe execution.
    """

    TABLE_NAME = None
    PK = "id"
    COL_COUNT = None
    ITER_SIZE = 100
    BATCH_COUNT = 100
    DATE_FILTER_FIELDS = None
    AUTO_SYNC_DATE_FILTER_FIELDS = None
    HAS_LINE_RESPONSE = False
    JOINS = ""
    SQL_QUERY = """
        SELECT %(selections)s from %(table)s %(joins)s WHERE 1 = 1 %(condition)s
    """

    def __init__(self, config=None, line=None, is_auto=False):
        self.config = config
        self.line = line
        self.is_auto = is_auto

    @property
    def selection(self):
        return list(map(
            lambda x: f"{self.line.ygg_table_id.name}.{x}",
            self.line.ygg_table_id.field_lines.mapped("ygg_field_name")
        ))

    @property
    def mapping(self):
        return self.line.ygg_table_id.field_lines.mapped("odoo_field_id.name")

    def get_date_filter_fields(self):
        if self.is_auto:
            return self.AUTO_SYNC_DATE_FILTER_FIELDS
        return self.DATE_FILTER_FIELDS

    def get_conditions(self):
        date_filter_query = self.line.get_date_filter_query(
            date_filter_fields=self.get_date_filter_fields(), is_auto=self.is_auto
        )
        date_filter_query = f"({date_filter_query})" if date_filter_query else None
        if self.is_auto:
            search_filter_query = None
        else:
            search_filter_query = self.line.get_search_filter_query()
        conditions = []
        conditions.append(date_filter_query) if date_filter_query else None
        conditions.append(search_filter_query) if search_filter_query else None
        return conditions

    @property
    def default_condition(self):
        if conditions := self.get_conditions():
            return f"AND {' AND '.join(conditions)}"
        return ""

    def get_pk(self):
        return f"{self.TABLE_NAME}.{self.PK}"

    def query(self):
        query = Query.from_raw(
            self.SQL_QUERY
            % {
                "selections": ", ".join(self.selection),
                "table": self.TABLE_NAME,
                "joins": self.JOINS,
                "condition": self.default_condition,
            },
            pk=self.get_pk(),
        )
        return query

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        """
        Function that updates indirect many2one relations that can't be defined with
        M2O search key in field lines. These will have custom queries and methods
        depending upon the table that is synced
        :param data:
        :param indirect_many2one_data:
        :return:
        """
        pass

    def get_many2one_lines(self):
        return self.line.ygg_table_id.field_lines.filtered(
            lambda x: x.ygg_field_type == "many2one"
        )

    def update_many2one_data(self, data):
        many2one_lines = self.get_many2one_lines()
        indirect_many2one_data = {}
        for many2one_line in many2one_lines:
            many2one_field = many2one_line.odoo_field_id.name
            search_key = many2one_line.m2o_search_key
            many2one_obj = False
            if search_key:
                many2one_obj = self.config.env[
                    many2one_line.odoo_related_model_id].sudo().search(
                    [(search_key, "=", data[many2one_field])]).id
            else:
                indirect_many2one_data.update({
                    many2one_field: data[many2one_field]
                })
            data[many2one_field] = many2one_obj
        self.update_indirect_many2one_data(data, indirect_many2one_data)

    def get_datetime_lines(self):
        return self.line.ygg_table_id.field_lines.filtered(
            lambda x: x.ygg_field_type == "datetime"
        )

    def update_datetime_data(self, data):
        datetime_lines = self.get_datetime_lines()
        for datetime_line in datetime_lines:
            datetime_field = datetime_line.odoo_field_id.name
            aware_datetime = data[datetime_field]
            if aware_datetime:
                naive_datetime = aware_datetime.replace(tzinfo=None)
                data[datetime_field] = naive_datetime

    def save_object(self, data, primary_key_field_name):
        obj = self.line.get_object(
            data[primary_key_field_name],
            key=primary_key_field_name
        )
        if obj:
            obj.write(data)
        else:
            obj = self.config.env[
                self.line.ygg_table_id.odoo_model_id.model].sudo().create(
                    data
            )
        return obj

    def log_in_database(self, task_duration, count):
        message = (
            f"Sync task completed in {task_duration:.3f} seconds. "
            f"Total objects created = {count}."
        )
        self.config.env["ygg.log.history"].sudo().create(
            {
                "db_id": self.config.id,
                "db_name": self.config.db_name,
                "ygg_table_id": self.line.ygg_table_id.id,
                "fetch_time": datetime.now(),
                "status": "success",
                "message": message,
            }
        )

    def save(self, response):
        created_count = 0
        primary_key_field_name = self.line.primary_key.odoo_field_id.name
        obj = None
        for batch, rows in enumerate(response, start=1):
            batch_start = time.monotonic()
            for row in rows:
                data = self.get_data(row)
                logger.info(data)
                if not obj or (obj and (getattr(
                        obj, primary_key_field_name) != data[primary_key_field_name])):
                    self.update_many2one_data(data)
                    self.update_datetime_data(data)
                    obj = self.save_object(data, primary_key_field_name)
                    created_count += 1
                if obj:
                    if self.HAS_LINE_RESPONSE:
                        self.save_line(obj, row[len(self.mapping):])
                    else:
                        self.save_line(obj)
            batch_duration = time.monotonic() - batch_start
            logger.info(
                "%s batch %d completed in (%.3f) seconds. Total objects created = %s."
                % (self.TABLE_NAME, batch, batch_duration, created_count)
            )
            self.batch_completed()
            self.config.env.cr.commit()
        return created_count

    def get_results(self, query, result_type="cursor"):
        """
        Function to execute sub queries in the main tasks.
        """
        query = query if isinstance(query, Query) else Query.from_raw(raw_query=query)
        return query.execute(self.config, result_type=result_type)

    def save_line(self, obj, response=None):
        """
        Function that creates any related entries inside for an object
        :param obj:
        :param response:
        :return:
        """
        pass

    def batch_completed(self):
        """
        Method to trigger some necessary action after a batch is completed.
        """
        pass

    def get_min_max(self):
        query = MIN_MAX_QUERY % {
            "table_name": self.TABLE_NAME,
            "date_filter": self.line.get_date_filter_query(
                date_filter_fields=self.get_date_filter_fields(),
                is_auto=self.is_auto,
            ),
            "pk": self.get_pk(),
        }
        min_id, max_id = self.get_results(query, "single")
        return min_id, max_id

    def convert_batch(self, min_id, max_id):
        current_id = min_id
        while current_id <= max_id:
            query = self.query()
            next_batch_max = min(current_id + self.BATCH_COUNT, max_id)
            range_ids = tuple(range(current_id, next_batch_max + 1))
            query.raw_query += "AND %s IN %s" % (self.get_pk(), range_ids)
            records = query.execute(
                self.config, None, self.ITER_SIZE, "all"
            )
            if records is None:
                break

            current_id += self.BATCH_COUNT
            yield records

    def execute(self):
        if self.line.get_search_filter_query():
            return self.query().execute(
                self.config, self.COL_COUNT, self.ITER_SIZE, "cursor"  # NOQA
            )

        min_id, max_id = self.get_min_max()
        logger.info("Min ID and Max ID %d, %d" % (min_id, max_id))
        return self.convert_batch(min_id, max_id)

    def run(self):
        response = self.execute()
        task_start = time.monotonic()
        created_count = self.save(response)
        task_duration = time.monotonic() - task_start
        return self.post_save(task_duration, created_count)

    def get_data(self, row, mapping=None, include_db_name=True):
        if not mapping:
            mapping = self.mapping

        data = {**dict(zip(mapping, row))}
        if include_db_name:
            data.update({"db_name": self.config.db_name})
        return data

    def post_save(self, task_duration, count):
        self.log_in_database(task_duration, count)

    def __repr__(self):
        return self.__class__.__name__
