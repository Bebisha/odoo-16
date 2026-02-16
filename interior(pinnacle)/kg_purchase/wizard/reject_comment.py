# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import ValidationError


class ApprovalInheritComment(models.TransientModel):
    _inherit = 'approval.comment'

    purchase_id = fields.Many2one('purchase.order', string='Purchase')

    def post_comment(self):
        res = super(ApprovalInheritComment, self).post_comment()
        if self._context.get('active_id') and self._context.get('active_model'):
            record_id = self.env[self._context['active_model']].browse(self._context['active_id'])
            notify_emails = record_id.approval_id.approval_lines.filtered(lambda x: x.reject_notify).mapped('user_ids').mapped(
                'partner_id.email')
            approved_notify_users = record_id.approved_by.mapped('user_ids').mapped('partner_id.email')
            approved_user_email = [email for email in notify_emails if email in approved_notify_users]
            if not approved_user_email:
                raise ValidationError('Previous approved user details or email missing')
            else:
                email = approved_user_email[0]
                if notify_emails:
                    message_body = '<html><font color="red">Purchase Order (' + str(
                        record_id.name) + ') rejected by <b style="text-transform: uppercase">' + str(
                        self.env.user.name) + '</b>.'
                    message = self.env['mail.message'].create({
                        'model': record_id._name,
                        'res_id': record_id.id,
                        'subject': 'PO (' + str(record_id.name) + ') Rejected',
                        'body': message_body,
                        'author_id': self.env.user.partner_id.id,
                    })
                    mail = self.env['mail.mail'].sudo().create({
                        'subject': message.subject,
                        'email_from': self.env.user.partner_id.email,
                        'email_to': email if email else None,
                        'author_id': self.env.user.partner_id.id,
                        'body_html': message_body
                    })
                    mail.send()
        return res
