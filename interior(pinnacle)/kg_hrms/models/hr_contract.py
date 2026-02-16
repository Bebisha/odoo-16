from odoo import fields, models, api


class Contract(models.Model):
    _inherit = 'hr.contract'

    normal_ot = fields.Float(string="Normal Overtime", copy=False)
    holiday_ot = fields.Float(string="Holiday Overtime", copy=False)
