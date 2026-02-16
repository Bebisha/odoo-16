from ..core.tasks import TaskBase


class ClientTransactionData(TaskBase):
    TABLE_NAME = "youpayclient_youpayclienttransactiondata" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "youpayclient_youpayclienttransactiondata.modified_on"  # NOQA
    ]


class GroupGift(TaskBase):
    TABLE_NAME = "gifts_groupgift" # NOQA
    PK = "organizerrecipientbase_ptr_id" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "gifts_groupgift.modified_on",  # NOQA
    ]

    def get_conditions(self):
        conditions = ["status in ('utilized', 'utilised', 'sent', 'expired')"]
        conditions.extend(super().get_conditions())
        return conditions

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        currency_id = indirect_many2one_data["currency_id"]
        if currency_id:
            currency_query = f"""
                SELECT id, iso_code FROM currencies_currency WHERE id = {currency_id}
            """
            _, currency_code = self.get_results(
                currency_query, result_type="single"
            )
            data["currency_id"] = self.config.env[
                "ygg.currency"].sudo().search(
                [("iso_code", "=", currency_code.upper())]).currency_id.id

        country_id = indirect_many2one_data["country_id"]
        if country_id:
            country_query = f"""
                SELECT id, iso_code FROM countries_country WHERE id = {country_id}
            """
            _, country_code = self.get_results(
                country_query, result_type="single"
            )
            data["country_id"] = self.config.env[
                "ygg.country"].sudo().search(
                [("iso_code", "=", country_code.upper())]).country_id.id

        brand_id = indirect_many2one_data["brand_id"]
        if brand_id:
            brand_query = f"""
                SELECT code, name FROM stores_brand WHERE id = {brand_id}
            """
            brand_code, brand_name = self.get_results(
                brand_query, result_type="single"
            )
            brand = self.config.env["product.product"].sudo().search(  # NOSONAR
                [("product_code", "=", brand_code)], limit=1)
            if brand:
                data["brand_id"] = brand.id
            else:
                data["brand_id"] = self.config.env["product.product"].sudo().create(
                    {
                        "name": brand_name,
                        "is_brand": True,
                        "detailed_type": "product",
                        "ygg_record_id": brand_id,
                        "product_code": brand_code,
                        "db_name": self.config.db_name,
                    }
                ).id

    def save_line(self, obj, response=None):
        order_line_query = f"""
            SELECT
            invoice.id AS invoice_id,
            invoice.service_charge AS process_fee,
            invoice.service_charge AS commission_amount,
            invoice.vat_amount,
            invoice.processing_fee_in_aed,
            invoice.vat_amount_in_aed,
            contribution.id AS contribution_id,
            contribution.name,
            contribution.amount,
            contribution.gift_id,
            contribution.state,
            contribution.amount_in_aed,
            contribution.created_on,
            transaction_data.id AS transaction_id,
            transaction_data.amount AS transaction_amount,
            transaction_data.service_fee,
            transaction_data.currency,
            transaction_data.base_amount,
            transaction_data.vat_amount AS transaction_vat_amount,
            transaction_data.customer_email,
            transaction_data.payment_gateway,
            transaction_data.customer_name,
            transaction_data.paid_amount,
            transaction_data.payment_status,
            transaction_data.payment_reference,
            transaction_data.order_reference,
            transaction_data.payment_method,
            transaction_data.payable_amount,
            transaction_data.redeemed_amount
            FROM gifts_giftcontribution AS contribution
            INNER JOIN sales_invoice AS invoice
            ON invoice.object_id = contribution.id
            AND invoice.state = 'paid'
            LEFT JOIN youpayclient_youpayclienttransactiondata as transaction_data
            ON transaction_data.invoice_id::bigint = invoice.id
            AND transaction_data.payment_status in ('paid', 'refunded', 'chargeback')
            WHERE contribution.state = 'contributed'
            AND contribution.gift_id = {obj.ygg_record_id}
        """
        response = self.get_results(order_line_query)
        order_line_mapping = [
            "inv_id",
            "process_fees",
            "commission_amount",
            "vat_amount",
            "settlement_service_fee",
            "settlement_vat_amount",
            "ygg_record_id",
            "name",
            "amount",
            "gift_id",
            "state",
            "amount_in_aed",
            "created_on",
        ]
        transaction_data_mapping = [
            "ygg_record_id",
            "amount",
            "revenue_processing_fee",
            "currency",
            "base_amount",
            "vat_amount",
            "customer_email",
            "payment_gateway",
            "customer_name",
            "paid_amount",
            "payment_status",
            "payment_reference",
            "order_reference",
            "payment_method",
            "amount_by_card",
            "amount_by_point",
        ]
        for rows in response:
            for row in rows:
                order_line_data = self.get_data(
                    row[:len(order_line_mapping)],
                    order_line_mapping,
                    include_db_name=False
                )
                payment_gateway_data = self.get_data(
                    row[-len(transaction_data_mapping):],
                    transaction_data_mapping,
                    include_db_name=False
                )
                payment_gateway_data.update({
                    "group_gift_order_id": obj.sudo().id,
                    "order_create_date": obj.sudo().created_on
                })
                payment_gateway = None
                if payment_gateway_data["ygg_record_id"]:
                    payment_gateway = self.config.env["payment.gateway"].sudo().search(
                        [("ygg_record_id", "=", payment_gateway_data["ygg_record_id"])],
                        limit=1)
                    if payment_gateway:
                        payment_gateway.write(payment_gateway_data)
                    else:
                        payment_gateway = (
                            self.config.env["payment.gateway"].sudo().create(
                                payment_gateway_data
                            ))
                order_line_data.update({
                    "payment_gateway_id": (
                        payment_gateway.id if payment_gateway else False
                    ),
                    "currency_id": obj.currency_id.id,
                    "created_on": (
                        order_line_data["created_on"].replace(tzinfo=None)
                        if order_line_data["created_on"] else False
                    ),
                })
                order_line = self.config.env["gift.contribution.line"].search(
                    [("ygg_record_id", "=", order_line_data["ygg_record_id"])], limit=1)
                order_line and order_line.write(order_line_data)
                if not order_line:
                    obj.write({"order_line": [(0, 0, order_line_data)]})
