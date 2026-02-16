# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class Allocations(models.Model):
    """ creating a model to store the datas"""
    _name = 'advance.allocations'
    _description = 'advance.allocation'

    type = fields.Selection([('payment', 'payment'), ('pdc', 'pdc')])
    amount = fields.Float()
    payment_id = fields.Many2one('account.payment')
    invoice_id = fields.Many2one('account.move')
    payment_state = fields.Selection([('draft', 'Draft'), ('posted', 'Posted'), ('cancel', 'Cancelled')],
                                     string="State", related='payment_id.state')
