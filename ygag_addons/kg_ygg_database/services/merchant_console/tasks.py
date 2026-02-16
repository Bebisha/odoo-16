from ..core.tasks import TaskBase
from .constants import CURRENCY_QUERY


class Currency(TaskBase):
    TABLE_NAME = "configuration_currency"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["configuration_currency.modified_date"]


class OwnerEntity(TaskBase):
    TABLE_NAME = "brand_ownerentity" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["brand_ownerentity.modified_date"] # NOQA


class ExchangeRate(TaskBase):
    TABLE_NAME = "configuration_currencyexchangerate" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["configuration_currencyexchangerate.modified_date"] # NOQA

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        base_currency_id = indirect_many2one_data["from_cur_id"]
        if base_currency_id:
            base_currency_query = f"""
                SELECT currency.id, currency.code 
                FROM configuration_basecurrency AS base_currency 
                INNER JOIN configuration_currency AS currency 
                ON currency.id = base_currency.currency_id  
                WHERE base_currency.id = {base_currency_id}
            """
            base_currency_data = self.get_results(
                base_currency_query, result_type="single"
            )
            name, code = base_currency_data
            data["from_cur_id"] = self.config.env[
                "ygg.currency"].sudo().search(
                [("iso_code", "=", code.upper())]).currency_id.id
        foreign_currency_id = indirect_many2one_data["to_cur_id"]
        if foreign_currency_id:
            foreign_currency_query = f"""
                SELECT id,code 
                FROM configuration_currency 
                WHERE id = {foreign_currency_id}
            """
            foreign_currency_data = self.get_results(
                foreign_currency_query, result_type="single"
            )
            name, code = foreign_currency_data
            data["to_cur_id"] = self.config.env[
                "ygg.currency"].sudo().search(
                [("iso_code", "=", code.upper())]).currency_id.id


class Company(TaskBase):
    TABLE_NAME = "company_company"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["company_company.modified_date"]

    def get_data(self, row, mapping=None, include_db_name=True):
        data = super().get_data(row, mapping=None, include_db_name=True)
        data.update({
            "new_retailer": True,
        })
        return data

    def save_object(self, data, primary_key_field_name):
        charge_configuration_query = """
            SELECT payment_term, payment_type 
            FROM company_companychargeconfiguration 
            WHERE company_id = %(company_id)s
        """ % {"company_id": data["ygg_record_id"]}
        charge_configuration_data = self.get_results(
            charge_configuration_query, result_type="single"
        )
        if charge_configuration_data:
            payment_term, payment_type = charge_configuration_data
            customer_type = payment_type if payment_type else False
            if payment_term == "on_redemption":
                inventory_category = "redemption"
            elif payment_term == "on_issuance":
                inventory_category = "issuance"
            elif payment_term == "on_sold":
                inventory_category = "sold"
            else:
                inventory_category = False
            data.update({
                "customer_type": customer_type,
                "supplier_rank": 1,
                "customer_rank": 0,
                "inventory_category": inventory_category
            })
        return super().save_object(data, primary_key_field_name)

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        company_region_id = indirect_many2one_data["corporate_region_id"]
        if company_region_id:
            company_region_query = f"""
                SELECT name,code 
                FROM brand_ownerentity 
                WHERE id =  {company_region_id}
            """
            company_region_data = self.get_results(
                company_region_query, result_type="single"
            )
            name, code = company_region_data
            company_region = self.config.env[
                "ygg.corporate.region"].sudo().search(
                [("code", "=", code)], limit=1).id
            if company_region:
                data["corporate_region_id"] = company_region
            else:
                region_data = {
                    "name": name,
                    "code": code,
                    "db_name": self.config.db_name,
                }
                data["corporate_region_id"] = self.config.env[
                    "ygg.corporate.region"].sudo().create(
                    region_data).id


class Brand(TaskBase):
    TABLE_NAME = "brand_brand"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["brand_brand.modified_date"]

    def get_data(self, row, mapping=None, include_db_name=True):
        data = super().get_data(row, mapping=mapping, include_db_name=include_db_name)
        data.update({
            "is_brand": True,
            "detailed_type": "product",
        })
        return data

    def get_currency_code(self, currency_id):
        query = CURRENCY_QUERY % currency_id
        currency_data = self.get_results(query, "single")
        code = None
        if currency_data:
            _, code = currency_data
        return code

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        brand_region = False
        brand_region_id = indirect_many2one_data["region_id"]
        if brand_region_id:
            brand_region_query = f"""
                SELECT name,code 
                FROM brand_ownerentity 
                WHERE id =  {brand_region_id}
            """
            brand_region_data = self.get_results(
                brand_region_query, result_type="single"
            )
            name, code = brand_region_data
            brand_region = self.config.env[
                "ygg.corporate.region"].sudo().search(
                [("code", "=", code)], limit=1).id
            if brand_region:
                data["region_id"] = brand_region
            else:
                region_data = {
                    "name": name,
                    "code": code,
                    "db_name": self.config.db_name,
                }
                data["region_id"] = self.config.env[
                    "ygg.corporate.region"].sudo().create(
                    region_data).id
        partner_id = indirect_many2one_data["retailer_id"]
        if partner_id:
            partner_query = f"""
                SELECT id, code, name FROM company_company WHERE id = {partner_id}
            """
            partner_data = self.get_results(
                partner_query, result_type="single"
            )
            ygg_record_id, code, name = partner_data
            partner = self.config.env[
                "res.partner"].sudo().search(
                [("contact_code", "=", code)], limit=1)

            if not partner:
                partner_data = {
                    "ygg_record_id": ygg_record_id,
                    "name": name,
                    "contact_code": code,
                    "db_name": self.config.db_name,
                    "supplier_rank": 1,
                    "customer_rank": 0,
                    "corporate_region_id": brand_region
                }
                partner = self.config.env[
                    "res.partner"].sudo().create(
                    partner_data)
            else:
                partner.write(
                    {
                        "supplier_rank": 1,
                        "customer_rank": 0,
                        "corporate_region_id": brand_region
                    }
                )
            data["retailer_id"] = partner.id
        currency_id = indirect_many2one_data.get("ygg_currency_id")
        if currency_id:
            cur_code = self.get_currency_code(currency_id)
            currency_code = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", cur_code)])
                .currency_id.id
            ) if cur_code else False
            data["ygg_currency_id"] = currency_code
