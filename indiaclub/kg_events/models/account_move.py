from ast import literal_eval
from odoo.exceptions import UserError, ValidationError

from odoo import models, fields, _, api


class AccountMoveEvent(models.Model):
    _inherit = 'account.move'

    discount_approval_requested = fields.Boolean(string='Discount Approval Requested', default=False)
    ceo = fields.Many2one('res.users')
    kg_ceo_approve = fields.Boolean(string='CEO Approve Done', default=False)
    kg_ceo_request = fields.Boolean(string='CEO Request Sent', default=False)
    supervisor = fields.Selection([('tarun', 'Tarun Subba'),
                                   ('peter', 'Peter'),
                                   ('dinesh', 'Dinesh'),
                                   ('jodhvir', 'Jodhvir'),
                                   ], string='Supervisor', default='')

    def request_discount_approval(self):
        ceo_notification_activity = self.env.ref(
            'kg_events.ceo_approve_notification')

        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == ceo_notification_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == ceo_notification_activity)
        activity_2.action_done()

        ceo_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_events.event_discount_approver')

        if literal_eval(ceo_approve_users):
            self.activity_schedule('kg_events.ceo_approved_activities',
                                   user_id=ceo_approve_users,
                                   note=f' The User {self.create_uid.name} has requested for the discount approval for the Invoice {self.name}. Please Verify and approve.')

        self.kg_ceo_request = True
        template = self.env.ref('kg_events.ceo_approve_notification_email_template')
        template.send_mail(self.id, force_send=True)

    def ceo_approval(self):
        ceo_approved_activity = self.env.ref(
            'kg_events.ceo_approved_activities')

        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == ceo_approved_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == ceo_approved_activity)
        activity_2.action_done()

        ceo_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_events.event_discount_approver')

        if literal_eval(ceo_approve_users):
            self.activity_schedule('kg_events.ceo_approved_activities',
                                   user_id=ceo_approve_users,
                                   note=f'CEO {self.create_uid.name} has approved for discount approval for the Invoice {self.name}.')

        if not literal_eval(ceo_approve_users):
            raise ValidationError(_('Need Approval, Please Select Event Discount Approver in Configuration'))

        if self.env.user.id != literal_eval(ceo_approve_users):
            raise ValidationError(_('You Have No Access to Approve Event Discount'))

        if literal_eval(ceo_approve_users):
            self.ceo = self.env.user
            self.kg_ceo_approve = True


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    price_unit_wo_tax = fields.Float(string='Price w/o Tax', digits=(16,7))
