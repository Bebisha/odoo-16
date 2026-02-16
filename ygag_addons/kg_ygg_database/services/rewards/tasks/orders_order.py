import logging

from ..constants import (
    COUNTRY_QUERY,
    CURRENCY_QUERY,
    CORPORATE_QUERY,
    TYPE,
)
from ...core.tasks import TaskBase

logger = logging.getLogger(__name__)


# Global variables to avoid re-evaluations db queries
currencies = {}
customers = {}
countries = {}


class OrdersOrder(TaskBase):
    TABLE_NAME = "orders_order"
    HAS_LINE_RESPONSE = True
    BATCH_COUNT = 5000
    LINE_MAPPING = [
        "fulfilled_order_id", "ygg_record_id", "price_unit",
        "fulfilled_on", "commission_amount", "redemption_date", "brand_id",
        "brand_code", "brand_name", "currency_id", "commission_rate",
        "discount_amount_in_base_currency", "amount_in_aed",
    ]
    JOINS = f"""
        LEFT JOIN carts_cartitem AS ci ON {TABLE_NAME}.cart_id = ci.cart_id
        INNER JOIN corporates_gift AS cg ON cg.id = ci.item_id
        INNER JOIN corporates_giftreport AS cgr ON cgr.gift_id = cg.id
        INNER JOIN currencies_currency AS cc ON cc.id = cg.currency_id
        INNER JOIN stores_brand AS sb ON sb.id = cg.brand_id
    """
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "cgr.modified_on", "cg.modified_on", f"{TABLE_NAME}.created_on"
    ]

    @property
    def selection(self):
        selections = super().selection
        line_selection = [
            "cg.fulfilled_order_id",
            "cg.id AS line_id",
            "cg.amount",
            "cg.fulfilled_on",
            "cgr.commission_revenue",
            "cgr.redeemed_on",
            "sb.id AS brand_id",
            "sb.code AS brand_code",
            "sb.name AS brand_name",
            "cg.currency_id",
            "cgr.commission_rate",
            "((cgr.corporate_discount::json->>'amount_base_currency')::float)",
            "cg.amount_in_aed",
        ]
        selections.extend(line_selection)
        return selections

    def get_conditions(self):
        conditions = [f"{self.TABLE_NAME}.status='completed'"]
        conditions.extend(super().get_conditions())
        return conditions

    def get_currency_code(self, currency_id):
        query = CURRENCY_QUERY % currency_id
        currency_data = self.get_results(query, TYPE)
        code = None
        if currency_data:
            _, code = currency_data
        return code

    def get_customer_code(self, customer_id):
        query = CORPORATE_QUERY % customer_id
        customer_data = self.get_results(query, TYPE)
        code = None
        if customer_data:
            _, code = customer_data
        return code

    def get_country_code(self, country_id):
        query = COUNTRY_QUERY % country_id
        country_data = self.get_results(query, TYPE)
        code = None
        if country_data:
            _, code = country_data
        return code

    def update_indirect_many2one_data(self, data, indirect_data):
        global currencies, customers, countries
        currency_id = indirect_data.get("currency_id")
        if currency_id not in currencies:
            cur_code = self.get_currency_code(currency_id)
            currencies[currency_id] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", cur_code)])
                .currency_id.id
            ) if cur_code else False

        customer_id = indirect_data.get("customer_id")
        if customer_id not in customers:
            customer_code = self.get_customer_code(customer_id)
            customers[customer_id] = (
                self.config.env["res.partner"]
                .sudo()
                .search([("contact_code", "=", customer_code)])
                .id
            ) if customer_code else False

        country_id = indirect_data.get("country_id")
        if country_id not in countries:
            country_code = self.get_country_code(country_id)
            countries[country_id] = (
                self.config.env["ygg.country"]
                .sudo()
                .search([("iso_code", "=", country_code)])
                .country_id.id
            ) if country_code else False

        data["currency_id"] = currencies[currency_id]
        data["customer_id"] = customers[customer_id]
        data["country_id"] = countries[country_id]

    def get_or_create_product(self, item):
        product = (
            self.config.env["product.product"]
            .search(
                [("product_code", "=", item["brand_code"])],
                limit=1
            )
        )
        if not product:
            product = self.config.env["product.product"].sudo().create(
                dict(
                    is_brand=True,
                    detailed_type="product",
                    name=item["brand_name"],
                    db_name=self.config.db_name,
                    ygg_record_id=item["brand_id"],
                    product_code=item["brand_code"],
                )
            )
        return product

    def save_line(self, obj, response=None):
        item = self.get_data(response, self.LINE_MAPPING, False)
        product = self.get_or_create_product(item)
        sub_total = item["price_unit"]
        line_id = item["ygg_record_id"]
        item["product_qty"] = 1
        item["order_id"] = obj.id
        item["product_id"] = product.id
        item["sub_total"] = 1 * sub_total
        item["retailer_id"] = product.retailer_id.id
        item["commission_amount"] = item["commission_amount"]["amount_aed"]

        currency_id = item["currency_id"]
        if currency_id not in currencies:
            currency_code = self.get_currency_code(currency_id)
            currencies[currency_id] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", currency_code)])
                .currency_id.id
            ) if currency_code else False

        item["currency_id"] = currencies[currency_id]
        del item["brand_id"]
        del item["brand_code"]
        del item["brand_name"]

        if order_line := (
            self.config.env["orders.order.line"]
            .sudo()
            .search([("ygg_record_id", "=", line_id)])
        ):
            order_line.write(item)
        else:
            obj.write({"order_lines": [(0, 0, item)]})
