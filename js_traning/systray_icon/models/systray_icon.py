from odoo import api, models,fields
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES

class PurchaseOrder(models.Model):
    _inherit = "purchase.order"
    _inherit = ['approval.mixin']

    approvals = fields.Json('Approval Flow')
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model
    def create_purchase_orders(self):
        purchase_orders = self.env['purchase.order'].search([])
        purchase_order=[]
        for pur in purchase_orders:
            purchase_order.append({
                'id': pur.id,
                'name': pur.name,
                'state': pur.state,
                'amount_total': pur.amount_total,
                'user_id': pur.user_id.name,
                'partner_id': pur.partner_id.name,
                # 'birthday': pur.status,
                # 'job_id': purch_order.
            })
        print("hhhhhhh",purchase_order)
        return purchase_order


# models.py

class KGSaleOrder(models.Model):
    _inherit = "sale.order"
    _inherit = ['approval.mixin']

    @api.model
    def create_sale_orders(self):
        sale_order = self.env['sale.order'].search([])

        return sale_order
