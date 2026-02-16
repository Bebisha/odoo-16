from ...core.tasks import TaskBase


class Currency(TaskBase):
    TABLE_NAME = "currencies_currency"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["currencies_currency.modified_on"]


class Country(TaskBase):
    TABLE_NAME = "countries_country"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["countries_country.modified_on"]


class CorporateRegion(TaskBase):
    TABLE_NAME = "corporates_corporateregion" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporateregion.modified_on"] # NOQA


class Exchangerate(TaskBase):
    TABLE_NAME = "currencies_exchangerate"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["currencies_exchangerate.modified_on"]

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        from_currency_id = indirect_many2one_data["from_cur_id"]
        if from_currency_id:
            from_currency_query = f"""
                SELECT id, iso_code
                FROM currencies_currency
                WHERE id = {from_currency_id}
            """
            from_currency_data = self.get_results(
                from_currency_query, result_type="single"
            )
            _, code = from_currency_data
            data["from_cur_id"] = self.config.env[
                "ygg.currency"].sudo().search(
                [("iso_code", "=", code.upper())]).currency_id.id

        to_currency_id = indirect_many2one_data["to_cur_id"]
        if to_currency_id:
            to_currency_query = f"""
                SELECT id, iso_code
                FROM currencies_currency
                WHERE id = {to_currency_id}
            """
            to_currency_data = self.get_results(
                to_currency_query, result_type="single"
            )
            id, code = to_currency_data
            data["from_cur_id"] = self.config.env[
                "ygg.currency"].sudo().search(
                [("iso_code", "=", code.upper())]).currency_id.id


class CorporateCategory(TaskBase):
    TABLE_NAME = "corporates_corporatecategory" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporatecategory.modified_on"] # NOQA


class CorporateBusinessLevelCategory(TaskBase):
    TABLE_NAME = "corporates_corporatebusinesslevelcategory" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "corporates_corporatebusinesslevelcategory.modified_on" # NOQA
    ]


class CorporateBusinessLevelSubcategory(TaskBase):
    TABLE_NAME = "corporates_corporatebusinesslevelsubcategory" # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "corporates_corporatebusinesslevelsubcategory.modified_on" # NOQA
    ]

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        subcategory_id = indirect_many2one_data["business_level_categ_id"]
        if subcategory_id:
            subcategory_query = f"""
                SELECT id,name
                FROM corporates_corporatebusinesslevelcategory
                WHERE id = {subcategory_id}
            """
            subcategory_data = self.get_results(
                subcategory_query, result_type="single"
            )
            _, name = subcategory_data
            data["business_level_categ_id"] = self.config.env[
                "ygg.business.level.category"].sudo().search(
                [("name", "=", name)], limit=1).id


class Corporate(TaskBase):
    TABLE_NAME = "corporates_corporate"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["corporates_corporate.modified_on"]

    def update_indirect_many2one_data(self, data, indirect_many2one_data):
        corporate_region_id = indirect_many2one_data["corporate_region_id"]
        if corporate_region_id:
            company_region_query = f"""
                SELECT name,code
                FROM corporates_corporateregion
                WHERE id = {corporate_region_id}
            """
            corporate_region_data = self.get_results(
                company_region_query, result_type="single"
            )
            name, code = corporate_region_data
            corporate_region = self.config.env[
                "ygg.corporate.region"].sudo().search(
                [("code", "=", code)], limit=1).id
            if corporate_region:
                data["corporate_region_id"] = corporate_region
            else:
                region_data = {
                    "name": name,
                    "code": code,
                    "db_name": self.config.db_name,
                }
                data["corporate_region_id"] = self.config.env[
                    "ygg.corporate.region"].sudo().create(
                    region_data).id

        category_id = indirect_many2one_data["corporate_categ_id"]
        if category_id:
            category_query = f"""
                SELECT id,name
                FROM corporates_corporatecategory
                WHERE id = {category_id}
            """
            category_data = self.get_results(
                category_query, result_type="single"
            )
            _, name = category_data
            data["corporate_categ_id"] = self.config.env[
                "ygg.corporate.category"].sudo().search(
                [("name", "=", name)], limit=1).id

        currency_id = indirect_many2one_data["base_currency_id"]
        if currency_id:
            currency_query = f"""
                        SELECT id, iso_code
                        FROM currencies_currency
                        WHERE id = {currency_id}
                    """
            currency_data = self.get_results(
                currency_query, result_type="single"
            )
            _, code = currency_data
            data["currency_id"] = self.config.env[
                "ygg.currency"].sudo().search(
                [("iso_code", "=", code.upper())]).currency_id.id


class StoresBrand(TaskBase):
    TABLE_NAME = "stores_brand"
    AUTO_SYNC_DATE_FILTER_FIELDS = ["stores_brand.modified_on"]
