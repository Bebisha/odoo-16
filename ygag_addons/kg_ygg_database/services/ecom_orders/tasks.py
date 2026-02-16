import logging

from ..core.tasks import TaskBase
from .constansts import (
    COUNTRY_QUERY,
    ORDER_ITEM_QUERY,
    ORDER_LINE_QUERY,
    PAYMENT_DETAIL_QUERY,
    PAYMENT_DETAIL_MAPPING,
    ORDER_LINE_MAPPING,
    GATEWAY_TRANSACTION_QUERY,
    TRANSACTION_SELECTION
)
from ..core.utils import get_row_from_result, get_or_create, first

logger = logging.getLogger()

# Global variables to avoid re-evaluations db queries
regions = {}
currencies = {}


class Order(TaskBase):
    TABLE_NAME = "order_order"
    # fmt: off
    LINE_MAPPING = [
        "line_price_before_discounts_incl_tax", "line_price_before_discounts_excl_tax",
        "pat_id", "pat_code", "pat_name", "con_name", "con_code", "prod_id",
        "prod_code", "retailer_id", "ret_id", "ret_name", "ret_code",
        "prod_name", "store_id", "id", "order_id", "partner_name",
        "partner_id", "quantity", "line_price_incl_tax",
        "line_price_excl_tax", "line_price_before_discounts_incl_tax",
        "line_price_before_discounts_excl_tax", "unit_price_incl_tax",
        "unit_price_excl_tax", "status", "partner_id", "product_id",
        "created_on", "line_reference", "modified_on", "line_order_id"
    ]
    # fmt: on

    def get_conditions(self):
        conditions = ["order_order.status='Completed'"]
        conditions.extend(super().get_conditions())
        return conditions

    def update_indirect_many2one_data(self, data, indirect_data):
        global regions
        region_id = indirect_data.get("region_id", "")
        if region_id not in regions:
            query = COUNTRY_QUERY % region_id
            name, country_id = self.get_results(query, "single")
            _, region = get_or_create(
                env=self.config.env,
                model="ygg.country",
                pattern=("iso_code", "=", country_id),
                defaults=dict(
                    name=name,
                    iso_code=country_id,
                    db_name=self.config.db_name,
                ),
            )
            regions[region_id] = region.id
        data["region_id"] = regions[region_id]

        global currencies
        currency_string = indirect_data.pop("currency_id", "")
        if currency_string not in currencies:
            currency_id = (
                self.config.env["res.currency"].sudo().search(
                    [("name", "=", currency_string)], limit=1
                ).id
            )
            currencies[currency_string] = currency_id
        data["currency_id"] = currencies[currency_string]

        gateway_currency_string = indirect_data.pop("gateway_currency_id", "")
        if gateway_currency_string not in currencies:
            gateway_currency_id = (
                self.config.env["res.currency"].sudo().search(
                    [("name", "=", gateway_currency_string)], limit=1
                ).id
            )
            currencies[gateway_currency_string] = gateway_currency_id
        data["gateway_currency_id"] = currencies[gateway_currency_string]

    def save_line(self, obj, response=None):
        lines = self.get_results(ORDER_ITEM_QUERY % obj.ygg_record_id)
        for row in get_row_from_result(lines):
            row = self.get_data(row, self.LINE_MAPPING, False)
            product_code = row["prod_code"]
            _, product = get_or_create(
                env=self.config.env,
                model="product.product",
                pattern=("product_code", "=", product_code),
                defaults=dict(
                    is_brand=True,
                    product_code=product_code,
                    detailed_type="product",
                    name=row["prod_name"],
                    db_name=self.config.db_name,
                    ygg_record_id=row["product_id"],
                ),
            )
            product_id = product.id

            _, retailer = get_or_create(
                env=self.config.env,
                model="res.partner",
                pattern=("contact_code", "=", row["ret_code"]),
                defaults=dict(
                    supplier_rank=1,
                    name=row["ret_name"],
                    ygg_record_id=row["ret_id"],
                    contact_code=row["ret_code"],
                    db_name=self.config.db_name,
                ),
            )
            retailer.write({"supplier_rank": 1, "customer_rank": 0})
            retailer_id = retailer.id
            product.retailer_id = retailer_id

            _, region = get_or_create(
                env=self.config.env,
                model="ygg.country",
                pattern=("iso_code", "=", row["con_code"]),
                defaults=dict(
                    name=row["con_name"],
                    iso_code=row["con_code"],
                    db_name=self.config.db_name,
                ),
            )
            if company := first(
                env=self.config.env,
                model="res.company",
                func=lambda x: x.country_id.id == region.country_id.id,
            ):
                _, region = get_or_create(
                    env=self.config.env,
                    model="ygg.corporate.region",
                    pattern=("company_id", "=", company.id),
                )
                product and product.write({"region_id": region.id})

            _, partner = get_or_create(
                env=self.config.env,
                model="res.partner",
                pattern=("contact_code", "=", row["pat_code"]),
                defaults=dict(
                    supplier_rank=1,
                    name=row["pat_name"],
                    ygg_record_id=row["pat_id"],
                    contact_code=row["pat_code"],
                    db_name=self.config.db_name,
                ),
            )
            partner.write({"supplier_rank": 1, "customer_rank": 0})
            partner_id = partner.id
            _, ecom_line = get_or_create(
                env=self.config.env,
                model="ecom.orders.line",
                pattern=("ygg_record_id", "=", row["id"]),
            )
            ecom_line and ecom_line.write(
                dict(
                    status=row["status"],
                    partner_id=partner_id,
                    product_id=product_id,
                    retailer_id=retailer_id,
                    quantity=row["quantity"],
                    order_id=row["line_order_id"],
                    partner_name=row["partner_name"],
                    line_reference=row["line_reference"],
                    line_price_incl_tax=row["line_price_incl_tax"],
                    line_price_excl_tax=row["line_price_excl_tax"],
                    unit_price_incl_tax=row["unit_price_incl_tax"],
                    unit_price_excl_tax=row["unit_price_excl_tax"],
                    line_price_before_discounts_incl_tax=row[
                        "line_price_before_discounts_incl_tax"
                    ],
                    line_price_before_discounts_excl_tax=row[
                        "line_price_before_discounts_excl_tax"
                    ],
                )
            )

            if not ecom_line:
                line = dict(
                    status=row["status"],
                    partner_id=partner_id,
                    product_id=product_id,
                    ygg_record_id=row["id"],
                    retailer_id=retailer_id,
                    quantity=row["quantity"],
                    order_id=row["line_order_id"],
                    partner_name=row["partner_name"],
                    line_reference=row["line_reference"],
                    line_price_before_discounts_incl_tax=row[
                        "line_price_before_discounts_incl_tax"
                    ],
                    line_price_before_discounts_excl_tax=row[
                        "line_price_before_discounts_excl_tax"
                    ],
                    unit_price_incl_tax=row["unit_price_incl_tax"],
                    unit_price_excl_tax=row["unit_price_excl_tax"],
                    line_price_incl_tax=row["line_price_incl_tax"],
                    line_price_excl_tax=row["line_price_excl_tax"],
                )
                obj.write({"line_ids": [(0, 0, line)]})
            obj.line_ids and self.process_lines(obj, obj.line_ids)
            self.process_payment_detail(obj)
        self.process_payment_gateway(obj)

    def get_currency(self, currency):
        """Fetching currencies from the cache.

        At this stage, currencies are already cached, so additional queries to
        fetch currency data are generally unnecessary.
        """
        global currencies
        if currency not in currencies:
            report_currency_id = (
                self.config.env["res.currency"].sudo().search(
                    [("name", "=", currency)], limit=1
                ).id
            )
            currencies[currency] = report_currency_id
        return currencies[currency]

    def process_lines(self, obj, lines):
        for line in lines:
            mapping = (", ".join(ORDER_LINE_MAPPING), line.ygg_record_id)
            query = ORDER_LINE_QUERY % mapping
            qty_details = self.get_results(query)
            for qty in get_row_from_result(qty_details):
                qty = self.get_data(qty, ORDER_LINE_MAPPING)
                _, qty_obj = get_or_create(
                    env=self.config.env,
                    model="gift.quantity.details",
                    pattern=("ygg_record_id", "=", line["id"]),
                )
                qty_obj and qty_obj.write(
                    dict(
                        denomination_in_cart_currency=qty[
                            "denomination_in_cart_currency"
                        ],
                        denomination_in_denomination_currency=qty[
                            "denomination_in_denomination_currency"
                        ],
                        denomination_in_reporting_currency=qty[
                            "denomination_in_reporting_currency"
                        ],
                        extra_charge_in_cart_currency=qty[
                            "extra_charge_in_cart_currency"
                        ],
                        extra_charge_in_denomination_currency=qty[
                            "extra_charge_in_denomination_currency"
                        ],
                        extra_charge_in_reporting_currency=qty[
                            "extra_charge_in_reporting_currency"
                        ],
                        tax_rate_in_denomination_currency=qty[
                            "tax_rate_in_denomination_currency"
                        ],
                        conversion_rate_cart_currency=qty[
                            "conversion_rate_cart_currency"
                        ],
                        payment_gateway_charge=qty["payment_gateway_charge"],
                        extra_charge_in_denomination_currency_before_pay=qty[
                            "extra_charge_in_denomination_currency_before_pay"
                        ],
                        price_in_denomination_currency_before_pay=qty[
                            "price_in_denomination_currency_before_pay"
                        ],
                        tax_rate_in_denomination_currency_before_pay=qty[
                            "tax_rate_in_denomination_currency_before_pay"
                        ],
                        db_name=obj.db_name,
                        line_id=qty["line_id"],
                        ygg_record_id=qty["id"],
                        conversion_rate=qty["conversion_rate"],
                        delivery_method=qty["delivery_method"],
                        price_in_cart_currency=qty["price_in_cart_currency"],
                        currency_id=self.get_currency(qty["reporting_currency"]),
                        tax_rate_in_cart_currency=qty["tax_rate_in_cart_currency"],
                        price_in_reporting_currency=qty["price_in_reporting_currency"],
                    )
                )
                if not qty_obj:
                    data = (
                        0,
                        0,
                        dict(
                            denomination_in_cart_currency=qty[
                                "denomination_in_cart_currency"
                            ],
                            denomination_in_denomination_currency=qty[
                                "denomination_in_denomination_currency"
                            ],
                            denomination_in_reporting_currency=qty[
                                "denomination_in_reporting_currency"
                            ],
                            extra_charge_in_cart_currency=qty[
                                "extra_charge_in_cart_currency"
                            ],
                            extra_charge_in_denomination_currency=qty[
                                "extra_charge_in_denomination_currency"
                            ],
                            extra_charge_in_reporting_currency=qty[
                                "extra_charge_in_reporting_currency"
                            ],
                            price_in_reporting_currency=qty[
                                "price_in_reporting_currency"
                            ],
                            tax_rate_in_cart_currency=qty["tax_rate_in_cart_currency"],
                            tax_rate_in_denomination_currency=qty[
                                "tax_rate_in_denomination_currency"
                            ],
                            conversion_rate_cart_currency=qty[
                                "conversion_rate_cart_currency"
                            ],
                            payment_gateway_charge=qty["payment_gateway_charge"],
                            extra_charge_in_denomination_currency_before_pay=qty[
                                "extra_charge_in_denomination_currency_before_pay"
                            ],
                            price_in_denomination_currency_before_pay=qty[
                                "price_in_denomination_currency_before_pay"
                            ],
                            tax_rate_in_denomination_currency_before_pay=qty[
                                "tax_rate_in_denomination_currency_before_pay"
                            ],
                            db_name=obj.db_name,
                            line_id=qty["line_id"],
                            ygg_record_id=qty["id"],
                            conversion_rate=qty["conversion_rate"],
                            delivery_method=qty["delivery_method"],
                            price_in_cart_currency=qty["price_in_cart_currency"],
                            currency_id=self.get_currency(qty["reporting_currency"]),
                        ),
                    )
                    line.write({"quantity_detail_ids": [data]})

    def process_payment_detail(self, obj):
        mapping = (", ".join(PAYMENT_DETAIL_MAPPING), obj.ygg_record_id)
        query = PAYMENT_DETAIL_QUERY % mapping
        payment_details = self.get_results(query, "single")
        data = self.get_data(payment_details, PAYMENT_DETAIL_MAPPING, False)
        _, payment_obj = get_or_create(
            env=self.config.env,
            model="gift.order.payment",
            pattern=("ygg_record_id", "=", data["id"]),
        )
        payment_obj and payment_obj.write(
            dict(
                ygg_record_id=data["id"],
                order_id=data["order_id"],
                db_name=self.config.db_name,
                name=data["payment_gateway"],
                paid_amount=data["paid_amount"],
                payment_method=data["payment_method"],
                processing_fee=data["processing_fee"],
                payment_status=data["payment_status"],
                settlement_entity=data["settlement_entity"],
                currency_id=self.get_currency(data["currency"]),
            )
        )
        if not payment_obj:
            value = (
                0,
                0,
                dict(
                    db_name=obj.db_name,
                    ygg_record_id=data["id"],
                    order_id=data["order_id"],
                    name=data["payment_gateway"],
                    paid_amount=data["paid_amount"],
                    payment_method=data["payment_method"],
                    processing_fee=data["processing_fee"],
                    payment_status=data["payment_status"],
                    settlement_entity=data["settlement_entity"],
                    currency_id=self.get_currency(data["currency"]),
                ),
            )
            obj.write({"payment_details_ids": [value]})

    def process_payment_gateway(self, obj):
        payment_gateway = (
            self.config.env["ecom.payment.gateway"].sudo().search(
                [("transaction_id", "=", obj.transaction_id)], limit=1
            )
        )
        obj.sudo().ecom_payment_gateway_id = payment_gateway.id

        def update():
            nonlocal payment_gateway
            payment_gateway.sudo().write(
                dict(
                    ecom_order_id=obj.id,
                    ecom_date_placed=obj.sudo().date_placed,
                )
            )

        def create():
            obj.sudo().ecom_payment_gateway_id = False
            mapping = (", ".join(TRANSACTION_SELECTION), obj.transaction_id)
            query = GATEWAY_TRANSACTION_QUERY % mapping
            results = self.get_results(query)
            for result in get_row_from_result(results):
                data = self.get_data(result, TRANSACTION_SELECTION, False)
                val = dict(
                    amount=data["amount"],
                    ygg_record_id=data["id"],
                    currency=data["currency"],
                    ecom_order_id=obj.id,
                    vat_amount=data["vat_amount"],
                    base_amount=data["base_amount"],
                    paid_amount=data["paid_amount"],
                    customer_name=data["customer_name"],
                    payment_status=data["payment_status"],
                    payment_method=data["payment_method"],
                    transaction_id=data["transaction_id"],
                    customer_email=data["customer_email"],
                    amount_by_card=data["payable_amount"],
                    order_reference=data["order_reference"],
                    payment_gateway=data["payment_gateway"],
                    amount_by_point=data["redeemed_amount"],
                    ecom_date_placed=obj.sudo().date_placed,
                    revenue_processing_fee=data["service_fee"],
                    payment_reference=data["payment_reference"],
                )
                ecom_payment_gateway_id = (
                    self.config.env["ecom.payment.gateway"].sudo().create(val)
                )
                obj.sudo().ecom_payment_gateway_id = ecom_payment_gateway_id.sudo().id

        payment_gateway and update()
        if not payment_gateway:
            create()


class ClientTransactionData(TaskBase):
    TABLE_NAME = "youpayclient_youpayclienttransactiondata"  # NOQA
