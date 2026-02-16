# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class ResCompany(models.Model):
    _inherit = 'res.company'

    dunlop = fields.Boolean(string="Dunlop")
    transport = fields.Boolean(string="Transport")
    travel_tourism = fields.Boolean(string="Travel&tourism")
    real_estate = fields.Boolean(string="Real estate")
    head_quarters = fields.Boolean(string="Head quarters")
    company_image_ids = fields.One2many('company.image', 'company_image_id', string="Extra Product Media",
                                        copy=True)
    hamdan_trading_group_image = fields.Binary(string='Image')
    has_hamdan_trading_group_image = fields.Boolean(string="Hamdan Trading Group Image")
    quotation_footer = fields.Binary(string="Quotation Footer")



class CompanyImage(models.Model):
    _name = 'company.image'
    _description = "Product Image"
    _inherit = ['image.mixin']

    company_image_id = fields.Many2one('res.company')
    image_1920 = fields.Image()

    # product_image = fields.Many2one('product.image')


class BaseDocumentLayout(models.TransientModel):
    _inherit = 'base.document.layout'

    company_image_ids = fields.One2many('company.image', related='company_id.company_image_ids')
