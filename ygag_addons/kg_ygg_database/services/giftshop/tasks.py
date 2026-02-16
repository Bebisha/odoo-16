from ..core.tasks import TaskBase

# Global variables to avoid re-evaluations db queries
currencies = {}
countries = {}
corporates = {}
brands = {}


class CorporatePayment(TaskBase):
    TABLE_NAME = "corporates_corporatepayment"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporatepayment.modified_on"]  # NOQA

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        currency_id = indirect_many2one_data["currency_id"]
        if currency_id:
            gift_currency_query = f"""
                SELECT id, iso_code
                FROM currencies_currency
                WHERE id = {currency_id}
            """
            foreign_currency_data = self.get_results(
                gift_currency_query, result_type="single"
            )
            currency_id, currency_code = foreign_currency_data
            data["currency_id"] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", currency_code.upper())])  # NOSONAR
                .currency_id.id
            )

        corporate_id = indirect_many2one_data["corporate_id"]
        if corporate_id:
            corporate_query = f"""
                SELECT reference_id, name
                FROM corporates_corporate
                WHERE id = {corporate_id}
            """
            corporate_code, corporate_name = self.get_results(
                corporate_query, result_type="single"
            )
            corporate = (
                self.config.env["res.partner"]
                .sudo()
                .search([("contact_code", "=", corporate_code)], limit=1)  # NOSONAR
            )
            if corporate:
                data["corporate_id"] = corporate.id
            else:
                corporate_data = {
                    "name": corporate_name,
                    "id": corporate_id,
                    "contact_code": corporate_code,
                    "db_name": self.config.db_name,
                }
                data["corporate_id"] = (
                    self.config.env["res.partner"].sudo().create(corporate_data).id
                )


class ActivationCodeOrder(TaskBase):
    TABLE_NAME = "corporates_activationcodeorder"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "corporates_activationcodeorder.modified_on"
    ]  # NOQA

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        global currencies, countries, corporates, brands
        currency_id = indirect_many2one_data["currency_id"]
        if currency_id not in currencies:
            currency_query = f"""
                SELECT id, iso_code FROM currencies_currency WHERE id = {currency_id}
            """
            currency_id, currency_code = self.get_results(
                currency_query, result_type="single"
            )
            currencies[currency_id] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", currency_code.upper())])
                .currency_id.id
            )
        data["currency_id"] = currencies[currency_id]

        country_id = indirect_many2one_data["country_id"]
        if country_id not in countries:
            country_query = f"""
                SELECT id, iso_code FROM countries_country WHERE id = {country_id}
            """
            country_id, country_code = self.get_results(
                country_query, result_type="single"
            )
            countries[country_id] = (
                self.config.env["ygg.country"]
                .sudo()
                .search([("iso_code", "=", country_code.upper())])
                .country_id.id
            )
        data["country_id"] = countries[country_id]

        corporate_id = indirect_many2one_data["corporate_id"]
        if corporate_id not in corporates:
            corporate_query = f"""
                SELECT reference_id, name FROM corporates_corporate WHERE id = {corporate_id}
            """
            corporate_code, corporate_name = self.get_results(
                corporate_query, result_type="single"
            )
            corporate = (
                self.config.env["res.partner"]
                .sudo()
                .search([("contact_code", "=", corporate_code)])
            )
            if not corporate:
                corporate = (
                    self.config.env["res.partner"]
                    .sudo()
                    .create(
                        {
                            "name": corporate_name,
                            "ygg_record_id": corporate_id,
                            "contact_code": corporate_code,
                            "db_name": self.config.db_name,
                        }
                    )
                )
            corporates[corporate_id] = corporate.id
        data["corporate_id"] = corporates[corporate_id]

        brand_id = indirect_many2one_data["brand_id"]
        if brand_id not in brands:
            brand_query = f"""
                SELECT code, name FROM stores_brand WHERE id = {brand_id}
            """
            brand_code, brand_name = self.get_results(brand_query, result_type="single")
            brand = (
                self.config.env["product.product"]
                .sudo()
                .search([("product_code", "=", brand_code)], limit=1)  # NOSONAR
            )
            if not brand:
                brand = (
                    self.config.env["product.product"]
                    .sudo()
                    .create(
                        {
                            "name": brand_name,
                            "is_brand": True,
                            "detailed_type": "product",
                            "ygg_record_id": brand_id,
                            "product_code": brand_code,
                            "db_name": self.config.db_name,
                        }
                    )
                )
            brands[brand_id] = brand.id
        data["brand_id"] = brands[brand_id]

    def save_line(self, obj, response=None):
        order_line_query = f"""
            SELECT
                activation_code.id AS code_id,
                activation_code.status AS code_status,
                activation_code.amount AS code_amount,
                activation_code.commission_value AS code_commission_value,
                activation_code.sold_on AS code_sold_on,
                activation_code.expiry_date AS expiry_date,
                activation_code.cancelled_on AS cancelled_on,
                activation_code.discount_fixed AS code_discount_fixed,
                activation_code.reference_id,
                corporates_activationcodederivate.corporate_discount_amount_in_base_currency,
                corporates_activationcodederivate.gift_value_in_base_currency,
                corporate_gift.id AS gift_id,
                corporate_gift.status AS gift_status,
                corporate_gift.created_on AS gift_created_on,
                corporate_gift.commission_value AS gift_commission_value,
                corporate_gift.discount_fixed AS gift_discount_fixed,
                corporate_gift.sold_on AS gift_sold_on,
                corporate_gift.redeemed_on AS gift_redeemed_on,
                corporate_gift.swapped_date AS gift_swapped_date,
                corporate_gift.amount AS gift_amount
            FROM 
                corporates_generatedactivationcode AS activation_code
            LEFT JOIN 
                corporates_gift AS corporate_gift
                ON corporate_gift.activation_code_id = activation_code.id
            INNER JOIN 
                corporates_activationcodederivate 
                ON activation_code.id = corporates_activationcodederivate.activation_code_id
            WHERE 
                code_order_id = {obj.ygg_record_id}
        """

        order_line_response = self.get_results(order_line_query)
        order_line_mapping = [
            "ygg_record_id",
            "status",
            "amount",
            "commission_value",
            "sold_on",
            "expiry_date",
            "cancelled_on",
            "discount_fixed",
            "reference_id",
            "discount_amount_in_base_currency",
            "base_amount",
        ]
        corporate_gift_mapping = [
            "ygg_record_id",
            "status",
            "created_on",
            "commission_value",
            "discount_fixed",
            "sold_on",
            "redeemed_on",
            "swapped_date",
            "amount",
        ]
        for rows in order_line_response:
            for row in rows:
                order_line_data = self.get_data(
                    row[: len(order_line_mapping)],
                    order_line_mapping,
                    include_db_name=False,
                )
                order_line_data.update(
                    {
                        "brand_id": obj.brand_id.id,
                        "corporate_id": obj.corporate_id.id,
                        "code_order_id": obj.id,
                        "currency_id": obj.currency_id.id,
                        "sold_on": (
                            order_line_data["sold_on"].replace(tzinfo=None)
                            if order_line_data["sold_on"]
                            else False
                        ),
                        "expiry_date": (
                            order_line_data["expiry_date"].replace(tzinfo=None)
                            if order_line_data["expiry_date"]
                            else False
                        ),
                        "cancelled_on": (
                            order_line_data["cancelled_on"].replace(tzinfo=None)
                            if order_line_data["cancelled_on"]
                            else False
                        ),
                        "invoicing_type": obj.invoicing_type,
                    }
                )
                order_line = self.config.env["gift.shop.order.line"].search(
                    [("ygg_record_id", "=", order_line_data["ygg_record_id"])], limit=1
                )
                if order_line:
                    # Update the existing order line
                    order_line.write(order_line_data)
                else:
                    # Create a new order line
                    obj.write({"order_lines": [(0, 0, order_line_data)]})

                corporate_gift_data = self.get_data(
                    row[-len(corporate_gift_mapping) :],
                    corporate_gift_mapping,
                    include_db_name=False,
                )
                corporate_gift_data.update(
                    {
                        "brand_id": obj.brand_id.id,
                        "corporate_id": obj.corporate_id.id,
                        "currency_id": obj.currency_id.id,
                        "sold_on": (
                            corporate_gift_data["sold_on"].replace(tzinfo=None)
                            if corporate_gift_data["sold_on"]
                            else False
                        ),
                        "created_on": (
                            corporate_gift_data["created_on"].replace(tzinfo=None)
                            if corporate_gift_data["created_on"]
                            else False
                        ),
                        "redeemed_on": (
                            corporate_gift_data["redeemed_on"].replace(tzinfo=None)
                            if corporate_gift_data["redeemed_on"]
                            else False
                        ),
                        "swapped_date": (
                            corporate_gift_data["swapped_date"].replace(tzinfo=None)
                            if corporate_gift_data["swapped_date"]
                            else False
                        ),
                    }
                )
                corporate_gift = self.config.env["gift.shop.gifts"].search(
                    [("ygg_record_id", "=", corporate_gift_data["ygg_record_id"])],
                    limit=1,
                )
                if corporate_gift:
                    corporate_gift.write(corporate_gift_data)
                else:
                    self.config.env["gift.shop.gifts"].create(corporate_gift_data)

    def save_object(self, data, primary_key_field_name):
        key = "ygg_record_id"
        if pk := data.get(key):
            data["order_id"] = "GS-%s" % pk
        return super().save_object(data, primary_key_field_name)


