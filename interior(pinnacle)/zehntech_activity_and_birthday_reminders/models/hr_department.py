from odoo import models, fields

class HrDepartment(models.Model):
    _inherit = 'hr.department'

    template = fields.Selection([
        ('template1', 'Birthday Email Template 1'),
        ('template2', 'Birthday Email Template 2'),
        ('template3', 'Birthday Email Template 3')
    ], string="Birthday Email Template", default='template1', required = True, help = "Select the template for birthday email")