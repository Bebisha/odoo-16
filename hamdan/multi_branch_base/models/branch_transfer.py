# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class BranchTransfer(models.Model):
    _name = 'branch.transfer'
    _description = 'Branch Transfer'
    _rec_name = 'name'
    _order = 'name desc'
    _inherit = ['mail.activity.mixin', 'mail.thread']

    # def default_branch(self):
    #     # for order in self:
    #     so_company = self.env.company
    #     branch_ids = self.env.user.branch_ids
    #     branch = branch_ids.filtered(
    #         lambda branch: branch.company_id == so_company)
    #     if branch:
    #         branch_id = branch.ids[0]
    #     else:
    #         branch_id = False
    #     return branch_id

    def _get_branch_domain(self):
        """methode to get branch domain"""
        return [('id', 'in', self.env.user.branch_ids.filtered(lambda b: b.company_id == self.env.company).ids)]

    def _get_all_branch_domain(self):
        self = self.sudo()
        company = self.env.company
        return [('id', 'in', self.env['res.branch'].sudo().search([('company_id', '=', company.id)]).ids)]

    date = fields.Date(string='Date', default=fields.Date.today())
    name = fields.Char(string='Sequence', copy=False)
    partner_id = fields.Many2one('res.partner', string='Customer')
    branch_from_id = fields.Many2one('res.branch', string='Branch From',
                                     required=True, readonly=False, domain=_get_branch_domain)
    branch_to_id = fields.Many2one('res.branch', string='Branch To', domain=_get_all_branch_domain,
                                   required=True)
    user_id = fields.Many2one('res.users', string='User', default=lambda self: self.env.user, required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    branch_picking_line_ids = fields.One2many('branch.picking.line', 'branch_transfer_id', string='Operations')
    picking_type_id = fields.Many2one('stock.picking.type', string='Operation Type')
    picking_ids = fields.One2many('stock.picking', 'branch_transfer_id', string='Transfer')
    notes = fields.Html(string="Description")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    mail_sent = fields.Boolean(string='Mail sent', default=False)
    total_qty = fields.Integer(compute='compute_total_qty', string="Total Qty")
    transfer_count = fields.Integer(compute='compute_count', string="Count")
    material_id = fields.Many2one('material.purchase.requisition', string="Requisition")
    responsible_person = fields.Many2one('res.users', string="Responsible Person", required="1",
                                         domain="[('company_id', '=', company_id)]")

    product_ids = fields.Many2many('product.product', compute="compute_stock_products")

    @api.depends('branch_picking_line_ids', 'branch_picking_line_ids.qty')
    def compute_total_qty(self):
        for rec in self:
            total_qty = sum(rec.branch_picking_line_ids.mapped('qty'))
            rec.total_qty = total_qty

    @api.depends('branch_from_id')
    def compute_stock_products(self):
        quant = self.env['stock.quant'].search(
            [('location_id', '=', self.branch_from_id.location_id.id), ('quantity', '>', 0)])
        products = quant.mapped('product_id').ids
        self.product_ids = [(6, 0, products)]

    @api.onchange('branch_from_id', 'branch_to_id')
    def onchange_branch_location(self):
        if (self.branch_from_id and self.branch_to_id) and (self.branch_from_id.id == self.branch_to_id.id):
            raise UserError(_("Branch Transfer cannot be same location !"))

    @api.onchange('company_id')
    def onchange_company_id(self):
        picking_type = self.company_id.branch_operation_type_id.id
        if picking_type:
            self.picking_type_id = int(picking_type)

    def action_create_picking(self):
        self = self.sudo()
        transit_loc = self.company_id.branch_transit_location_id
        if not transit_loc:
            raise UserError(_("Missing branch transit location !"))
        if not self.picking_type_id:
            raise UserError(_("Missing operation type for branch transfer !"))
        unavailable_products = []
        stock_quan_obj = self.env['stock.quant'].sudo()
        for product in self.branch_picking_line_ids:
            available_qty = stock_quan_obj.search(
                [('company_id', '=', self.company_id.id), ('location_id', '=', self.branch_from_id.location_id.id),
                 ('product_id', '=', product.product_id.id), ('lot_id', '=', product.lot_id.id)])
            if available_qty.available_quantity <= 0:
                unavailable_products.append((product.product_id.name, "-", product.lot_id.name))

        if unavailable_products:
            product_list_str = ", ".join(["{} ({})".format(prod, lot) for prod, sep, lot in unavailable_products])
            raise ValidationError(
                _("The requested transfer cannot be completed due to insufficient quantity. Please consider restocking or reallocating stock for the following products: {}".format(
                    product_list_str)))

        out_lines = []
        in_lines = []
        out_lines_lot = []
        in_lines_lot = []
        for line in self.branch_picking_line_ids:
            out_lines_lot.append((0, 0, {
                'product_id': line.product_id.id,
                'product_uom_id': line.product_id.uom_id.id,
                'qty_done': line.qty,
                'lot_name': line.lot_id.name,
                'lot_id': line.lot_id.id,
                'location_id': self.branch_from_id.location_id.id,
                'location_dest_id': int(transit_loc),
            }))
            in_lines_lot.append((0, 0, {
                'product_id': line.product_id.id,
                'product_uom_id': line.product_id.uom_id.id,
                'qty_done': line.qty,
                'lot_name': line.lot_id.name,
                'lot_id': line.lot_id.id,
                'location_id': int(transit_loc),
                'location_dest_id': self.branch_to_id.location_id.id,
            }))
            out_lines.append((0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom': line.product_id.uom_id.id,
                'product_uom_qty': line.qty,
                'quantity_done': line.qty,
                'location_id': self.branch_from_id.location_id.id,
                'location_dest_id': int(transit_loc),

            }))
            in_lines.append((0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom': line.product_id.uom_id.id,
                'product_uom_qty': line.qty,
                'quantity_done': line.qty,
                'location_id': int(transit_loc),
                'location_dest_id': self.branch_to_id.location_id.id,
            }))

        out_picking = self.env['stock.picking'].sudo().create({
            'picking_type_id': self.picking_type_id.id,
            'location_id': self.branch_from_id.location_id.id,
            'location_dest_id': int(transit_loc),
            'origin': self.name,
            'branch_id': self.branch_from_id.id,
            'immediate_transfer': False,
            'company_id': self.company_id.id,
            'branch_transfer_id': self.id,
            # 'move_ids': out_lines,
            'move_line_ids': out_lines_lot
        })
        for ml in out_picking.move_line_ids:
            ml.move_id.product_uom_qty = ml.qty_done

        out_picking.action_confirm()
        out_picking.button_validate()

        in_picking = self.env['stock.picking'].sudo().create({
            'picking_type_id': self.picking_type_id.id,
            'location_id': int(transit_loc),
            'location_dest_id': self.branch_to_id.location_id.id,
            'origin': self.name,
            'branch_id': self.branch_to_id.id,
            'immediate_transfer': False,
            'company_id': self.env.company.id,
            'branch_transfer_id': self.id,
            # 'move_ids': in_lines,
            'move_line_ids': in_lines_lot

        })
        for ml in in_picking.move_line_ids:
            ml.move_id.product_uom_qty = ml.qty_done
        in_picking.action_confirm()
        # in_picking.button_validate()
        self.write({
            'picking_ids': [(4, in_picking.id)],
        })
        self.write({
            'picking_ids': [(4, out_picking.id)],
        })
        self.write({"state": "in_progress"})
        mail_template = self.env.ref('multi_branch_base.email_template_branch_transfer')
        mail_template.send_mail(self.id, force_send=True)

    # @api.depends('company_id')
    # def _compute_branch(self):
    #     for order in self:
    #         company = self.env.company
    #         so_company = order.company_id if order.company_id else self.env.company
    #         branch_ids = self.env.user.branch_ids
    #         branch = branch_ids.filtered(
    #             lambda branch: branch.company_id == so_company)
    #         if branch:
    #             order.branch_from_id = branch.ids[0]
    #         else:
    #             order.branch_from_id = False

    def action_acknowledgement(self):
        """ Function for send acknowledgement mail"""
        mail_template = self.env.ref('multi_branch_base.picking_email_acknowledgment')
        if mail_template:
            mail_template.with_context(is_reminder=True).send_mail(
                self.id,
                force_send=True,
                raise_exception=False,
            )
        self.mail_sent = True

    def action_transfer(self):
        """ Redirect action for show Transfer"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Branch Transfer',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', self.picking_ids.ids)],
            # 'res_id': self.picking_id.id,

        }

    def compute_count(self):
        for record in self:
            record.transfer_count = self.env['stock.picking'].search_count(
                [('id', 'in', self.picking_ids.ids)])

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            company = self.env.company
            branch_id = vals.get('branch_from_id')
            if not branch_id and (company.dunlop or company.transport):
                raise ValidationError(_('Please Add Branch'))
            if not company.head_quarters:
                if not branch_id:
                    vals['name'] = f"BTTL{self.env['ir.sequence'].next_by_code('branch.transfer.sequence.tl') or '/'}"
                else:
                    branch = self.env['res.branch'].browse(branch_id)
                    if not branch.bt_sequence_id or not branch.bt_sequence_id.prefix:
                        raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                    vals['name'] = branch.bt_sequence_id.next_by_id(sequence_date=vals.get('date'))
            else:
                vals['name'] = f"BTHQ{self.env['ir.sequence'].next_by_code('branch.transfer.sequence.hq') or '/'}"
            # company = self.env.company
            # branch_code = self.env['res.branch'].browse(vals['branch_from_id']).code if vals.get('branch_from_id') else ''
            # if company.dunlop:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"BTDLP{branch_code}{self.env['ir.sequence'].next_by_code('branch.transfer.sequence.dunlop') or '/'}"
            # elif company.head_quarters:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"BTHQ{branch_code}{self.env['ir.sequence'].next_by_code('branch.transfer.sequence.hq') or '/'}"
            # elif company.travel_tourism:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"BTTL{branch_code}{self.env['ir.sequence'].next_by_code('branch.transfer.sequence.tl') or '/'}"
            # elif company.transport:
            #     if vals.get('name', 'New') == 'New':
            #         vals['name'] = f"BTTS{branch_code}{self.env['ir.sequence'].next_by_code('branch.transfer.sequence.ts') or '/'}"
            # vals['name'] = self.env['ir.sequence'].next_by_code('branch.transfer.sequence')
        return super(BranchTransfer, self).create(vals_list)

    def action_cancel(self):
        if self.picking_ids:
            for rec in self.picking_ids:
                if rec.state == 'cancel':
                    self.state = 'cancel'
                else:
                    raise ValidationError('Need to Cancel the Created Transfer First.')


class BranchPickingLine(models.Model):
    _name = 'branch.picking.line'

    @api.depends('product_id')
    def _compute_available_lots_of_product(self):
        for rec in self:
            if rec.product_id and rec.branch_transfer_id.branch_from_id:
                quants = self.env['stock.quant'].sudo().search([
                    ('product_id', '=', rec.product_id.id),
                    ('location_id', '=', rec.branch_transfer_id.branch_from_id.location_id.id),
                    ('company_id', '=', rec.branch_transfer_id.company_id.id),
                ])
                # lots = [quant.lot_id.id for quant in quants if quant.available_quantity > 0]
                # rec.available_lot_ids = lots
                rec.available_lot_ids = quants.mapped('lot_id')
            else:
                rec.available_lot_ids = False

    branch_transfer_id = fields.Many2one('branch.transfer', string="Branch")
    branch_from_id = fields.Many2one('res.branch', string='Branch From', readonly=True)
    product_ids = fields.Many2many('product.product', string='Products')
    product_id = fields.Many2one('product.product', string='Product', domain="[('id', 'in', product_ids)]")
    name = fields.Char(string='Description')
    qty = fields.Float(string="Unit", default='1.0')
    available_lot_ids = fields.Many2many('stock.lot', compute='_compute_available_lots_of_product')
    lot_id = fields.Many2one('stock.lot', string='Lot', domain="[('id', 'in', available_lot_ids)]")
    product_tracking = fields.Selection(related='product_id.tracking')

    def action_product_forecast_report(self):
        self.ensure_one()
        action = self.product_id.action_product_forecast_report()
        action['context'] = {
            'active_id': self.product_id.id,
            'active_model': 'product.product',
            'move_to_match_ids': self.ids,
        }
        warehouse = self.branch_transfer_id.picking_type_id.warehouse_id

        if warehouse:
            action['context']['warehouse'] = warehouse.id
        return action


class ProductionLot(models.Model):
    _inherit = "stock.lot"

    def name_get(self):
        result = []
        for record in self:
            try:
                if self.env.context.get('branch_transfer_only'):
                    branch_location = self.env['res.branch'].browse(self.env.context.get('branch_from_id')).location_id
                    quants = branch_location.quant_ids.filtered(lambda x: x.quantity)
                    prod_quants = quants.filtered(lambda x: x.product_id.id == int(self.env.context.get('product_id')))
                    quantity = sum(prod_quants.mapped('inventory_quantity_auto_apply'))
                    result.append((record.id, '%s (%s)' % (record.name, int(quantity))))
                else:
                    result.append((record.id, '%s (%s)' % (record.name, int(record.product_qty))))
                    return super().name_get()
            except:
                pass
        return result
