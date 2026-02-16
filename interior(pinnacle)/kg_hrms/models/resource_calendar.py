from odoo import fields, models, api, _


class ResourceCalendar(models.Model):
    _inherit = "resource.calendar"

    normal_ot = fields.Float(string="Normal Overtime", copy=False)
    holiday_ot = fields.Float(string="Holiday Overtime", copy=False)