from odoo import models, fields



class MaterialIssueReport(models.Model):
    _inherit = "kg.material.issue.report"
    _description = "Kg Material Issue Report"


    unit_id = fields.Many2one('property.unit', string="Unit")
    property_id = fields.Many2one('property.master', string="Property")
    is_real_estate = fields.Boolean(related='company_id.real_estate')