from datetime import date

from odoo import models, fields, api, _


class Picking(models.Model):
    _inherit = 'stock.picking'
    _description = 'Picking'

    payment_term_id = fields.Many2one('account.payment.term')
    destination_id = fields.Many2one('sale.destination.location')
    description = fields.Selection([('description', 'Description'),
                                    ('alternate_des', 'Alternate Description'),
                                    ('invoice_des', 'Invoice Description')],
                                   string="Description", default='description')


class StockMove(models.Model):
    _inherit = 'stock.move'
    _description = 'Stock Move'

    description = fields.Char()