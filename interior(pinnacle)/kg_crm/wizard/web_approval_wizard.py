# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import ValidationError


class KGApprovalInheritComment(models.TransientModel):
    _inherit = 'approval.comment'

    def post_comment(self):
        result = super(KGApprovalInheritComment, self).post_comment()
        if self._context.get('active_id') and self._context.get('active_model'):
            model = self._context['active_model']
            rec_id = self._context['active_id']
            record = self.env[model].browse(rec_id)
            est_activity_type = self.env.ref('kg_crm.assign_estimation', raise_if_not_found=False)
            if est_activity_type:
                activities = self.env['mail.activity'].search([
                    ('activity_type_id', '=', est_activity_type.id),
                    ('res_model', '=', record._name),
                    ('res_id', '=', record.id),
                ])
                activities.unlink()

        return result

