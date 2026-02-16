# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class RentalOrder(models.Model):
    _name = 'travel.location'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"
    _order = "name"
    _description = "Travel Location"

    name = fields.Char(string='Sequence', copy=False,required=True,)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company')
    active = fields.Boolean('Active', default=True)
    code = fields.Char("Code", required=True, copy=False)
    country_id = fields.Many2one('res.country', string="Country")


