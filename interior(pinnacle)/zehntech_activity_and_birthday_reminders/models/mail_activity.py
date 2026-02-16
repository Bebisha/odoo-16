from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class MailActivity(models.Model):
    _inherit = 'mail.activity'

    reminder_due_date = fields.Datetime(string='Activity Reminder Start Date', required=True, help = "Set Date and time when the reminder starts")
    interval_number = fields.Integer(string='Interval Number', required=True, help = "Number of intervals for reminders")
    interval_type = fields.Selection([('minutes', 'Minutes'), ('hours', 'Hours'), ('days', 'Days'), ('weeks', 'Weeks'), ('months', 'Months')], string='Interval Type', required=True, help = "Type of interval for reminders")

    @api.constrains('reminder_due_date')
    def _check_reminder_due_date(self):
        for record in self:
            if record.reminder_due_date < fields.Datetime.now():
                raise ValidationError(_("Activity Reminder Start Date cannot be set in the past."))

    @api.constrains('summary')
    def _check_summary(self):
        for record in self:
            if not record.summary:
                raise ValidationError(_('The summary field cannot be empty.'))
    
    @api.constrains('interval_number')
    def _check_interval_number(self):
        for record in self:
            if record.interval_number <= 0:
                raise ValidationError(_('The interval number must be greater than 0.'))


    @api.model
    def create(self, vals):
        record = super(MailActivity, self).create(vals)
        record.update_cron() 
        return record 
  
    def write(self, vals):
        res = super(MailActivity, self).write(vals)
        self.update_cron()
        return res

    def update_cron(self):
        cron = self.env.ref('zehntech_activity_and_birthday_reminders.ir_cron_activity_reminder')
        if self.interval_number and self.interval_type:
            cron.write({
                'interval_number': self.interval_number,
                'interval_type': self.interval_type,
            })

        if self.reminder_due_date:
            cron.write({
                'nextcall': self.reminder_due_date
            })

    def activity_cron(self, cron_id=None):
        activities = self.env['mail.activity'].search( 
            [('date_deadline', '>=', fields.date.today())])
        for activity in activities:
                # Generate the link to the activity
                base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                activity_link = "{}/web#id={}&model={}&view_type=form".format(
                base_url, activity.id, 'mail.activity')
            
                mail_values = {
                    'subject': 'Reminder: Activity {} is due ' 
                               '{}.'.format(activity.summary, 
                                activity.date_deadline),
                    'body_html': 'Hello {}, <br/><br/>'
                                 'This is a reminder regarding the activity '
                                 '<b>{}</b> '
                                 'assigned to you, with a due date of <b>{}</b>. Please update the status of the activity and take the necessary actions accordingly.<br/><br/>'
                                 '<a href="{}">Click here to view the activity</a><br/><br/>'
                                 '{}<br/>{}'
                                 .format(activity.user_id.name,
                                        activity.summary,
                                        activity.date_deadline,
                                        activity_link,
                                        self.env.user.name,
                                        self.env.user.email),
                    'email_from': self.env.user.email,
                    'email_to': activity.user_id.email,
                }
                self.env['mail.mail'].create(mail_values).send()