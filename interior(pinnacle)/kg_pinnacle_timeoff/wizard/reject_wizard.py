from odoo import _, fields,api, models
from odoo.exceptions import UserError




class RejectNotification(models.TransientModel):
    _name = 'timeoff.reject.notification'

    msg = fields.Text()


    def submit_reason(self):
        time_off = self.env['hr.leave'].browse(self._context.get('active_ids', []))
        note = _(
                'Leave rejected by the reason: "%(mag)s"',
                mag=self.msg)
        res = time_off.sudo().activity_schedule('kg_awjs_timeoff.mail_act_leave_reject',note=note,user_id=time_off.employee_id.user_id.id) 
        time_off.action_refuse() 
        time_off.action_draft()       