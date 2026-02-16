# -*- coding: utf-8 -*-

from odoo.exceptions import UserError, ValidationError
from odoo import models, fields, api, _
from datetime import datetime, timedelta, date


class StockHoldInherited(models.Model):
    _name = 'stock.holding'
    _inherit = 'mail.thread'
    _description = "Stock Holding"

    @api.model
    def _default_picking_type(self):
        type_obj = self.env['stock.picking.type']
        company_id = self.env.context.get('company_id') or self.env.company.id
        types = type_obj.search([('code', '=', 'internal'), ('company_id', '=', company_id)], order='id asc', limit=1)
        if not types:
            types = False
        return types

    name = fields.Char(default="New")
    partner_id = fields.Many2one('res.partner', "Customer", tracking=True)
    date = fields.Date("Date", required=True, default=lambda self: fields.Date.context_today(self), tracking=True)
    user_id = fields.Many2one('res.users', "Requested by", default=lambda self: self.env.user, required=True,
                              tracking=True)
    location_id = fields.Many2one('stock.location', "Source Location", required=True, tracking=True,
                                  domain=[('usage', '=', 'internal')])
    location_dest_id = fields.Many2one('stock.location', "Destination Location", domain=[('usage', '=', 'internal')])
    state = fields.Selection(
        [('draft', 'Draft'), ('wait', 'Waiting'), ('hold', 'On Hold'), ('cancelled', 'Cancelled'),
         ('returned', 'returned')],
        string='State', default='draft', tracking=True)
    stock_holding_line_ids = fields.One2many('stock.holding.lines', 'stock_hold_id', "Products")
    stock_hold_count = fields.Float("Days Count")
    company_id = fields.Many2one('res.company', "Company", default=lambda self: self.env.company,
                                 required=True)
    picking_count = fields.Integer("Transfer", compute="compute_picking_count")
    picking_type_id = fields.Many2one('stock.picking.type', 'Operation Type', required=True,
                                      default=lambda self: self._default_picking_type())

    def compute_picking_count(self):
        for rec in self:
            rec.picking_count = len(self.env['stock.picking'].search(
                [('stock_hold_id', '=', self.id), ('company_id', '=', self.company_id.id)]))

    def action_confirm(self):
        for rec in self:
            count_days = self.env['ir.config_parameter'].sudo().get_param('kg_dunlop.stock_hold_limit', False)
            if not count_days:
                raise UserError(_("Please set the Stock Hold limit inside configuration"))
            rec.stock_hold_count = count_days
            rec.action_hold_stock()

    @api.onchange('location_id')
    def onchange_location_id(self):
        domain = []
        if self.location_id:
            location = self.env['stock.location'].search([('id', 'child_of', [self.location_id.id])])
            for i in location:
                if i.is_hold_location:
                    domain.append(i.id)
        return {
            'domain': {
                'location_dest_id': [('id', 'in', domain)]
            }
        }

    def action_hold_stock(self):
        for rec in self:
            picking_line = []
            for line in self.stock_holding_line_ids:
                picking_line.append((0, 0, {
                    'product_id': line.product_id.id,
                    'product_uom_id': line.product_id.uom_id.id,
                    'qty_done': line.hold_qty,
                    'lot_name': line.lot_id.name,
                    'lot_id': line.lot_id.id,
                    'location_id': rec.location_id.id,
                    'location_dest_id': rec.location_dest_id.id,
                }))
            picking = self.env['stock.picking'].sudo().create({
                'location_id': rec.location_id.id,
                'location_dest_id': rec.location_dest_id.id,
                'partner_id': rec.partner_id.id,
                'picking_type_id': self.picking_type_id.id,
                'origin': rec.name,
                'immediate_transfer': False,
                'company_id': self.company_id.id,
                'stock_hold_id': rec.id,
                'move_line_ids': picking_line
            })
            picking.action_confirm()
            rec.write({"state": "hold"})

    def action_cancel(self):
        for rec in self:
            rec.write({"state": "cancelled"})

    def action_return(self):
        for rec in self:
            picking_line = []
            for line in self.stock_holding_line_ids:
                picking_line.append((0, 0, {
                    'product_id': line.product_id.id,
                    'product_uom_id': line.product_id.uom_id.id,
                    'qty_done': line.hold_qty,
                    'lot_name': line.lot_id.name,
                    'lot_id': line.lot_id.id,
                    'location_id': rec.location_dest_id.id,
                    'location_dest_id': rec.location_id.id,
                }))
            picking = self.env['stock.picking'].sudo().create({
                'location_id': rec.location_dest_id.id,
                'location_dest_id': rec.location_id.id,
                'partner_id': rec.partner_id.id,
                'picking_type_id': self.picking_type_id.id,
                'origin': rec.name,
                'immediate_transfer': False,
                'company_id': self.company_id.id,
                'stock_hold_id': rec.id,
                'move_line_ids': picking_line
            })
            picking.action_confirm()
            rec.write({"state": "returned"})

    def _update_stock_holding(self):
        for rec in self.search([('state', '=', 'hold')]):
            if rec.state == 'hold':
                duration = timedelta(days=rec.stock_hold_count)
                last_date = rec.date + duration
                return_date = last_date.strftime('%Y-%m-%d')
                if str(date.today()) > return_date:
                    rec.action_return()

    def action_view_picking(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_picking_tree_all")
        pickings = self.env['stock.picking'].search(
            [('stock_hold_id', '=', self.id), ('company_id', '=', self.company_id.id)])
        if len(pickings) > 1:
            action['domain'] = [('id', 'in', pickings.ids)]
        elif pickings:
            form_view = [(self.env.ref('stock.view_picking_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = pickings.id

        action['context'] = dict(self._context, default_partner_id=self.partner_id.id,
                                 default_origin=self.name)
        return action

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company = self.env.company
            branch_id = vals.get('branch_id')
            if not branch_id and (company.dunlop or company.transport):
                raise ValidationError(_('Please Add Branch'))
            if not company.head_quarters:
                if not branch_id:
                    vals['name'] = f"SHTL{self.env['ir.sequence'].next_by_code('stock.holding.travel.tourism') or '/'}"
                else:
                    branch = self.env['res.branch'].browse(branch_id)
                    if not branch.sh_sequence_id or not branch.sh_sequence_id.prefix:
                        raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                    vals['name'] = branch.sh_sequence_id.next_by_id(sequence_date=vals.get('date'))
            else:
                vals['name'] = f"SHHQ{self.env['ir.sequence'].next_by_code('stock.holding.hq') or '/'}"
            # company = self.env.company
            # if not vals.get('branch_id') and (self.env.company.dunlop or self.env.company.transport):
            #     raise ValidationError(_('Please Add Branch'))
            # branch_code = self.env['res.branch'].browse(vals['branch_id']).code if vals.get('branch_id') else ''
            # if company.dunlop:
            #     vals['name'] = f"SHDLP{branch_code}{self.env['ir.sequence'].next_by_code('stock.holding.dun') or '/'}"
            # elif company.head_quarters:
            #     vals['name'] = f"SHHQ{branch_code}{self.env['ir.sequence'].next_by_code('stock.holding.hq') or '/'}"
            # elif company.travel_tourism:
            #     vals['name'] = f"SHTL{branch_code}{self.env['ir.sequence'].next_by_code('stock.holding.travel.tourism') or '/'}"
            # elif company.transport:
            #     vals['name'] = f"SHTS{branch_code}{self.env['ir.sequence'].next_by_code('stock.holding.transport') or '/'}"
            # if vals.get('name', _('New')) == _('New'):
            #     vals['name'] = self.env['ir.sequence'].next_by_code('stock.holding') or _('New')
        return super(StockHoldInherited, self).create(vals_list)

    def action_reset_draft(self):
        for rec in self:
            picking_ids = self.env['stock.picking'].search([('stock_hold_id', '=', rec.id)])
            if picking_ids:
                for record in picking_ids:
                    record.action_cancel()
                    record.unlink()
            rec.write({
                'state': 'draft',
            })


class StockHoldLinesInherited(models.Model):
    _name = 'stock.holding.lines'
    _description = 'Stock Holding Lines'

    product_id = fields.Many2one('product.product', "Product")
    stock_hold_id = fields.Many2one('stock.holding', "Stock Hold")
    hold_qty = fields.Float('Qty to Hold')
    lot_id = fields.Many2one('stock.lot', string='Lot', domain="[('product_id','=',product_id)]")
    location_id = fields.Many2one('stock.location', "Source Location", required=True, tracking=True)

    def action_product_forecast_report(self):
        self.ensure_one()
        action = self.product_id.action_product_forecast_report()
        action['context'] = {
            'active_id': self.product_id.id,
            'active_model': 'product.product',
            'move_to_match_ids': self.ids,
        }
        warehouse = self.stock_hold_id.picking_type_id.warehouse_id

        if warehouse:
            action['context']['warehouse'] = warehouse.id
        return action


class StockLocationInherits(models.Model):
    _inherit = 'stock.location'

    is_hold_location = fields.Boolean('Is a Holding Location?')


class ProductionLot(models.Model):
    _inherit = "stock.lot"

    def _get_year_selection(self):
        # Dynamically generate a list of years from 2019 to the current year
        current_year = datetime.now().year
        starting_year = 2019
        years = [(str(year), str(year)) for year in range(starting_year, current_year + 1)]
        return years

    lot_year = fields.Selection(
        selection=_get_year_selection,  # Calls the function to get the dynamic list of years
        string='Year',
        required=True,
        default=lambda self: str(datetime.now().year)  # Set current year as default
    )

    def name_get(self):
        result = []
        for record in self:
            try:
                if self.env.context.get('stock_holding_only'):
                    location = self.env['stock.location'].browse(self.env.context.get('location_id'))
                    quants = location.quant_ids.filtered(lambda x: x.quantity)
                    prod_quants = quants.filtered(lambda x: x.product_id.id == int(self.env.context.get('product_id')))
                    quantity = sum(prod_quants.mapped('inventory_quantity_auto_apply'))
                    result.append((record.id, '%s (%s)' % (record.name, int(quantity))))
                else:
                    result.append((record.id, '%s (%s)' % (record.name, int(record.product_qty))))
                    return super().name_get()
            except:
                pass
        return result

# class ResConfSetting(models.TransientModel):
#     _inherit = "res.config.settings"

# stock_hold_limit = fields.Float(string="Stock hold limit", store=True, config_parameter='kg_dunlop.stock_hold_limit')
