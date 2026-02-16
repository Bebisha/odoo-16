from odoo import models, fields, api
from odoo.tools.translate import _


class PropertyContAccountWiz(models.TransientModel):
    _name = 'property.cont.account.wiz'
    _description = 'Property Revenue'

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)

    def revenue_release(self):
        date_from = self.date_from
        date_to = self.date_to
        account_pool = self.env['property.cont.account']
        contract_ids = []
        contract_obj = self.env['property.contract'].search([('state', '=', 'draft')])
        for c in contract_ids:
            contract_ids.append(c.id)
        account_recs = account_pool.search([('date', '>=', date_from), ('date', '<=', date_to), ('move_id', '=', False),
                                            ('cont_id', 'in', contract_ids)])
        for revenue in account_recs:
            revenue.revenue_move()
