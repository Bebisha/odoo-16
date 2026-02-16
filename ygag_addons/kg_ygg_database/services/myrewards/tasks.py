import logging

from .constants import CURRENCY_QUERY, COUNTRY_QUERY
from ..core.tasks import TaskBase

logger = logging.getLogger()


# Global variables to avoid re-evaluations db queries
currencies = {}
countries = {}


class Order(TaskBase):
    TABLE_NAME = "corporates_giftsolddata" # NOQA
    PK = "id"
    BATCH_COUNT = 100
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "corporates_gift.modified_on",
        "%s.created_on" % TABLE_NAME
    ]
    SQL_QUERY = """
        SELECT %(selections)s FROM %(table)s
        LEFT JOIN corporates_corporate as corporate
        ON %(table)s.corporate_id = corporate.id
        INNER JOIN corporates_gift ON
        corporates_gift.id = %(table)s.gift_id
        LEFT JOIN orders_order ON
        %(table)s.gift_id = orders_order.gift_id
        LEFT JOIN corporates_giftderivative on
        %(table)s.gift_id = corporates_giftderivative.gift_id
        WHERE 1=1 %(condition)s
    """

    def get_conditions(self):
        conditions = super().get_conditions()
        conditions.extend(
            ["corporates_gift.status not in  ('created', 'failed', 'pending')"]
        )
        return conditions

    def get_code(self, query):
        data = self.get_results(query, "single")
        code = None
        if data:
            _, code = data
        return code

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        global currencies, countries
        currency_id = indirect_many2one_data["currency_id"]
        if currency_id not in currencies:
            currency_code = self.get_code(CURRENCY_QUERY % currency_id)
            currencies[currency_id] = (
                self.config.env["ygg.currency"].sudo()
                .search([("iso_code", "=", currency_code)], limit=1)
                .currency_id.id
            )
        country_id = indirect_many2one_data["country_id"]
        if country_id not in countries:
            country_code = self.get_code(COUNTRY_QUERY % country_id)
            countries[country_id] = (
                self.config.env["ygg.country"].sudo()
                .search([("iso_code", "=", country_code)], limit=1)
                .country_id.id
            )

        data["currency_id"] = currencies[currency_id]
        data["country_id"] = countries[country_id]
        data["customer_id"] = (
            self.config.env["res.partner"].sudo()
            .search([("contact_code", "=", data["contact_code"])])
        ).id

    @property
    def selection(self):
        select = super().selection
        select.extend(
            [
                "CONCAT(%s.product_code, '_', orders_order.id)" % self.TABLE_NAME, # NOQA
                "corporate.code", "%s.partner_code" % self.TABLE_NAME,
                "corporates_giftderivative.corporate_discount_amt_base_cur",
                "%s.gift_status" % self.TABLE_NAME,
                "%s.gift_id" % self.TABLE_NAME,
                "corporates_gift.fulfilled_order_id",
                "corporates_gift.fulfilled_on",
                "%s.gift_value_aed" % self.TABLE_NAME,
                "%s.commission_rate" % self.TABLE_NAME,
            ]
        )
        return select

    @property
    def mapping(self):
        maps = super().mapping
        maps.extend(
            [
                "order_id", "contact_code", "partner_code", "discount_amount",
                "delivery_status", "ygg_line_record_id", "fulfilled_order_id",
                "fulfilled_on", "amount_in_aed", "commission_rate"
            ]
        )
        return maps

    def save_object(self, data, primary_key_field_name):
        record_id = data.pop("ygg_line_record_id")
        product_id = data.pop("partner_code")
        fulfilled_on = data.pop("fulfilled_on")
        contact_code = data.pop("contact_code")
        delivery_status = data.pop("delivery_status")
        discount_amount = data.pop("discount_amount")
        fulfilled_order_id = data.pop("fulfilled_order_id")
        commission_rate = data.pop("commission_rate")
        amount_in_aed = data.pop("amount_in_aed")
        obj = super().save_object(data, primary_key_field_name)

        # creating order line.
        partner = self.config.env["res.partner"].sudo().search(
            [("contact_code", "=", contact_code)], limit=1
        )
        product = self.config.env["product.product"].sudo().search(
            [("product_code", "=", product_id)], limit=1
        )
        line_data = dict(
            product_qty=1,
            order_id=obj.id,
            product_id=product.id,
            partner_id=partner.id,
            ygg_record_id=record_id,
            price_unit=data["amount"],
            fulfilled_on=fulfilled_on,
            amount_in_aed=amount_in_aed,
            currency_id=obj.currency_id.id,
            delivery_status=delivery_status,
            commission_rate=commission_rate,
            fulfilled_order_id=fulfilled_order_id,
            discount_amount_in_base_currency=discount_amount,
        )
        self.create_line(obj, line_data)
        return obj

    def create_line(self, obj, line_data):
        gift = self.config.env[
            "my.rewards.order.line"].sudo().search(
            [("ygg_record_id", "=", line_data["ygg_record_id"])]
        )
        gift and gift.write(line_data)
        not gift and obj.write({"order_lines": [(0, 0, line_data)]})


class CorporateCategory(TaskBase):
    TABLE_NAME = "corporates_corporatecategory" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporatecategory.modified_on"] # NOQA


class CorporateRegion(TaskBase):
    TABLE_NAME = "corporates_corporateregion" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporateregion.modified_on"] # NOQA


class Corporate(TaskBase):
    TABLE_NAME = "corporates_corporate"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporate.modified_on"]

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        corporate_region_id = indirect_many2one_data["corporate_region_id"]
        if corporate_region_id:
            region_query = f"""
                SELECT name,code
                FROM corporates_corporateregion
                WHERE id = {corporate_region_id}
            """
            corporate_region_data = self.get_results(
                region_query, result_type="single"
            )
            name, code = corporate_region_data
            region = self.config.env[
                "ygg.corporate.region"].sudo().search(
                [("code", "=", code)], limit=1).id
            if region:
                data["corporate_region_id"] = region
            else:
                region_data = {
                    "name": name,
                    "code": code,
                    "db_name": self.config.db_name,
                }
                data["corporate_region_id"] = self.config.env[
                    "ygg.corporate.region"].sudo().create(
                    region_data).id


class StoresBrand(TaskBase):
    TABLE_NAME = "stores_brand"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["stores_brand.modified_on"]
