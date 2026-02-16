import logging

from .constants import (
    CURRENCY_QUERY,
    CORE_PRODUCT_QUERY,
    PRODUCT_QUERY,
    COMMISSION_QUERY,
    LINE_QUERY,
    SPEND_LOG_QUERY,
    GIFT_QUERY
)
from .utils import create_spend_entry, GiftColumn
from ..core.tasks import TaskBase
from ..core.utils import (
    get_or_create,
    get_row_from_result,
    update_to_naive_date_time
)
from ..core.utils.db import bulk_update_query

# Global variables to avoid re-evaluations db queries
currencies = {}
core_products = {}
products = {}


class Gift(TaskBase):
    TABLE_NAME = "gifts_gift"
    LINE_MAPPING = ["line_reference", "gift_id", "sold_on", "order_id"]
    AUTO_SYNC_DATE_FILTER_FIELDS = ["gifts_gift.modified_on"]

    def update_indirect_many2one_data(self, data, indirect_data):
        global currencies, core_products, products
        logger = logging.getLogger(__name__)
        currency_id = indirect_data.get("currency_id")
        logger.info(f"currency_id: {currency_id}")
        if currency_id not in currencies:
            query = CURRENCY_QUERY % currency_id
            _, code = self.get_results(query, "single")
            logger.info(f"currency_code: {code}")
            _, currency = get_or_create(
                env=self.config.env,
                model="ygg.currency",
                pattern=("iso_code", "=", code)
            )
            logger.info(f"currency: {currency}")
            currencies[currency_id] = currency.currency_id.id
        data["currency_id"] = currencies[currency_id]
        logger.info(currencies)
        core_product_id = indirect_data["core_product_id"]
        if core_product_id not in core_products:
            query = CORE_PRODUCT_QUERY % core_product_id
            name, code, created_on = self.get_results(query, "single")
            created, product = get_or_create(
                env=self.config.env,
                model="core.products",
                pattern=("code", "=", code),
                defaults=dict(
                    name=name,
                    code=code,
                    db_name=self.config.db_name,
                    ygg_record_id=core_product_id,
                )
            )
            created is False and product.write({"name": product.name})
            core_products[core_product_id] = product.id
        data["core_product_id"] = core_products[core_product_id]

        product_id = indirect_data["product_id"]
        if product_id not in products:
            query = PRODUCT_QUERY % product_id
            name, code, is_generic = self.get_results(query, "single")
            defaults = dict(
                name=name,
                product_code=code,
                is_generic=is_generic,
                db_name=self.config.db_name,
            )
            created, product = get_or_create(
                env=self.config.env,
                model="product.product",
                pattern=("product_code", "=", code),
                defaults=defaults
            )
            created is False and product.write({"name": name, "is_generic": is_generic})
            products[product_id] = product.id
        data["product_id"] = products[product_id]

    def save_object(self, data, pk):
        query = COMMISSION_QUERY.format(f"({data[pk]})")
        commission_data = self.get_results(query, "single")
        data["commission_amount"] = (commission_data and commission_data[0]) or 0
        return super().save_object(data, pk)

    def save_line(self, obj, response=None):
        query = LINE_QUERY % obj.ygg_record_id
        items = self.get_results(query)
        for item in get_row_from_result(items):
            data = self.get_data(item, self.LINE_MAPPING, False)
            sold_on = data.get("sold_on")
            obj.write({
                "line_reference": data.get("line_reference"),
                "order_id": data.get("order_id"),
                "sold_on": sold_on.replace(tzinfo=None) if sold_on else False
            })
            gift_id = data.get("gift_id")

            column = GiftColumn.CHILD
            results = self.get_results(SPEND_LOG_QUERY % (column, gift_id))
            create_spend_entry(self.config, column, results, obj)

            column = GiftColumn.ROOT
            results = self.get_results(SPEND_LOG_QUERY % (column, gift_id))
            create_spend_entry(self.config, column, results, obj)

            column = GiftColumn.PARENT
            results = self.get_results(SPEND_LOG_QUERY % (column, gift_id))
            create_spend_entry(self.config, column, results, obj)


