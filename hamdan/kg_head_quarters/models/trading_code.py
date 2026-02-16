from odoo import models, fields


class TradingCode(models.Model):
    _name = 'trading.code'
    _description = 'Trading Code'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string="Code", required=True)
    trade_description = fields.Char(string="Trade Description")
    visa_cost = fields.Float(string="Visa Cost")
    trading_category_id = fields.Many2one('trading.category', string="Trading Code")

    def name_get(self):
        result = []
        for rec in self:
            if rec.trade_description:
                result.append((rec.id, '%s - %s' % (rec.name, rec.trade_description)))
            else:
                result.append((rec.id, '%s' % (rec.name)))
        return result


class TradingCategory(models.Model):
    _name = 'trading.category'
    _description = 'Trading Category'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'mol_name'

    name = fields.Char(string="Name")
    mol_code = fields.Char(string="MOL Code")
    mol_name = fields.Char(string="MOL Name")
    visa_code = fields.Char(string="Visa Code")
    visa_cost = fields.Float(string="Visa Cost")
    trading_code_id = fields.Many2one('trading.code', string="Trading Category")
