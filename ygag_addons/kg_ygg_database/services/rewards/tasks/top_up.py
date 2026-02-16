from ..constants import CURRENCY_QUERY, TYPE
from ...core.tasks import TaskBase

# Global variables to avoid re-evaluations db queries
currencies = {}


class CorporateAccountTopUp(TaskBase):
    TABLE_NAME = "corporates_corporateaccounttopup"  # NOQA
    AUTO_SYNC_DATE_FILTER_FIELDS = [
        "corporates_corporateaccounttopup.modified_on"  # NOQA
    ]
    SQL_QUERY = """
        SELECT %(selections)s FROM %(table)s 
        INNER JOIN corporates_corporate as corporate
        ON %(table)s.corporate_id = corporate.id WHERE
        %(table)s.status='paid'
    """

    @property
    def selection(self):
        select = super().selection
        select.extend(["corporate.code"])
        return select

    @property
    def mapping(self):
        maps = super().mapping
        maps.extend(["contact_code"])
        return maps

    def get_currency_code(self, currency_id):
        query = CURRENCY_QUERY % currency_id
        _, code = self.get_results(query, TYPE)
        return code

    def update_indirect_many2one_data(self, data, indirect_data):
        global currencies
        currency_id = indirect_data.get("currency_id")
        if currency_id not in currencies:
            cur_code = self.get_currency_code(currency_id)
            currencies[currency_id] = (
                self.config.env["ygg.currency"]
                .sudo()
                .search([("iso_code", "=", cur_code)])
                .currency_id.id
            ) if cur_code else False

        data["currency_id"] = currencies[currency_id]
        data["corporate_id"] = (
            self.config.env["res.partner"].sudo()
            .search([("contact_code", "=", data.pop("contact_code"))])
        ).id
