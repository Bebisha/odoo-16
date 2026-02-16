from odoo import fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    score_a = fields.Float(string="A", related="company_id.score_a", readonly=False)
    score_b = fields.Float(string="B", related="company_id.score_b", readonly=False)
    score_c = fields.Float(string="C", related="company_id.score_c", readonly=False)
    score_d = fields.Float(string="D", related="company_id.score_d", readonly=False)


class ResCompany(models.Model):
    _inherit = 'res.company'

    score_a = fields.Float(string="A")
    score_b = fields.Float(string="B")
    score_c = fields.Float(string="C")
    score_d = fields.Float(string="D")