from odoo import models, fields, api


class KGPurchaseHistoryWizard(models.TransientModel):
    _name = 'product.purchase.order.history'
    _rec_name = 'product_id'

    product_purchase_history = fields.One2many('product.purchase.history.line',
                                               'order_line_id',
                                               string='Product Purchase Price History',
                                               help="shows the product purchase history of the Vendor")
    product_id = fields.Many2one('product.product', string="Product:")


class KGPurchaseLineHistoryWizard(models.TransientModel):
    _name = 'product.purchase.history.line'
    _rec_name = 'purchase_order_id'

    @api.depends('purchase_order_id')
    def _compute_purchase_line(self):
        for data in self:
            rec = self.env['purchase.order.line'].search([('order_id.origin', '=', data.purchase_order_id.name),
                                                          ('product_id', '=', data.purchase_order_id.product_id.id)],
                                                         limit=1)
            data.purchase_id = rec.order_id.id

    order_line_id = fields.Many2one('product.purchase.order.history')
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase order")
    partner_id = fields.Many2one('res.partner', 'Vendor')
    vendor_po_number_history = fields.Char(string='Vendor PO No')
    invoice_date_history = fields.Date(string='Invoice Date')
    purchase_id = fields.Many2one('purchase.order', compute=_compute_purchase_line, string='Purchase Order')
    history_qty = fields.Float(string='Quantity')
    history_price = fields.Float(string='Unit Price')
    history_total = fields.Float(string='Total')
