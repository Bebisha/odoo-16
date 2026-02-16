import logging

from ..core.db import Query
from ..core.tasks import TaskBase
from .constants import CORPORATE_USER_QUERY, CURRENCY_QUERY

logger = logging.getLogger()


# Global variables to avoid re-evaluations db queries
corporate_regions = {None: False}
corporate_categories = {None: False}
base_currencies = {None: False}
business_categories = {None: False}
business_sub_categories = {None: False}


class SalesOrder(TaskBase):
    TABLE_NAME = "sales_order"
    DATE_FILTER_FIELDS = ["gift.sold_on"]
    AUTO_SYNC_DATE_FILTER_FIELDS = ["sales_order.date_modified", "gift.date_modified"]
    SQL_QUERY = """
        SELECT %(selections)s FROM %(table)s
        INNER JOIN sales_orderitem AS order_item
        ON order_item.order_id = sales_order.id
        AND order_item.content_type_id = 19
        INNER JOIN ygag_gifting_gift AS gift
        ON order_item.object_id = gift.id
        AND gift.gift_type = 6
        AND gift.state >= 0
        LEFT JOIN ygag_store_brand AS brand
        ON gift.brand_id = brand.id
        INNER JOIN ygag_retailer_retailer as retailer
        ON retailer.id = brand.retailer_id
        WHERE sales_order.state = 'awaiting_fulfillment'
        AND gift.gift_type = 6 AND gift.state >= 0 %(condition)s AND
        retailer.is_processing = 0
    """

    @property
    def selection(self):
        return [
            f"DISTINCT {self.TABLE_NAME}.{self.PK}",
            "gift.sold_on",
            "sales_order.date_created",
            "sales_order.customer_name",
            "sales_order.customer_id",
            "gift.amount",
        ]

    @property
    def mapping(self):
        return [
            "ygg_record_id",
            "sold_on",
            "date_created",
            "customer_name",
            "partner_id",
            "gift_value_aed",
        ]

    def save_line(self, obj, response=None):
        order_item_query = """
            SELECT
            invoice.id as invoice_id,
            currency.code AS currency_code,
            order_item.id AS item_id,
            order_item.qty AS qty,
            order_item.date_added AS date_added,
            gift_charge.vat_amount AS vat_amount,
            gift_charge.handling_fee as handling_fee,
            gift.gateway_charge as gateway_charge,
            gift.amount_in_currency as amount,
            gift.amount as amount_aed,
            gift.id as gift_id,
            gift.sold_on AS sold_on,
            gift.date_redeemed AS date_redeemed,
            gift.date_cancelled,
            gift.expiry_date,
            fulfillment.date_fulfilled,
            brand.brand_code as brand_code,
            payment_mode.payment_code as payment_code,
            payment_mode.name AS payment_method,
            CASE WHEN payment_mode.payment_code IN ('ADCBTP', 'ADCBTPC')
            AND payback_redemption.status = 'Success'
            THEN payback_redemption.redeemed_amount ELSE 0 END as redeemed_amount,
            CASE WHEN payment_mode.payment_code IN ('ADCBTP', 'ADCBTPC')
            AND payback_redemption.status = 'Success'
            THEN payback_redemption.paid_amount
            WHEN transaction_data.status = 'Paid'
            THEN transaction_data.amount ELSE 0 END as paid_amount,
            CASE WHEN payment_mode.payment_code NOT IN ('ADCBTP', 'ADCBTPC')
            AND transaction_data.status = 'Paid'
            THEN transaction_data.payment_reference ELSE NULL END as payment_reference,
            ygag_gifting_giftderivate.commission_rate
            FROM sales_order
            LEFT JOIN sales_orderitem as order_item
            ON sales_order.id = order_item.order_id
            LEFT JOIN sales_invoice as invoice
            ON sales_order.id = invoice.order_id
            LEFT JOIN sales_currency as currency
            ON invoice.currency_id = currency.id
            LEFT JOIN ygag_gifting_gift as gift
            ON order_item.object_id = gift.id
            LEFT JOIN ygag_gifting_giftderivate
            ON gift.id = ygag_gifting_giftderivate.gift_id
            LEFT JOIN ygag_gifting_giftfulfillment AS fulfillment
            ON gift.id = fulfillment.gift_id
            LEFT JOIN ygag_store_brand as brand ON gift.brand_id = brand.id
            LEFT JOIN sales_paymentmode as payment_mode
            ON gift.payment_mode_id = payment_mode.id
            LEFT JOIN ygag_gifting_ecomgiftadditionalcharge as gift_charge
            ON gift.id = gift_charge.gift_id
            LEFT JOIN checkout_paybackredemption as payback_redemption
            ON invoice.id = payback_redemption.invoice_id
            LEFT JOIN checkoutpgclient_transactiondata as transaction_data
            ON invoice.id = transaction_data.invoice_id
            WHERE sales_order.id = %(order_id)s AND invoice.state="paid"
        """ % {
            "order_id": obj.ygg_record_id
        }
        if not response:
            response = self.get_results(order_item_query)
        mapping = [
            "inv_id",
            "currency_id",
            "ygg_record_id",
            "qty",
            "date_added",
            "vat_amount",
            "handling_fee",
            "gateway_charge",
            "amount",
            "gift_value_aed",
            "object_id",
            "sold_on",
            "redeemed_date",
            "cancelled_date",
            "expiry_date",
            "fulfillment_date",
            "brand_id",
            "payment_code",
            "payment_method",
            "redeemed_amount",
            "paid_amount",
            "payment_reference",
            "commission_rate"
        ]
        brand = None
        currency = None
        for rows in response:
            for row in rows:
                try:
                    order_item_data = self.get_data(row, mapping)
                    order_item_data.update(
                        {
                            "order_id": obj.id,
                            "payment_currency": False,
                        }
                    )
                    if not currency:
                        currency = (
                            self.config.env["ygg.currency"]
                            .sudo()
                            .search(
                                [
                                    (
                                        "iso_code",
                                        "=",
                                        order_item_data["currency_id"].upper(),
                                    )
                                ]
                            )
                            .currency_id.id
                        )
                    if not brand:
                        brand = (
                            self.config.env["product.product"]
                            .sudo()
                            .search(
                                [
                                    (
                                        "product_code",
                                        "=",
                                        order_item_data["brand_id"].upper(),
                                    )
                                ],
                                limit=1,
                            )
                            .id
                        )
                    order_item_data["currency_id"] = currency
                    order_item_data["brand_id"] = brand
                    order_item = (
                        self.config.env["white.label.order.item"]
                        .sudo()
                        .search(
                            [("ygg_record_id", "=", order_item_data["ygg_record_id"])]
                        )
                    )
                    if order_item:
                        order_item.write(order_item_data)
                    else:
                        obj.write({"order_items": [(0, 0, order_item_data)]})
                    currency_id = obj.order_items.mapped(
                        "payment_method_id"
                    ).currency_id
                    obj.write(
                        {
                            "company_id": self.config.env["res.company"]
                            .sudo()
                            .search([("currency_id", "=", currency_id.id)], limit=1)
                            .id
                        }
                    )
                except Exception as e:
                    logger.error(
                        f"Failed to create {self.TABLE_NAME} line under order id: "
                        f"{obj.ygg_record_id} with error {e}",
                    )

    def get_customer_code(self, customer_id):
        query = CORPORATE_USER_QUERY % customer_id
        customer_data = self.get_results(query, "single")
        code = None
        if customer_data:
            _, code = customer_data
        return code

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        if customer_id := indirect_many2one_data.get("partner_id"):
            customer_code = self.get_customer_code(customer_id)
            data["customer_id"] = (
                (
                    self.config.env["res.partner"]
                    .sudo()
                    .search([("contact_code", "=", customer_code)])
                    .id
                )
                if customer_code
                else False
            )

    def get_min_max(self):
        selection = [f"MIN({self.get_pk()})", f"MAX({self.get_pk()})"]
        query = Query.from_raw(
            self.SQL_QUERY
            % {
                "selections": ", ".join(selection),
                "table": self.TABLE_NAME,
                "joins": self.JOINS,
                "condition": self.default_condition,
            },
            pk=self.get_pk(),
        )
        min_id, max_id = self.get_results(query, "single")
        return min_id, max_id


