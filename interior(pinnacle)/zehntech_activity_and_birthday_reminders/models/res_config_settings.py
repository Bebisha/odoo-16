from odoo import fields, models, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    next_reminder_execution_date = fields.Datetime(string="Birthday Reminder Start Date", help = "Set Date and time when the reminder starts")

    @api.model
    def create(self, vals):
        record = super(ResConfigSettings, self).create(vals)
        record.update_cron()
        return record

    def write(self, vals):
        res = super(ResConfigSettings, self).write(vals)
        self.update_cron()
        return res

    def update_cron(self):
        cron = self.env.ref('zehntech_activity_and_birthday_reminders.ir_cron_birthday_reminder')
        if self.next_reminder_execution_date:
             cron.write({
            'nextcall': self.next_reminder_execution_date,
        })