from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    project = fields.Char(string='Project')
    contract_number = fields.Char(string='Contract NO')
    due_amounts = fields.Float(string='due_amount', default='0')
    related_sales_order_ids = fields.One2many('purchase.order', 'related_sales_order_id', string='Related Sales Order')
    active_limit_amount = fields.Boolean(string="Active credit limit", default=False)

    @api.onchange('order_line_ids')
    def _onchange_order_line(self):
        new_lines = self.env['sale.order.line']
        new_line = self.order_line.create({
            'order_id': self._origin.id,

        })
        new_line.product_id_change()
        new_lines = new_line
        all_lines = self.order_line + new_lines

        return {
            'value': {
                'order_line': all_lines
            }
        }

    @api.onchange('partner_id')
    def check_due_amount(self):
        if self.partner_id:
            for rec in self:
                invoice = self.env['account.move'].search(
                    [('partner_id', '=', rec.partner_id.id), ('state', '=', 'posted'),
                     ('payment_state', '=', 'not_paid')])
                total_due = sum(invoice.mapped('amount_residual'))
            self.due_amounts = total_due
            if self.due_amounts > 0:
                self.active_limit_amount = True
                for dem in self:
                    if dem.partner_id.warning_amount and dem.partner_id.blocking_amount:
                        if dem.partner_id.warning_amount < dem.due_amounts:
                            print("nnn",self.due_amounts)
                            if dem.due_amounts > dem.partner_id.blocking_amount:
                                raise ValidationError(_('Customer Blocking limit exceed '))
                            warning_msg = _("Customer warning limit exceeded.....")
                            return {'warning': {
                                'title': 'Due',
                                'message': warning_msg,
                           }}



    # @api.onchange('partner_id','order_line')
    # def check_due_amount(self):
    #         for rec in self:
    #             if rec.partner_id.active_credit_limit:
    #                 invoice = self.env['account.move'].search(
    #                     [('partner_id', '=', rec.partner_id.id), ('state', '=', 'posted'),
    #                      ('move_type', '=', 'out_invoice')])
    #                 total_due = sum(invoice.mapped('amount_residual'))
    #                 self.due_amounts = total_due
    #                 total=sum(rec.order_line.mapped('price_subtotal'))
    #                 self.due_amounts += total
    #                 if self.due_amounts > 0:
    #                     self.active_limit_amount = True
    #                     if self.due_amounts > rec.partner_id.warning_amount:
    #                         if self.due_amounts > rec.partner_id.blocking_amount:
    #                           raise ValidationError(_('Customer Blocking limit exceed '))
    #                         warning_msg = _("Customer warning limit exceeded.....")
    #                         return {'warning': {
    #                             'title': 'Due',
    #                             'message': warning_msg,
    #                         }}






class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.model
    def create(self, vals_list):
        # vals_list_newproduct = []
        # for values in vals_list:
        existing_product_soline = self.search(
            [('order_id', '=', vals_list.get('order_id')),
             ('product_id', '=', vals_list.get('product_id'))
             ], limit=1)
        if existing_product_soline:
            existing_product_soline.product_uom_qty += vals_list.get('product_uom_qty')
            return existing_product_soline

        else:
            return super(SaleOrderLine, self).create(vals_list)
