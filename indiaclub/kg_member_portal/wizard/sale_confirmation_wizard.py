from odoo import models, fields, api


class SaleOrderConfirmationWizard(models.TransientModel):
    _name = 'sale.order.confirmation.wizard'

    message = fields.Text(string='Message')

    def confirm_sale_order(self):
        sale_order = self.env['sale.order'].browse(self._context.get('active_id'))
        sale_order.state = 'sale'
        sale_order.action_confirm()
        sale_order.message_post(body="Quotation is manually confirmed")
        return {'type': 'ir.actions.act_window_close'}

    def cancel_sale_order(self):
        return {'type': 'ir.actions.act_window_close'}



"""You renewal is in Processing stage Kindly check with admin."""
