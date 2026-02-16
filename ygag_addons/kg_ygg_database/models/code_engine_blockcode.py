from odoo import api, fields, models, _


class CodeEngineBlockCode(models.Model):
    _name = 'code.engine.blockcode'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Code Engine Block Code'
    _rec_name = 'brand_id'

    ygg_record_id = fields.Integer('Record ID', copy=False)
    brand_id = fields.Many2one('product.product', string="Brand")
    date_added = fields.Datetime("Added On")
    date_modified = fields.Datetime("Modified On")
    db_name = fields.Char("Database name")
    amount = fields.Monetary('Amount', currency_field='currency_id')
    commission_value = fields.Monetary('Commission', currency_field='currency_id')
    expiry_date = fields.Datetime('Expiry Date')
    status = fields.Selection([('available', 'Available'),
                               ('cancelled', 'Cancelled'),
                               ('expired', 'Expired'),
                               ('used', 'Used')])
    currency = fields.Char('Currency')
    code = fields.Char('Code')
    currency_id = fields.Many2one('res.currency', string='Currency', compute='_compute_currency')

    @api.depends('currency')
    def _compute_currency(self):
        for rec in self:
            if rec.currency:
                cur_obj = self.env['res.currency'].search([('name', '=', rec.currency)], limit=1)
                rec.currency_id = cur_obj.id
            else:
                rec.currency_id = False
