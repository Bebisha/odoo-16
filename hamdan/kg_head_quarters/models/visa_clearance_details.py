from odoo import models, fields, api


class VisaClearanceDetails(models.Model):
    _name = 'visa.clearance.details'
    _description = 'Visa Clearance Details'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'job_position_id'

    job_position_id = fields.Many2one('hr.job', string='Job Position')
    number_of_clearance = fields.Integer(string='Number Of Clearance')


