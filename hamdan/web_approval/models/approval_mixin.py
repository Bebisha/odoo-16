# -*- coding: utf-8 -*-
from odoo import models, fields, api, _, tools
from odoo.exceptions import UserError

# to use in your custom models
_APPROVAL_STATES = [
    ('draft', 'To Submit'),
    ('request', 'Pending Approval'),
    ('approve', 'Approved'),
    ('reject', 'Rejected'),
]


class ApprovalMixin(models.AbstractModel):
    _name = 'approval.mixin'
    _description = 'Approval Mixin'

    def _get_default_approval_template(self):
        company = self.env.company
        template_id = self.env['approval.template'].search(
            [('res_model_name', '=', self._name), ('company_id', '=', company.id or False)], limit=1)
        return template_id

    approvals_json = fields.Json('Approval Flow', store=True, copy=False, readonly=False)
    approval_id = fields.Many2one('approval.template', string='Approval', default=_get_default_approval_template)
    is_done = fields.Boolean(compute='_compute_is_done')
    next_approval_user_ids = fields.Many2many('res.users', string="Next Approval Users", copy=False)

    def _valid_field_parameter(self, field, name):
        # If the field has `is_approval_state` we consider it as the approval status field
        return name == 'is_approval_state' or super()._valid_field_parameter(field, name)

    @tools.ormcache('self.env.uid', 'self.env.su')
    def _get_approval_field(self):
        """Returns all fields having the parameter is_approval_state=True"""

        approval_fields = [name for name, field in self._fields.items() if getattr(field, 'is_approval_state', None)]
        return approval_fields[0] if approval_fields else approval_fields

    def _compute_is_done(self):
        """Check whether the approval reached the last one or not"""

        for rec in self:
            rec = rec.with_context(active_id=rec.id, active_model=rec._name)
            rec.is_done = rec.approval_id.is_done(rec.approvals_json)

    def show_approval_buttons(self):
        """Check whether the current user can see the approval/reject button"""
        user = self.env.user.id
        approval_dict = self.approvals_json and self.approvals_json.get('next_approval')
        approval_lines = []
        if approval_dict:
            for item in approval_dict:
                if item.get('approval_line_id'):
                    approval_lines.append(item['approval_line_id'])
        if approval_lines:
            line_ids = self.env['approval.template.line'].browse(approval_lines)
            approval_users = line_ids.mapped('user_ids')
            if user in approval_users.ids:
                return True
        return False

    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        if 'approvals_json' in default:
            default['approvals_json'] = {}
        return super(ApprovalMixin, self).copy(default=default)

    def write(self, vals):
        if 'approvals_json' in vals and not self._get_approval_field():
            vals['approvals_json'] = {}
        return super(ApprovalMixin, self).write(vals)

    def _update_approval_state(self, field_value, approval_vals=None):
        field_name = self._get_approval_field()
        if field_name:
            vals = {
                field_name: field_value
            }
            if isinstance(approval_vals, dict):
                vals.update({
                    'approvals_json': approval_vals
                })
            self.write(vals)

    def _do_reject(self):
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approval_id.reject(self.approvals_json)
        self._update_approval_state('reject', approval_vals)

    def request(self):
        """Use this method to request for approval. The approval structure builds at this point"""
        if not self._get_default_approval_template():
            raise UserError('Approval Template for this model is not set. Please contact Administrator')
        if not self.approval_id:
            self.approval_id = self._get_default_approval_template()
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approval_id._get_initial_approval_structure()
        self.get_nxt_approval_users(approval_vals)
        self._update_approval_state('request', approval_vals)

    def get_nxt_approval_users(self, vals):
        nxt_apprval_users = []
        for approval in vals.get('next_approval', []):
            approval_users = approval.get('approval_users', [])
            for user in approval_users:
                nxt_apprval_users.append(user.get('id'))
        self.next_approval_user_ids = [(6, 0, nxt_apprval_users)]

    def approve(self):
        """Use this method to approve the request at any point"""
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approval_id.approve(self.approvals_json)
        self.get_nxt_approval_users(approval_vals)
        self.approvals_json = approval_vals
        if hasattr(self, 'message_post_with_view'):
            self.message_post_with_view(
                "web_approval.approval_summary",
                values={},
                subtype_id=self.env.ref('mail.mt_note').id,
            )
        if self.is_done:
            self._update_approval_state('approve')

    def reject(self):
        """Use this method to reject the request at any point. This method must be returned from the method
        it is being called unless it is directly called since sometimes it returns a view action"""

        self.ensure_one()
        self = self.with_context(active_id=self.id, active_model=self._name)
        if self.approval_id.rejection_comment_required:
            action = self.env["ir.actions.actions"]._for_xml_id("web_approval.action_approval_comment")
            action['name'] = _("Reject Reason")
            self.next_approval_user_ids = False
            return action
        else:
            self._do_reject()
            self.next_approval_user_ids = False


    def reset(self):
        """Use this method to clear all previous approvals"""

        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approval_id.clear_previous_approvals()
        self._update_approval_state('draft', approval_vals)
        # unlink all activities related to this record
        activities = self.env['mail.activity'].search(
            [('res_model', '=', self._name), ('activity_type_id.category', '=', 'approval')])
        activities.unlink()
        self.next_approval_user_ids = False