class CorporateRegion(TaskBase):
    TABLE_NAME = "corporates_corporateregion"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporateregion.modified_on"]  # NOQA


class Corporate(TaskBase):
    TABLE_NAME = "corporates_corporate"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporate.modified_on"]  # NOQA

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        gift_currency_id = indirect_many2one_data["base_currency_id"]
        if gift_currency_id:
            gift_currency_query = f"""
                SELECT id, iso_code
                  FROM currencies_currency
                 WHERE id = {gift_currency_id}
            """
            currency_id, code = self.get_results(
                gift_currency_query, result_type="single"
            )
            data["base_currency_id"] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", code.upper())])
                .currency_id.id
            )

        corporate_region_id = indirect_many2one_data["corporate_region_id"]
        if corporate_region_id:
            region_query = f"""
                SELECT name,code
                  FROM corporates_corporateregion
                 WHERE id = {corporate_region_id}
            """
            corporate_region_data = self.get_results(region_query, result_type="single")
            name, code = corporate_region_data
            region = (
                self.config.env["ygg.corporate.region"]
                .sudo()
                .search([("code", "=", code)], limit=1)
                .id
            )
            if region:
                data["corporate_region_id"] = region
            else:
                region_data = {
                    "name": name,
                    "code": code,
                    "db_name": self.config.db_name,
                }
                data["corporate_region_id"] = (
                    self.config.env["ygg.corporate.region"]
                    .sudo()
                    .create(region_data)
                    .id
                )
        category_id = indirect_many2one_data["corporate_categ_id"]
        if category_id:
            category_query = f"""
                SELECT id,name
                  FROM corporates_corporatecategory
                 WHERE id = {category_id}
            """
            category_data = self.get_results(category_query, result_type="single")
            _, name = category_data
            data["corporate_categ_id"] = (
                self.config.env["ygg.corporate.category"]
                .sudo()
                .search([("name", "=", name)], limit=1)
                .id
            )
