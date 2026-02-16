from odoo import fields, models, api, _
from odoo.exceptions import AccessError, MissingError, ValidationError, UserError
from datetime import date, datetime

# class DailyConsumable(models.Model):
#     _name = 'dialy.consumable'

class DailyConsumable(models.Model):
    _name = 'daily.consumable'
    _inherit = ['mail.thread','mail.activity.mixin']
    _rec_name = 'product_id'

    product_id = fields.Many2one('product.product')
    quantity = fields.Float(default=1)
    project_id = fields.Many2one('project.project')
    unit_price = fields.Float(default=1)
    total_cost = fields.Float(compute='get_total_cost')
    date = fields.Date(default=fields.Datetime.now)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('allocated', 'Allocated')],default='draft', string="Status", copy=False, tracking=True)

    @api.onchange('product_id')
    def onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.list_price

    @api.depends('unit_price','quantity')
    def get_total_cost(self):
        for rec in self:
            rec.total_cost = rec.unit_price * rec.quantity

    def action_allocate(self):
        company = self.env.company.id
        dest_location_id = self.env['stock.location'].search(
            [('company_id', '=', company), ('usage', '=', 'production')],limit=1)
        stock_picking_type = self.env['stock.picking.type'].search(
            [('company_id', '=', company), ('code', '=', 'internal')], limit=1)
        source_location_id = stock_picking_type.default_location_src_id
        picking = self.env['stock.picking'].create(
            {
                'location_id': source_location_id.id,
                'picking_type_id': stock_picking_type.id,
                'location_dest_id': dest_location_id.id,
                'origin': 'Consumption',
                'hide_picking_type': False,
                'show_operations': True,
                'show_reserved': True,
                'immediate_transfer': True,
            })
        move_line = self.env['stock.move.line'].create(
                {
                    'product_id': self.product_id.id,
                    'location_id': source_location_id.id,
                    'picking_id': picking.id,
                    'location_dest_id': dest_location_id.id,
                    'qty_done': self.quantity,
                    'product_uom_id': self.product_id.uom_id.id,
                })
        picking.button_validate()
        self.state = 'allocated'