class CorporatePurchaseRequest(TaskBase):
    TABLE_NAME = "ygag_corporate_corporatepurchaserequest"  # NOQA
    BATCH_COUNT = 5000
    HAS_LINE_RESPONSE = True
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "gift.date_modified",
        "ygag_corporate_corporatepurchaserequest.date_modified",  # NOQA
    ]
    JOINS = f"""
        LEFT JOIN ygag_corporate_corporategift AS corporate_gift
               ON corporate_gift.purchase_request_id = {TABLE_NAME}.id
        LEFT JOIN ygag_corporate_corporate AS corporate
               ON corporate.id = corporate_gift.corporate_id
        LEFT JOIN ygag_corporate_businesslevelcorporatecategory AS category
               ON corporate.business_level_category_id = category.id
        LEFT JOIN ygag_corporate_businesslevelcorporatesubcategory AS subcategory
               ON corporate.business_level_subcategory_id = subcategory.id
        LEFT JOIN ygag_gifting_gift AS gift
               ON gift.id = corporate_gift.gift_id
        LEFT JOIN ygag_gifting_giftfulfillment AS fulfillment
               ON gift.id = fulfillment.gift_id
        LEFT JOIN ygag_store_brand AS brand
               ON CASE
             WHEN gift.is_generic > 0 THEN gift.is_generic = brand.id
             WHEN gift.is_generic = 0 THEN gift.brand_id = brand.id
              END
        LEFT JOIN yougotagiftcom_userprofile AS user_profile
               ON gift.sender_id = user_profile.user_id
        LEFT JOIN ygag_gifting_giftoffer giftoffer
               ON (gift.id = giftoffer.gift_id)
        LEFT JOIN ygag_gifting_giftderivate
            ON gift.id = ygag_gifting_giftderivate.gift_id
    """

    @property
    def selection(self):
        selections = super().selection
        line_selection = [
            "corporate_gift.id AS corporate_gift_id",
            "corporate_gift.corporate_id AS corp_id",
            "corporate.is_channel_incentive AS is_channel_incentive",
            "corporate_gift.discounted_amount",
            "corporate_gift.discount_fixed",
            "corporate_gift.discount_percentage",
            "gift.currency AS currency_code",
            "gift.commission_value AS commission_value",
            """CASE WHEN gift.sold_on IS NOT NULL
            THEN gift.sold_on
            ELSE gift.date_added END as sold_on""",
            "gift.date_redeemed AS date_redeemed",
            "gift.date_cancelled",
            "gift.expiry_date",
            "gift.amount_in_currency",
            "fulfillment.date_fulfilled",
            "brand.brand_code",
            "corporate_gift.amount_in_base_currency",
            """(
            CASE
                WHEN giftoffer.id IS NOT NULL
                THEN (gift.amount - giftoffer.top_up_amount)
                ELSE gift.amount
            END
            *
            ROUND(corporate_gift.discount_percentage,6) *
            gift.conversion_rate * corporate_gift.sell_rate)""",
            "gift.amount",
            "ygag_gifting_giftderivate.commission_rate"
        ]
        selections.extend(line_selection)
        return selections

    def get_conditions(self):
        conditions = [
            f"{self.TABLE_NAME}.state != 'created'",
            "user_profile.channel IN ('order_api', 'credits')",
            "category.name != 'Retail Distribution'",
            "subcategory.name != 'Retail Distribution'",
        ]
        conditions.extend(super().get_conditions())
        return conditions

    def save_line(self, obj, response=None):
        try:
            mapping = [
                "ygg_record_id",
                "corporate_id",
                "is_channel_incentive",
                "discounted_amount",
                "discount_fixed",
                "discount_percentage",
                "currency_id",
                "commission_value",
                "sold_on",
                "redeemed_date",
                "cancelled_date",
                "expiry_date",
                "amount_in_currency",
                "fulfillment_date",
                "product_id",
                "amount_in_base_currency",
                "discount_amount_in_base_currency",
                "amount_in_aed",
                "commission_rate"
            ]
            corporate_gift_data = self.get_data(
                response, mapping, include_db_name=False
            )
            is_channel_incentive = corporate_gift_data.pop("is_channel_incentive")
            if corporate_gift_data["ygg_record_id"]:
                currency = False
                if corporate_gift_data["currency_id"]:
                    currency = (
                        self.config.env["ygg.currency"]
                        .sudo()
                        .search(
                            [
                                (
                                    "iso_code",
                                    "=",
                                    corporate_gift_data["currency_id"].upper(),
                                )
                            ]
                        )
                        .currency_id.id
                    )
                brand = False
                if corporate_gift_data["product_id"]:
                    brand = (
                        self.config.env["product.product"]
                        .sudo()
                        .search(
                            [
                                (
                                    "product_code",
                                    "=",
                                    corporate_gift_data["product_id"].upper(),
                                )
                            ],
                            limit=1,
                        )
                        .id
                    )
                corporate = (
                    self.config.env["res.partner"]
                    .sudo()
                    .search(
                        [("contact_code", "=", corporate_gift_data["corporate_id"])],
                        limit=1,
                    )
                    .id
                )
                corporate_gift_data.update(
                    {
                        "currency_id": currency,
                        "product_id": brand,
                        "corporate_id": corporate,
                    }
                )
                legacy_order_item = (
                    self.config.env["legacy.gift.line"]
                    .sudo()
                    .search(
                        [("ygg_record_id", "=", corporate_gift_data["ygg_record_id"])]
                    )
                )
                legacy_order_item and legacy_order_item.write(corporate_gift_data)
                if not legacy_order_item:
                    obj.write(
                        {
                            "total_amount": corporate_gift_data.pop(
                                "amount_in_base_currency", 0
                            ),
                            "is_channel_incentive": is_channel_incentive,
                            "legacy_order_lines": [(0, 0, corporate_gift_data)],
                        }
                    )
        except Exception as e:
            logger.error(
                f"Failed to create {self.TABLE_NAME} line under request id: "
                f"{obj.ygg_record_id} with error {e}",
            )


