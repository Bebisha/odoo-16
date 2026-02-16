from odoo import models, _, fields
from odoo.exceptions import UserError
from datetime import datetime
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class StockPicking(models.Model):
    _name = 'stock.picking'
    _inherit = ['stock.picking', 'approval.mixin']

    invoice_count = fields.Integer(string='Invoices', compute='_compute_invoice_count')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        for picking in self:
            if picking.picking_type_id.code == 'outgoing':
                for move_line in picking.move_ids:
                    if move_line.quantity_done > move_line.product_uom_qty:
                        raise UserError(
                            "Delivered quantity cannot exceed the ordered quantity for product %s." % move_line.product_id.display_name)
            if picking.picking_type_id.code == 'incoming':
                for move_line in picking.move_ids:
                    if move_line.purchase_line_id.qty_received > move_line.purchase_line_id.product_qty:
                        raise UserError(
                            "Delivered quantity cannot exceed the ordered quantity for product %s." % move_line.product_id.display_name)
        self = self.sudo()
        for rec in self:
            if rec.company_id.dunlop:
                if rec.is_done == False:
                    raise UserError(_("Please get the Stock Transfer Request Approved before Confirmation"))
        return res

    def _compute_invoice_count(self):
        """This compute function used to count the number of invoice for the picking"""
        for picking_id in self:
            move_ids = picking_id.env['account.move'].search([('picking_ids', 'in', picking_id.id)])
            if move_ids:
                self.invoice_count = len(move_ids)
            else:
                self.invoice_count = 0

    def action_view_invoices(self):
        """This is the function of the smart button which redirect to the
                invoice related to the current picking"""
        return {
            'name': 'Invoices',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('picking_ids', 'in', self.id)],
            'context': {'create': False},
            'target': 'current'
        }

    def create_single_invoice(self):
        """Create single invoice for multiple delivery orders"""
        partners = self.mapped('partner_id')
        name_orders = [pick.name for pick in self]
        journal_id = self.env['account.journal'].search([('type', '=', 'sale')], limit=1)
        if not journal_id:
            raise UserError(
                _('There is no sales journal found.Please create a sales journal.'))
        if len(partners) > 1:
            raise UserError(
                _('Please select Delivery Order whose partners are same to create Single Invoice.'))
        if self.filtered(lambda p: p.picking_type_id.code != 'outgoing'):
            raise UserError(
                _('Please select Delivery Order.'))
        if self.filtered(lambda p: p.state != 'done'):
            raise UserError(
                _('Please select Delivery Order which are completed.'))
        invoice_lines = []
        for line in self.mapped('move_ids_without_package'):

            if line.sale_line_id:
                invoice_lines.append((0, 0, line.sale_line_id._prepare_invoice_line(sequence=0)))
            else:
                account_id = line.product_id.property_account_income_id or line.product_id.categ_id.property_account_income_categ_id
                invoice_lines.append(((0, 0, {
                    'name': line.name,
                    'display_name': line.picking_id.name,
                    'account_id': account_id.id,
                    'price_unit': line.product_id.lst_price,
                    'quantity': line.product_qty,
                    'product_uom_id': line.product_uom.id,
                    'product_id': line.product_id.id or False,
                    'tax_ids': [(6, 0, line.product_id.taxes_id.ids)],
                })))
        invoice = {
            'name': '/',
            # 'invoice_origin': ','.join(map(str, name_orders)),
            'invoice_date': datetime.now().date(),
            'move_type': 'out_invoice',
            'state': 'draft',
            'partner_id': partners[0].id,
            'invoice_line_ids': invoice_lines,
            'journal_id': journal_id.id,
            'company_id': self[0].company_id.id,
            'user_id': self[0].activity_user_id and self.activity_user_id.id,
            'picking_ids': [(6, 0, self.ids)]
        }
        self.env['account.move'].create(invoice)
        title = _("Created Invoice Successfully!")
        message = _("Invoice for the Deliveries are created !")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': title,
                'message': message,
                'sticky': False,
            }
        }
