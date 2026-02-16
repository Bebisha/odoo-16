from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class CreateBill(models.TransientModel):
    _name = "create.bill"
    _description = "Create Bill"

    percentage = fields.Float(digits=(16, 8))
    purchase_id = fields.Many2one('purchase.order')
    line_ids = fields.One2many('create.bill.line', 'bill_wiz_id', string="Bill Lines")
    total_billing_amt = fields.Float()
    alread_billed = fields.Float(digits=(16, 8))
    remaining_billed = fields.Float(digits=(16, 8))

    payment_type = fields.Selection(selection=[('percent', 'Percentage'), ('amount', 'Amount')], string='Payment Type',
                                    default='percent', required=True)
    amount = fields.Float(string='Amount Untaxed')

    @api.onchange('amount')
    @api.depends('amount')
    def onchange_amount(self):
        if self.amount != 0:
            amt_prcnt = (self.amount / self.purchase_id.amount_total) * 100
            self.percentage = amt_prcnt

    @api.model
    def default_get(self, fields):
        rec = super(CreateBill, self).default_get(fields)
        product_line = []
        po = self.env['purchase.order'].sudo().search([('id', '=', self._context.get('default_purchase_id'))])
        alread_billed = sum(po.bill_line_ids.filtered(lambda x: x.state != 'cancel').mapped('percent'))
        for item in po.order_line:
            product_line.append((0, 0, {
                'purchase_order_line_id': item.id,
                'name': item.name,
                'order_id': po.id,
            }))

        rec['line_ids'] = product_line
        rec['alread_billed'] = round(alread_billed, 4)
        rec['remaining_billed'] = 1 - round(alread_billed, 4)
        return rec

    @api.onchange('percentage')
    def onchange_percentage(self):
        """Recalculate billing quantities when percentage changes."""
        if self.payment_type != 'percent':
            return

        if self.percentage < 0:
            raise ValidationError(_("Percentage cannot be negative."))

        # Validate total %
        total_percent = self.percentage + (self.alread_billed or 0)
        if total_percent > 100:
            raise ValidationError(_("Total Billing Percentage exceeded"))

            # Set total billing amount
        if self.purchase_id.amount_untaxed:
            self.total_billing_amt = self.purchase_id.amount_untaxed * self.percentage

        # Recalculate line billing qty
        for rec in self.line_ids:

            # qty × percent
            bill_qty = rec.qty * self.percentage

            # Do not exceed remaining qty
            po_line = rec.purchase_order_line_id
            remaining_qty = po_line.product_qty - po_line.qty_received

            if remaining_qty < 0:
                remaining_qty = 0

            # Limit to remaining
            if bill_qty > remaining_qty:
                bill_qty = remaining_qty

            rec.billing_qty = bill_qty

    def create_bill(self):
        for rec in self.line_ids:
            rec.purchase_order_line_id.qty_received += rec.billing_qty
            if rec.purchase_order_line_id.product_qty < rec.purchase_order_line_id.qty_received:
                rec.purchase_order_line_id.qty_received = rec.purchase_order_line_id.qty_invoiced + rec.billing_qty
        print("remaining_billed",self.remaining_billed)
        if self.remaining_billed <= 0:
            raise ValidationError(_('Nothing to bill'))
        self.purchase_id.action_create_invoice()



class CreateBillLine(models.TransientModel):
    _name = "create.bill.line"
    _description = "Create Bill Line"

    bill_wiz_id = fields.Many2one('create.bill', string="inn")
    purchase_order_line_id = fields.Many2one('purchase.order.line', string="Purchase Order Line", store=True)
    order_id = fields.Many2one(comodel_name='purchase.order', string="Order Reference", store=True)
    qty = fields.Float(related='purchase_order_line_id.product_qty')
    received_qty = fields.Float(related='purchase_order_line_id.qty_invoiced' , digits=(16, 8))
    billing_qty = fields.Float(digits=(16, 8))
    unit_price = fields.Float(related='purchase_order_line_id.price_unit')
    name = fields.Char()
