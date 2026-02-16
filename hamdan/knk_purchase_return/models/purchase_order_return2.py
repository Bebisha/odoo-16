# -*- coding: utf-8 -*-
# Powered by Kanak Infosystems LLP.
# © 2020 Kanak Infosystems LLP. (<https://www.kanakinfosystems.com>).
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime


class PurchaseOrderReturn(models.Model):
    _name = 'purchase.order.return'
    _description = "Returns for purchase order"
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin', 'utm.mixin']

    @api.model
    def _get_default_team(self):
        return self.env['crm.team']._get_default_team_id()

    name = fields.Char(string='Return Order',
                       required=True,
                       copy=False,
                       readonly=True,
                       default=lambda self: _('New'))
    partner_id = fields.Many2one('res.partner', string="Vendor")
    date_of_return = fields.Datetime(string="Return Date", default=datetime.today())
    knk_purchase_order_id = fields.Many2one('purchase.order', domain="[('partner_id', '=', partner_id)]",
                                            string="Return of")
    knk_purchase_order_return_line_ids = fields.One2many(
        'purchase.order.return.line', 'knk_purchase_return_id', )
    note = fields.Text()
    user_id = fields.Many2one(
        'res.users', string='Purchase Representative',
        default=lambda self: self.env.user, )
    company_id = fields.Many2one(
        'res.company', 'Company',
        required=True, index=True, default=lambda self: self.env.company)
    state = fields.Selection([('draft', 'Draft'),
                              ('confirm', 'Return Order')], default='draft',
                             tracking=True)
    knk_picking_ids = fields.Many2many('stock.picking', 'return_purchase_order_picking_rel',
                                       'return_id', 'stock_pick_id',
                                       string='Returns',
                                       copy=False, store=True)
    outgoing_count = fields.Integer(string="Outgoing shipments",
                                    compute="_compute_picks")
    move_id = fields.Many2one('account.move', copy=False)
    bill_state = fields.Selection(related="move_id.state", string="Bill Status")

    def action_view_bill(self):
        if self.move_id:
            return {
                'name': 'Refunds',
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_id': self.move_id.id,
                'res_model': 'account.move',
            }

    def create_refund(self):
        for rec in self:
            if rec.knk_purchase_order_id.invoice_ids:
                for inv in rec.knk_purchase_order_id.invoice_ids:

                    if inv.state == 'posted':
                        debit_note_wizard = self.env['account.move.reversal'].with_context(active_ids=inv.ids,
                                                                                            active_model='account.move').create(
                            {
                                'refund_method': 'refund',
                                'reason': 'Sale return Refund',
                                'date_mode': 'entry',
                                'journal_id': inv.journal_id.id,
                            })
                        action = debit_note_wizard.reverse_moves()
                        reverse_invoice = self.env['account.move'].browse(action['res_id'])
                        for rev_inv in reverse_invoice.invoice_line_ids:
                            for line in rec.knk_purchase_order_return_line_ids:
                                if line.knk_product_id == rev_inv.product_id:
                                    rev_inv.write({
                                        'quantity': line.knk_product_qty,
                                    })
                        reverse_invoice.approve()
                        reverse_invoice.action_post()
                        # move_id.action_post()
                        rec.move_id = reverse_invoice.id
        # values = []
        # for line in self.knk_purchase_order_return_line_ids:
        #     values.append((0, 0, {
        #         'product_id': line.knk_product_id.id,
        #         'quantity': line.knk_product_qty,
        #         'price_unit': line.po_line_id.price_unit if line.po_line_id else line.knk_product_id.lst_price,
        #         'tax_ids': [(6, 0, line.po_line_id.taxes_id.ids)],
        #         'product_uom_id': line.po_line_id.product_uom.id,
        #     }))
        #
        # move_id = self.env['account.move'].create({
        #     'move_type': 'in_refund',
        #     'date': fields.Date.today(),
        #     'invoice_date': fields.Date.today(),
        #     'partner_id': self.partner_id.id,
        #     'invoice_line_ids': values
        # })
        # move_id.action_post()
        # self.move_id = move_id.id

    # Load all Button
    def load_po_lines(self):
        """ loads all po lines of qty that are received """
        if self.knk_purchase_order_id:
            batch_lines = [(5, 0, 0)]
            for line in self.knk_purchase_order_id.mapped('order_line'):
                batch_lines.append((0, 0, {"knk_product_id": line.product_template_id.product_variant_id.id,
                                           "knk_purchase_return_id": self.id,
                                           "po_line_id": line.id,
                                           "knk_qty_received": (line.qty_received - line.knk_purchase_return_qty),
                                           }))
            self.sudo().write({'knk_purchase_order_return_line_ids': batch_lines})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company = self.env.company
            branch_id = vals.get('branch_id')
            if not branch_id and (company.dunlop or company.transport):
                raise ValidationError(_('Please Add Branch'))
            if not company.head_quarters:
                if not branch_id:
                    vals['name'] = f"RMATL{self.env['ir.sequence'].next_by_code('purchase.order.return.tl') or '/'}"
                else:
                    branch = self.env['res.branch'].browse(branch_id)
                    if not branch.rma_sequence_id or not branch.rma_sequence_id.prefix:
                        raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                    vals['name'] = branch.rma_sequence_id.next_by_id(sequence_date=vals.get('date_of_return'))
            else:
                vals['name'] = f"RMAHQ{self.env['ir.sequence'].next_by_code('purchase.order.return.hq') or '/'}"
            # company = self.env.company
            # if not vals.get('branch_id') and (self.env.company.dunlop or self.env.company.transport):
            #     raise ValidationError(_('Please Add Branch'))
            # branch_code = self.env['res.branch'].browse(vals['branch_id']).code if vals.get('branch_id') else ''
            # if company.dunlop:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RMADLP{branch_code}{self.env['ir.sequence'].next_by_code('purchase.order.return.dunlop') or '/'}"
            # elif company.head_quarters:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RMAHQ{branch_code}{self.env['ir.sequence'].next_by_code('purchase.order.return.hq') or '/'}"
            # elif company.travel_tourism:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RMATL{branch_code}{self.env['ir.sequence'].next_by_code('purchase.order.return.tl') or '/'}"
            # elif company.transport:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"RMATS{branch_code}{self.env['ir.sequence'].next_by_code('purchase.order.return.ts') or '/'}"
        return super(PurchaseOrderReturn, self).create(vals_list)

    @api.depends('knk_picking_ids')
    def _compute_picks(self):
        for rec in self:
            if rec.knk_picking_ids:
                rec.outgoing_count = len(rec.knk_picking_ids.ids)
            else:
                rec.outgoing_count = 0

    @api.onchange('partner_id')
    def _reset_purchase_details(self):
        self.write({
            'user_id': False,
            'company_id': False,
            'knk_purchase_order_id': False,
            'knk_purchase_order_return_line_ids': False,
        })

    @api.onchange('knk_purchase_order_id')
    def _get_purchase_details(self):
        if self.knk_purchase_order_id:
            self.user_id = self.knk_purchase_order_id.user_id
            self.company_id = self.knk_purchase_order_id.company_id

    def button_confirm(self):
        picking_type_id = self.env['stock.picking.type'].search(
            [('code', '=', 'outgoing'),
             ('company_id', '=', self.company_id.id)], limit=1)
        if not self.knk_purchase_order_return_line_ids:
            raise ValidationError('Nothing To Return')
        for order in self.knk_purchase_order_return_line_ids:
            if order.knk_product_qty == 0.0:
                raise UserError(_("Please enter a valid Return Quantity"))
        if picking_type_id:
            res = self._prepare_picking(self, picking_type_id)
            new_picking_id = self.env['stock.picking'].create(res)
            self.knk_purchase_order_id.knk_picking_ids = [(4, new_picking_id.id, 0)]
            self.knk_picking_ids = [(4, new_picking_id.id, 0)]
            for line in self.knk_purchase_order_return_line_ids:
                move_vals = self._prepare_stock_moves(
                    self, line, picking_type_id, new_picking_id)
                for move_val in move_vals:
                    self.env['stock.move'].create(move_val)
            self.state = 'confirm'

    # def button_confirm_1(self):
    #     picking_type_id = self.env['stock.picking.type'].search(
    #         [('code', '=', 'outgoing'),
    #          ('company_id', '=', self.company_id.id)], limit=1)
    #     if picking_type_id:
    #         res = self._prepare_picking(self, picking_type_id)
    #         new_picking_id = self.env['stock.picking'].create(res)
    #         self.knk_purchase_order_id.knk_picking_ids = [(4, new_picking_id.id, 0)]
    #         self.knk_picking_ids = [(4, new_picking_id.id, 0)]
    #         for line in self.knk_purchase_order_return_line_ids:
    #             move_vals = self._prepare_stock_moves(
    #                 self, line, picking_type_id, new_picking_id)
    #             for move_val in move_vals:
    #                 self.env['stock.move'].create(move_val)._action_confirm()._action_assign()
    #             self.env.cr.commit()
    #         self.process(new_picking_id)
    #         self.state = 'confirm'
    #         try:
    #             res = new_picking_id.button_validate()
    #             if res:
    #                 if res.get('res_model') == 'stock.immediate.transfer':
    #                     wizard = self.env['stock.immediate.transfer'].browse(
    #                         res.get('res_id'))
    #                     wizard.process()
    #                     return True
    #             return res
    #         except Exception:
    #             pass
    #     return True

    def action_view_out_picking(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_picking_tree_all")
        pickings = self.mapped('knk_picking_ids')
        if len(pickings) > 1:
            action['domain'] = [('id', 'in', pickings.ids)]
        elif pickings:
            form_view = [(self.env.ref('stock.view_picking_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [
                    (state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = pickings.id
        return action

    def _prepare_picking(self, move, picking_type_id):
        partner = self.knk_purchase_order_id.partner_id
        location_id = picking_type_id.default_location_src_id.id
        location_dest_id = partner.property_stock_supplier.id
        return {
            'picking_type_id': picking_type_id.id,
            'partner_id': partner.id,
            'date': self.date_of_return,
            'location_dest_id': location_dest_id,
            'location_id': location_id,
            'company_id': self.knk_purchase_order_id.company_id.id,
            'move_type': 'direct'
        }

    def _prepare_stock_moves(self, move, line, picking_type_id, picking):
        res = []
        partner = self.knk_purchase_order_id.partner_id
        location_id = picking_type_id.default_location_src_id.id
        location_dest_id = partner.property_stock_supplier.id
        template = {
            'name': line.knk_product_id.name,
            'product_id': line.knk_product_id.id,
            'product_uom': line.knk_product_id.uom_id.id,
            'product_uom_qty': line.knk_product_qty,
            'location_id': location_id,
            'location_dest_id': location_dest_id,
            'picking_id': picking.id,
            'partner_id': partner.id,
            'state': 'draft',
            'company_id': self.knk_purchase_order_id.company_id.id,
            'picking_type_id': picking_type_id.id,
            'route_ids': picking_type_id.warehouse_id and [
                (6, 0, [
                    x.id for x in picking_type_id.warehouse_id.route_ids])] or
                         [],
            'warehouse_id': picking_type_id.warehouse_id.id,
        }
        res.append(template)
        return res

    def process(self, picking):
        # If still in draft => confirm and assign
        if picking.state == 'draft':
            picking.action_confirm()
            if picking.state != 'assigned':
                picking.action_assign()
                if picking.state != 'assigned':
                    raise UserError(
                        _("Could not reserve all requested products. Please use the \
                            'Mark as Todo\
                            ' button to handle the reservation manually."))
        for move in picking.move_ids.filtered(
                lambda m: m.state not in ['done', 'cancel']):
            for move_line in move.move_line_ids:
                move_line.qty_done = move.product_uom_qty
        picking.state = 'done'
        return True


class PurchaseOrderReturnLine(models.Model):
    _name = 'purchase.order.return.line'
    _description = "Returns lines for purchase order"

    knk_purchase_return_id = fields.Many2one('purchase.order.return')
    po_line_id = fields.Many2one('purchase.order.line')
    knk_product_id = fields.Many2one('product.product',
                                     string="Product",
                                     required="True")
    knk_product_qty = fields.Float(string="Quantity")
    knk_qty_received = fields.Float(string="Qty Received")
    reason_to_return = fields.Char(string="Reason")

    @api.onchange('knk_purchase_return_id')
    def _domain_change(self):
        domain = []
        for line in self.knk_purchase_return_id.knk_purchase_order_id.order_line:
            if line.qty_received > 0:
                domain.append(line.product_id.id)
        return {
            'domain': {
                'knk_product_id': [('id', 'in', domain)]}
        }

    @api.constrains('knk_product_qty')
    def check_quantity(self):
        for rec in self:
            lines = rec.knk_purchase_return_id. \
                knk_purchase_order_id.order_line.filtered(
                lambda x: x.product_id == rec.knk_product_id)
            for line in lines:
                if (rec.knk_product_qty > line.knk_purchase_balanced_qty):
                    raise UserError(
                        'Return quantity cannot be more than recieved Quantity')
