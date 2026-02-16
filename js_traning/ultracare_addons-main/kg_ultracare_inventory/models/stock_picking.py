from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import date


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    do_grn_description = fields.Text(string="Do/GRN Description")
    payment_term_id = fields.Many2one('account.payment.term')
    description = fields.Selection([('description', 'Description'),
                                    ('alternate_des', 'Alternate Description'),
                                    ('invoice_des', 'Invoice Description')],
                                   string="Description", default='description')
    is_backorder = fields.Boolean(string="Is BackOrder", default=False, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        """Override Picking creation"""
        scheduled_dates = []
        for vals in vals_list:
            defaults = self.default_get(['name', 'picking_type_id'])
            picking_type = self.env['stock.picking.type'].browse(
                vals.get('picking_type_id', defaults.get('picking_type_id')))
            if vals.get('name', '/') == '/' and defaults.get('name', '/') == '/' and vals.get('picking_type_id',
                                                                                              defaults.get(
                                                                                                  'picking_type_id')):

                if picking_type.sequence_id and not vals.get('backorder_id'):
                    vals['name'] = picking_type.sequence_id.next_by_id()
            if vals.get('backorder_id'):
                picking_backorder_id = self.env['stock.picking'].search([('id', '=', vals.get('backorder_id'))])
                vals['name'] = str(picking_backorder_id.name) + '-B'

            scheduled_dates.append(vals.pop('scheduled_date', False))

        pickings = super().create(vals_list)

        for picking, scheduled_date in zip(pickings, scheduled_dates):
            if scheduled_date:
                picking.with_context(mail_notrack=True).write({'scheduled_date': scheduled_date})
        pickings._autoconfirm_picking()

        for picking, vals in zip(pickings, vals_list):
            # set partner as follower
            if vals.get('partner_id'):
                if picking.location_id.usage == 'supplier' or picking.location_dest_id.usage == 'customer':
                    picking.message_subscribe([vals.get('partner_id')])
            if vals.get('picking_type_id'):
                for move in picking.move_ids:
                    if not move.description_picking:
                        move.description_picking = move.product_id.with_context(lang=move._get_lang())._get_description(
                            move.picking_id.picking_type_id)

        return pickings

    def kg_create_invoice(self):
        res = super(StockPicking, self).kg_create_invoice()
        invoice_id = self.env['account.move'].sudo().search([('picking_id', '=', self.id)])
        invoice_id.do_grn_description = self.do_grn_description
        invoice_id.description = self.description
        return res

    @api.onchange('scheduled_date')
    def _check_scheduled_date(self):
        for rec in self:
            if rec.scheduled_date:
                if rec.scheduled_date.date() > date.today():
                    raise ValidationError(_('Scheduled Date must be less than or equal to Today Date'))

    @api.model
    def get_users_from_group(self, group_name):
        group = self.env.ref('%s' % group_name)
        users = group.users
        return users

    def button_validate(self):
        if self.backorder_id and not self.is_backorder:
            picking_type = self.env['stock.picking.type'].search([('id', '=', self.picking_type_id.id)])
            if picking_type.sequence_id:
                self.name = picking_type.sequence_id.next_by_id()
                self.is_backorder = True

        if self.purchase_id:
            self.purchase_id.receipt_no = self.id
        users = self.get_users_from_group('stock.group_stock_user')
        delivery = self.env['stock.picking.type'].search(
            [('code', '=', 'outgoing'), ('sequence_code', '=', 'OUT'), ('company_id', '=', self.env.company.id)])

        if self.picking_type_id == delivery.id:
            if self.env.user.has_group('stock.group_stock_user') and not self.env.user.has_group(
                    'stock.group_stock_manager'):
                raise UserError(
                    'You do not have permission to validate the delivery order. Please contact your manager.')
            else:
                return super(StockPicking, self).button_validate()
        else:
            return super(StockPicking, self).button_validate()

    def action_validate_picking(self):
        for i in self._context.get('active_ids'):
            pick = self.env['stock.picking'].browse(i)
            if pick.state == 'assigned':
                a = pick.button_validate()
                if not a == True:
                    raise UserError('Please update done qty manually for validating DO')


class StockReturnPicking(models.TransientModel):
    _inherit = 'stock.return.picking'

    def create_returns(self):
        res = super(StockReturnPicking, self).create_returns()
        if self.picking_id.purchase_id.id:
            active_picking_id = self.env['stock.picking'].search([('id', '=', res['res_id'])])
            active_picking_id.name = self.env['ir.sequence'].next_by_code('purchase.returns.sequence')
        return res
