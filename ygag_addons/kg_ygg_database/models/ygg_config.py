import logging
import time as tt
from datetime import datetime, timedelta, time

import pytz
from odoo import api, fields, models
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT

from ..services import (
    EcomOrdersHandler,
    GiftShopHandler,
    LegacyHandler,
    MerchantConsoleHandler,
    MyRewardsHandler,
    RewardsHandler,
    GroupGiftHandler,
    EcomGiftsHandler,
)

logger = logging.getLogger(__name__)


class YggConfig(models.Model):
    _name = "ygg.config"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence"
    _rec_name = "name"
    _description = "YGG DB Configuration"

    sequence = fields.Integer("Sequence")
    auto_update = fields.Boolean("Auto Update", default=False)
    name = fields.Char("Name", required=True)
    url = fields.Char("Server Address", required=True)
    port_no = fields.Integer("Port No")
    db_name = fields.Char("Database Name", required=True)
    login = fields.Char("Username", required=True)
    password = fields.Char("Password", required=True)
    db_type = fields.Selection(
        [("mssql", "MSSQL"), ("mysql", "MySql"), ("psql", "Postgres")],
        required=True,
        default="mssql",
    )
    product_id = fields.Many2one("product.product")
    ygg_config_lines = fields.One2many("ygg.config.line", "ygg_config_id")
    app_code = fields.Char("Application Code")

    def to_dict(self):
        return {
            "BACKEND": self.db_type,
            "DATABASE": self.db_name,
            "HOST": self.url,
            "PORT": self.port_no,
            "USER": self.login,
            "PASSWORD": self.password,
            "APP_CODE": self.app_code,
        }

    def log_sync_process(sync_function):
        def wrapper(self, *args, **kwargs):
            import time as tt

            start_time = tt.time()
            try:
                # Start of sync process
                self.message_post(body="Sync Initiated")
                result = sync_function(self, *args, **kwargs)

                # Prepare success message with enhanced table styling
                message = """
                    Sync is completed successfully.<br/><br/>
                    <table border="1" style="
                        border-collapse: collapse; 
                        width: 100%; 
                        font-family: Arial, sans-serif; 
                        text-align: left; 
                        border: 1px solid #ddd;">
                        <thead style="background-color: #f4f4f4;">
                            <tr>
                                <th style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Table Name</th>
                                <th style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Start Date</th>
                                <th style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">End Date</th>
                                <th style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Search Record</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for line in self.ygg_config_lines:
                    search_record = "Enabled" if line.search_record else "Disabled"
                    message += f"""
                        <tr style="border: 1px solid #ddd;">
                            <td style="padding: 10px; border: 1px solid #ddd;">{line.ygg_table_id.name}</td>
                            <td style="padding: 10px; border: 1px solid #ddd;">{line.start_date}</td>
                            <td style="padding: 10px; border: 1px solid #ddd;">{line.end_date}</td>
                            <td style="padding: 10px; border: 1px solid #ddd; color: {'green' if search_record == 'Enabled' else 'red'};">{search_record}</td>
                        </tr>
                    """
                end_time = tt.time()
                time_taken = end_time - start_time
                message += f"""
                        </tbody>
                    </table>
                    <br/> 
                    <p style="font-family: Arial, sans-serif; color: #555;">
                        Sync completed in <b>{time_taken:.3f} seconds</b>.
                    </p>
                """
                self.message_post(body=message)

                return result

            except Exception as e:
                # In case of failure, post an error message
                error_message = f"""
                    <p style="color: red; font-weight: bold; font-family: Arial, sans-serif;">
                        Sync failed due to an error: {str(e)}
                    </p>
                """
                self.message_post(body=error_message)
                raise

        return wrapper

    @log_sync_process
    def sync(self, is_auto=False):
        mapper = {
            "YGGLGCY": LegacyHandler,  # NOQA
            "MYREW": MyRewardsHandler,  # NOQA
            "MCON": MerchantConsoleHandler,  # NOQA
            "ECMORD": EcomOrdersHandler,  # NOQA
            "GFTSHP": GiftShopHandler,  # NOQA
            "REW": RewardsHandler,  # NOQA
            "ECMGRPGFT": GroupGiftHandler,  # NOQA
            "ECMGFT": EcomGiftsHandler,  # NOQA,
        }

        service_client_class = mapper.get(self.app_code)
        if service_client_class:
            service_client = service_client_class()
            service_client.sync(self, is_auto=is_auto)

    def auto_sync(self, app_code=None):
        if app_code:
            configs = (
                self.env["ygg.config"].sudo().search([("app_code", "=", app_code)])
            )
            for config in configs:
                config.sync()
        else:
            configs = self.env["ygg.config"].sudo().search([("auto_update", "=", True)])
            for config in configs:
                config.sync(is_auto=True)


class YggConfigLine(models.Model):
    _name = "ygg.config.line"
    _order = "update_sequence"
    _description = "YGG DB Config Line"

    ygg_config_id = fields.Many2one("ygg.config", "YGG Configuration")
    ygg_table_id = fields.Many2one(
        "ygg.table",
        "YGG Table Name",
        required=True,
        domain="[('db_name', '=', db_name)]",
    )
    db_name = fields.Char(related="ygg_table_id.db_name")
    ygg_table_name = fields.Char("YGG Table Name")
    ygg_field_name = fields.Char("YGG Field Name")
    ygg_model_id = fields.Many2one("ir.model", "YGG DB Model")
    ygg_field_id = fields.Many2one(
        "ir.model.fields",
        "YGG DB Value Field",
        domain="[('model_id', '=', ygg_model_id)]",
    )
    check_field_id = fields.Many2one(
        "ir.model.fields",
        "YGG DB Check Field",
        domain="[('model_id', '=', ygg_model_id)]",
    )
    odoo_field_name = fields.Char("Odoo Field Name")
    odoo_table_name = fields.Char("Odoo Table Name")
    odoo_relation_id = fields.Many2one("ir.model.relation", "Relation Model")
    odoo_model_id = fields.Many2one("ir.model", "Updated Model")
    updated_field_id = fields.Many2one(
        "ir.model.fields", "Updated Field", domain="[('model_id', '=', odoo_model_id)]"
    )
    odoo_check_field_id = fields.Many2one(
        "ir.model.fields",
        "Odoo Check Field",
        domain="[('model_id', '=', odoo_model_id)]",
    )
    update_sequence = fields.Integer("Update Sequence", default=1)
    update_interval_id = fields.Many2one("ygg.intervals", string="Update Interval")
    last_upt_date = fields.Datetime("Last Updated On")

    def _get_default_date_from(self):
        user_tz = self.env.user.tz
        local_zone = pytz.timezone(user_tz)
        start_date = fields.Datetime.from_string(
            datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        )
        display_date_result = datetime.strftime(
            local_zone.localize(
                datetime.strptime(str(start_date), DEFAULT_SERVER_DATETIME_FORMAT)
            ).astimezone(pytz.utc),
            "%Y-%m-%d %H:%M:%S",
        )
        return display_date_result

    def _get_default_date_to(self):
        user_tz = self.env.user.tz
        local_zone = pytz.timezone(user_tz)
        start_date = fields.Datetime.from_string(
            datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
        )
        display_date_result = datetime.strftime(
            local_zone.localize(
                datetime.strptime(str(start_date), DEFAULT_SERVER_DATETIME_FORMAT)
            ).astimezone(pytz.utc),
            "%Y-%m-%d %H:%M:%S",
        )
        return display_date_result

    start_date = fields.Datetime("Start Date", default=_get_default_date_from)
    end_date = fields.Datetime("End Date", default=_get_default_date_to)
    next_upt_date = fields.Datetime("Next Update")
    upt_today = fields.Boolean("Updated", default=False)
    limit = fields.Integer("Limit", default=0)
    search_record = fields.Boolean("Search Record", default=False)

    @api.onchange("ygg_table_id")
    def get_ygg_table_id(self):
        res = {
            "domain": {"ygg_table_id": [("db_name", "=", self.ygg_config_id.db_name)]}
        }
        return res

    @api.depends("last_upt_date", "next_upt_date")
    def _compute_upt_today(self):
        for rec in self:
            if not rec.last_upt_date and not rec.next_upt_date:
                rec.upt_today = True
            elif (
                rec.last_upt_date != fields.Date.today()
                and rec.next_upt_date == fields.Date.today()
            ):
                rec.upt_today = True
            else:
                rec.upt_today = False

    def get_search_filter_query(self):
        search_filter_query = ""
        search_filter_field = self.ygg_table_id.search_ygg_field
        search_filter_value = self.ygg_table_id.search_ygg_value
        if self.search_record and search_filter_field and search_filter_value:
            search_filter_query = f"{search_filter_field} = {search_filter_value}"
        return search_filter_query

    @staticmethod
    def convert_to_utc_timezone(datetime_obj):
        datetime_obj = datetime_obj.replace(tzinfo=None)
        ae_timezone = pytz.timezone("Asia/Dubai")
        datetime_obj = ae_timezone.localize(datetime_obj)
        utc = pytz.timezone("UTC")
        datetime_obj = datetime_obj.astimezone(utc)
        return datetime_obj

    def get_start_date(self, is_auto=False):
        start_date = None
        if is_auto:
            today = datetime.now().date()
            start_date = today - timedelta(days=2)
            start_date = datetime.combine(start_date, time.min)
            start_date = self.convert_to_utc_timezone(start_date)
        else:
            if self.start_date:
                utc = pytz.timezone("UTC")
                start_date = utc.localize(self.start_date)
                user_tz = self.env.user.tz
                local = pytz.timezone(user_tz)
                start_date = start_date.astimezone(local)
                start_date = self.convert_to_utc_timezone(start_date)
        return start_date

    def get_end_date(self, is_auto=False):
        end_date = None
        if is_auto:
            today = datetime.now().date()
            end_date = today - timedelta(days=1)
            end_date = datetime.combine(end_date, time(23, 59, 59))
            end_date = self.convert_to_utc_timezone(end_date)
        else:
            if self.end_date:
                utc = pytz.timezone("UTC")
                end_date = utc.localize(self.end_date)
                user_tz = self.env.user.tz
                local = pytz.timezone(user_tz)
                end_date = end_date.astimezone(local)
                end_date = self.convert_to_utc_timezone(end_date)
        return end_date

    def get_date_filter_query(self, date_filter_fields=(), is_auto=False):
        date_filter_query = ""
        if self.ygg_table_id.date_filter or is_auto:
            start_date = self.get_start_date(is_auto=is_auto)
            end_date = self.get_end_date(is_auto=is_auto)
            if not date_filter_fields:
                date_filter_fields = [
                    f"{self.ygg_table_id.name}.{field.ygg_field_name}"
                    for field in self.ygg_table_id.field_lines
                    if field.date_filter
                ]
            date_filter_conditions = []
            for date_filter_field in date_filter_fields:
                if start_date and end_date:
                    date_filter_query = (
                        " %(date_filter_field)s >= '%(start_date)s'"
                        " AND %(date_filter_field)s < '%(end_date)s'"
                    ) % {
                        "date_filter_field": date_filter_field,
                        "start_date": start_date,
                        "end_date": end_date + timedelta(days=1),
                    }
                elif start_date:
                    date_filter_query = (
                        " %(date_filter_field)s > '%(start_date)s'"
                    ) % {
                        "date_filter_field": date_filter_field,
                        "start_date": start_date,
                    }
                elif end_date:
                    date_filter_query = " %(date_filter_field)s < '%(end_date)s'" % {
                        "date_filter_field": date_filter_field,
                        "end_date": end_date,
                    }
                date_filter_conditions.append(date_filter_query)
            date_filter_query = " OR ".join(date_filter_conditions)
        return date_filter_query

    @property
    def primary_key(self):
        return self.ygg_table_id.field_lines.filtered(lambda x: x.primary_key == "yes")

    def get_object(self, value, key=None):
        if not key:
            key = self.primary_key.odoo_field_id.name
        odoo_model = self.ygg_table_id.odoo_model_id.model
        obj = (
            self.ygg_config_id.env[odoo_model]
            .sudo()
            .search([(key, "=", value)], limit=1)
        )
        return obj


class YggIntervals(models.Model):
    _name = "ygg.intervals"
    _description = "YGG Intervals"

    name = fields.Char("Name")
    interval = fields.Integer("Interval")
    frequency = fields.Selection(
        [
            ("hours", "Hour(s)"),
            ("days", "Day(s)"),
            ("weeks", "Week(s)"),
            ("months", "Month(s)"),
            ("years", "Year(s)"),
        ],
        default="days",
        required=True,
    )
