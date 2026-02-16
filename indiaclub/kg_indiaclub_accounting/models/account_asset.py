from odoo import models, fields, api, _

class KGAccountAsset(models.Model):
    _inherit = "account.asset"

    asset_location = fields.Many2one('asset.location',string='Location')

class KGAssetLocation(models.Model):
    _name = 'asset.location'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Location')

