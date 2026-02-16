from odoo import models, fields


class HrEmployeeSponsorship(models.Model):
    _name = 'hr.employee.sponsorship'

    name = fields.Char(string="Name", required=True)
