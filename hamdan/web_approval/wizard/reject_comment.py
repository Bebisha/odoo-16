from odoo import fields, models, _


class ApprovalComment(models.TransientModel):
    _name = 'approval.comment'
    _description = 'Approval Commend'

    comment = fields.Text('Commend on the Action', required=True)

    def post_comment(self):
        if self._context.get('active_id') and self._context.get('active_model'):
            record_id = self.env[self._context['active_model']].browse(self._context['active_id'])
            record_id.message_post_with_view(
                "web_approval.approval_comment_summary",
                values={
                    "title": _('Request has been rejected with the following comment:'),
                    "comment": self.comment,
                },
                subtype_id=self.env.ref('mail.mt_note').id,
            )
            record_id.with_context(comment=self.comment)._do_reject()