class GiftSpendLogEntry(TaskBase):
    """Specifically for creating spend log entries.

    The difference between the two classes is that the previous one treats the
    gift as the order and the spend log entry as the line item. In contrast, this
    class reverses that behavior, treating the spend log entry as the order and the
    gift as the line item. Additionally, this class will fetch records based on the
    date_added field of the spend log entry.
    """
    BATCH_COUNT = 100
    TABLE_NAME = "gifts_spendlogentry"

    # Odoo table field names which needs to be mapped
    GIFT_MAPPING = [
        "ygg_record_id", "product_id", "currency_id", "core_product_id",
        "amount", "amount_in_aed", "code", "expiry_date", "is_offer_applied",
        "legacy_gift_id", "status", "created_on", "sold_on", "redeemed_date",
        "line_reference", "id", "order_id", "corporate_owner_entity",
        "applied_offer_amount", "applied_offer_amount_in_aed"
    ]

    def __init__(self, config=None, line=None, is_auto=False):
        super().__init__(config, line, is_auto)
        self.gift_ids = set()

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        root_id = indirect_many2one_data["root_id"]
        parent_id = indirect_many2one_data["parent_id"]
        child_id = indirect_many2one_data["child_id"]
        data["root_id"] = self.update_or_create_gift(root_id)
        data["parent_id"] = self.update_or_create_gift(parent_id)
        data["child_id"] = self.update_or_create_gift(child_id)

    @staticmethod
    def to_naive_date_time(data):
        data["expiry_date"] = update_to_naive_date_time(data["expiry_date"])
        data["sold_on"] = update_to_naive_date_time(data["sold_on"])
        data["redeemed_date"] = update_to_naive_date_time(data["redeemed_date"])
        data["created_on"] = update_to_naive_date_time(data["created_on"])
        return data

    def update_commission_data(self, bulk_gifts):
        query = COMMISSION_QUERY.format(tuple(bulk_gifts))
        items = self.get_results(query)
        objs = []
        for item in get_row_from_result(items):
            gift_id, commission_amount, commission_rate = item
            row = dict(
                ygg_record_id=gift_id,
                commission_rate=commission_rate,
                commission_amount=commission_amount,
            )
            objs.append(row)

        bulk_update = bulk_update_query(
            objs=objs,
            pk="ygg_record_id",
            table_name="ecom_gifts",
            fields=["commission_amount", "commission_rate"]
        )
        objs and self.config._cr.execute(bulk_update)  # NOQA

    def update_or_create_gift(self, record_id):
        self.gift_ids.add(record_id)
        query = GIFT_QUERY % record_id
        items = self.get_results(query)
        for item in get_row_from_result(items):
            data = self.get_data(item, self.GIFT_MAPPING, False)
            data = self.update_gift_m2one_fields(data)
            data = self.to_naive_date_time(data)
            search_key = "ygg_record_id"
            gift = self.config.env["ecom.gifts"].sudo().search(
                [(search_key, "=", record_id)], limit=1
            )
            if gift:
                data.pop(search_key)
                gift.write(data)  # to avoid index re-ordering
                return gift
            return self.config.env["ecom.gifts"].sudo().create(data)

    def update_gift_m2one_fields(self, data):
        """Make modification of line data.

        Fill the proper master data to the given line response data from the cache if
        exists otherwise hit the appropriate master data tables.
        """
        core_product_id = data["core_product_id"]
        if core_product_id not in core_products:
            query = CORE_PRODUCT_QUERY % core_product_id
            name, code, created_on = self.get_results(query, "single")
            created, product = get_or_create(
                env=self.config.env,
                model="core.products",
                pattern=("code", "=", code),
                defaults=dict(
                    name=name,
                    code=code,
                    db_name=self.config.db_name,
                    ygg_record_id=core_product_id,
                )
            )
            created is False and product.write({"name": product.name})
            core_products[core_product_id] = product.id
        data["core_product_id"] = core_products[core_product_id]

        currency_id = data["currency_id"]
        if currency_id not in currencies:
            query = CURRENCY_QUERY % currency_id
            _, code = self.get_results(query, "single")
            _, currency = get_or_create(
                env=self.config.env,
                model="ygg.currency",
                pattern=("iso_code", "=", code)
            )
            currencies[currency_id] = currency.currency_id.id
        data["currency_id"] = currencies[currency_id]

        product_id = data["product_id"]
        if product_id not in products:
            query = PRODUCT_QUERY % product_id
            name, code, is_generic = self.get_results(query, "single")
            defaults = dict(
                name=name,
                product_code=code,
                is_generic=is_generic,
                db_name=self.config.db_name,
            )
            created, product = get_or_create(
                env=self.config.env,
                model="product.product",
                pattern=("product_code", "=", code),
                defaults=defaults
            )
            created is False and product.write({"name": name, "is_generic": is_generic})
            products[product_id] = product.id
        data["product_id"] = products[product_id]
        return data

    def save_object(self, data, pk_field_name):
        root_gift = data["root_id"]
        parent_gift = data["parent_id"]
        child_gift = data["child_id"]
        spend_on = data["ygg_created_date"]
        child_gift.write(
            dict(
                spend_on=spend_on,
                legacy_parent_gift_id=parent_gift.legacy_gift_id
            )
        )
        data["root_id"] = root_gift.id
        data["parent_id"] = parent_gift.id
        data["child_id"] = child_gift.id
        return super().save_object(data, pk_field_name)

    def batch_completed(self):
        self.update_commission_data(self.gift_ids)
        self.gift_ids.clear()