class CorporateRegion(TaskBase):
    TABLE_NAME = "ygag_corporate_corporateregion"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "ygag_corporate_corporateregion.date_modified"
    ]  # NOQA


class StoreBrand(TaskBase):
    TABLE_NAME = "ygag_store_brand"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["ygag_store_brand.date_modified"]  # NOQA

    def get_data(self, row, mapping=None, include_db_name=True):
        data = super().get_data(row, mapping, include_db_name)
        data.update({"is_brand": 1, "detailed_type": "product"})
        return data


class BusinessLevelCorporateCategory(TaskBase):
    TABLE_NAME = "ygag_corporate_businesslevelcorporatecategory"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "ygag_corporate_businesslevelcorporatecategory.date_modified"  # NOQA
    ]


class CorporateCategory(TaskBase):
    TABLE_NAME = "ygag_corporate_corporatecategory"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "ygag_corporate_corporatecategory.date_modified"
    ]  # NOQA

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        sub_category_id = indirect_many2one_data["business_level_subcateg_id"]
        if sub_category_id:
            category_query = f"""
                SELECT id,name
                FROM ygag_corporate_businesslevelcorporatesubcategory
                WHERE id = {sub_category_id}
            """
            corporate_category_data = self.get_results(
                category_query, result_type="single"
            )
            sub_category_id, name = corporate_category_data
            sub_category = (
                self.config.env["ygg.business.level.subcategory"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
            if sub_category:
                data["business_level_subcateg_id"] = sub_category
            else:
                sub_category_data = {
                    "name": name,
                    "db_name": self.config.db_name,
                }
                data["business_level_subcateg_id"] = (
                    self.config.env["ygg.business.level.subcategory"]
                    .sudo()
                    .create(sub_category_data)
                    .id
                )


class BusinessLevelCorporateSubcategory(TaskBase):
    TABLE_NAME = "ygag_corporate_businesslevelcorporatesubcategory"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "ygag_corporate_businesslevelcorporatesubcategory.date_modified"  # NOQA
    ]

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        business_category_id = indirect_many2one_data["business_level_categ_id"]
        if business_category_id:
            category_query = f"""
                SELECT id,name
                FROM ygag_corporate_businesslevelcorporatecategory
                WHERE id = {business_category_id}
            """
            business_category_data = self.get_results(
                category_query, result_type="single"
            )
            business_category_id, name = business_category_data
            business_category = (
                self.config.env["ygg.business.level.category"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
            if business_category:
                data["business_level_categ_id"] = business_category
            else:
                business_category_data = {
                    "name": name,
                    "db_name": self.config.db_name,
                }
                data["business_level_categ_id"] = (
                    self.config.env["ygg.business.level.category"]
                    .sudo()
                    .create(business_category_data)
                    .id
                )


class Corporate(TaskBase):
    TABLE_NAME = "ygag_corporate_corporate"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["ygag_corporate_corporate.date_modified"]  # NOQA
    BATCH_COUNT = 10

    def get_data(self, row, mapping=None, include_db_name=True):
        data = super().get_data(row, mapping, include_db_name)
        data.update(
            {
                "customer_rank": 1,
                "supplier_rank": 0,
            }
        )
        return data

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        global corporate_regions, corporate_categories, base_currencies
        global business_categories, business_sub_categories
        corporate_region_id = indirect_many2one_data.get("corporate_region_id")
        if corporate_region_id not in corporate_regions:
            corporate_region_query = f"""
                SELECT id, name
                FROM ygag_corporate_corporateregion
                WHERE id =  {corporate_region_id}
            """
            _, name = self.get_results(corporate_region_query, result_type="single")
            corporate_region = (
                self.config.env["ygg.corporate.region"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
            if not corporate_region:
                corporate_data = {
                    "name": name,
                    "db_name": self.config.db_name,
                }
                corporate_region = (
                    self.config.env["ygg.corporate.region"]
                    .sudo()
                    .create(corporate_data)
                    .id
                )
            corporate_regions[corporate_region_id] = corporate_region
        data["corporate_region_id"] = corporate_regions[corporate_region_id]

        corporate_category_id = indirect_many2one_data.get("corporate_categ_id")
        if corporate_category_id not in corporate_categories:
            corporate_category_query = f"""
                SELECT id,name
                FROM ygag_corporate_corporatecategory
                WHERE id = {corporate_category_id}
            """
            corporate_category_data = self.get_results(
                corporate_category_query, result_type="single"
            )
            _, name = corporate_category_data
            corporate_categories[corporate_category_id] = (
                self.config.env["ygg.corporate.category"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
        data["corporate_categ_id"] = corporate_categories[corporate_category_id]

        base_currency_id = indirect_many2one_data.get("base_currency_id")
        if base_currency_id not in base_currencies:
            base_currencies[base_currency_id] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", base_currency_id.upper())])
                .currency_id.id
            )
        data["base_currency_id"] = base_currencies[base_currency_id]

        business_category_id = indirect_many2one_data.get("business_level_categ_id")
        if business_category_id not in business_categories:
            category_query = f"""
                SELECT id,name
                FROM ygag_corporate_businesslevelcorporatecategory
                WHERE id = {business_category_id}
            """
            business_category_data = self.get_results(
                category_query, result_type="single"
            )
            business_category_id, name = business_category_data
            business_category = (
                self.config.env["ygg.business.level.category"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
            if not business_category:
                business_category_data = {
                    "name": name,
                    "db_name": self.config.db_name,
                }
                data["business_level_categ_id"] = (
                    self.config.env["ygg.business.level.category"]
                    .sudo()
                    .create(business_category_data)
                    .id
                )
            business_categories[business_category_id] = business_category
        data["business_level_categ_id"] = business_categories[business_category_id]

        sub_category_id = indirect_many2one_data["business_level_subcateg_id"]
        if sub_category_id not in business_sub_categories:
            sub_category_query = f"""
                SELECT id, name
                FROM ygag_corporate_businesslevelcorporatesubcategory
                WHERE id = {sub_category_id}
            """
            _, name = self.get_results(sub_category_query, result_type="single")
            sub_category = (
                self.config.env["ygg.business.level.subcategory"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
            if not sub_category:
                sub_category_data = {
                    "name": name,
                    "db_name": self.config.db_name,
                }
                sub_category = (
                    self.config.env["ygg.business.level.subcategory"]
                    .sudo()
                    .create(sub_category_data)
                    .id
                )
            business_sub_categories[sub_category_id] = sub_category
        data["business_level_subcateg_id"] = business_sub_categories[sub_category_id]


class CorporatePayment(TaskBase):
    TABLE_NAME = "ygag_corporate_corporatepayment"  # NOQA
    JOINS = f"JOIN ygag_corporate_corporate ycc ON {TABLE_NAME}.corporate_id = ycc.id"

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        if currency_id := indirect_many2one_data["currency_id"]:
            query = CURRENCY_QUERY % currency_id
            _, currency_code = self.get_results(query, "single")
            data["currency_id"] = (
                self.config.env["ygg.currency"].sudo().search(
                    [("iso_code", "=", currency_code.upper())]
                )
                .currency_id.id
            )

    def get_conditions(self):
        conditions = [
            "ycc.is_rewards_corporate = FALSE",
            "ycc.is_gift_shop_corporate = FALSE",
        ]
        conditions.extend(super().get_conditions())
        return conditions
