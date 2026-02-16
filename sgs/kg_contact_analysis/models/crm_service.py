from odoo import fields, models


class KGCRMService(models.Model):
    _name = "crm.service"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Service")



class KGCRMSubService(models.Model):
    _name = "crm.subservice"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Sub Service")
    service_id = fields.Many2one(
        comodel_name='crm.service',
        string='Service',
        required=True)
