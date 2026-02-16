from odoo import _, api, fields, models

class EventPostponeWizard(models.TransientModel):
    _name = 'event.postpone.wizard'
    _inherit = ['mail.thread', 'mail.activity.mixin']


    date_from = fields.Datetime(string='Date')
    date_to = fields.Datetime(string='Date to')
    # event_name = fields.Char(string='Event')
    event_id = fields.Many2one('event.event',string='Event')

    def action_confirm(self):
        for rec in self.event_id:
            if self.date_from and self.date_to:
                rec.write({'date_begin':self.date_from, 'date_end':self.date_to})
                stages=self.env['event.stage'].search([('pipe_start','=',True)])
                for stage in stages:
                    rec.stage_id = stage.id



