

from odoo import models, fields, api


class ProductSaleHistoryWizard(models.TransientModel):
    _name = 'product.sale.order.history'
    _rec_name = 'product_id'

    product_sale_history = fields.One2many('product.sale.history.line',
                                           'order_line_id',
                                           string='Product Sale Price History',
                                           help="shows the product sale history of the customer")
    product_id = fields.Many2one('product.product', string="Product:")


class SalesPriceHistory(models.TransientModel):
    _name = 'product.sale.history.line'
    _rec_name = 'po_order_id'

    # @api.depends('sale_order_id')
    # def _compute_purchase_line(self):
    #     for data in self:
    #         rec =  self.env['purchase.order.line'].search([('order_id.origin','=', data.sale_order_id.name),('product_id','=', data.order_line_id.product_id.id)],limit=1)
    #         data.purchase_id = rec.order_id.id

    order_line_id = fields.Many2one('product.sale.order.history')
    partner_id = fields.Many2one('res.partner','Customer')
    customer_po_number_history = fields.Char(string='Customer PO No')
    invoice_date_history = fields.Date(string='Invoice Date')
    po_order_id = fields.Many2one('purchase.order', string="Purchase order")
    # purchase_line_id = fields.Many2one('purchase.order',compute=_compute_purchase_line, string='Purchase Order')
    # purchase_id = fields.Many2one('purchase.order',compute=_compute_purchase_line, string='Purchase Order')
    history_qty = fields.Float(string='Quantity')
    history_price = fields.Float(string='Unit Price')
    history_total = fields.Float(string='Total')

