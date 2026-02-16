from odoo import models, fields


class ApplicationTimelineEvent(models.Model):
    _name = 'application.timeline.event'
    _description = 'Application Timeline Event'

    application_id = fields.Many2one('sgs.application', string="Application")
    event_name = fields.Char('Event Name', required=True)
    event_date = fields.Datetime('Event Date', required=True)
    description = fields.Text('Description')
    user_id = fields.Many2one('res.users',string="User")

