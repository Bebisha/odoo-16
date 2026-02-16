from ast import literal_eval

from dateutil.relativedelta import relativedelta

from odoo import fields, models, _, api, exceptions
from odoo.exceptions import UserError, ValidationError
from odoo.osv import expression


class ApprovalTemplate(models.Model):
    _name = 'approval.template'
    _description = 'Approval Template'

    name = fields.Char('Approval Name', required=True)
    type_id = fields.Many2one('approval.template.type', string='Approval Type', required=True)
    company_id = fields.Many2one('res.company', required=True)
    approval_lines = fields.One2many('approval.template.line', 'approval_id', string='Approvers')
    res_model_id = fields.Many2one(related='type_id.res_model_id')
    res_model_name = fields.Char(related='type_id.res_model_name')
    rejection_comment_required = fields.Boolean('Required Rejection Reason?',
                                                help='If ticked, a popup will appear to enter the reason when the approver rejects the request.')

    def is_done(self, approvals):
        if not self.approval_lines:
            return True
        approvals = approvals and approvals.get('approved_vals', [])
        if approvals and any(item.get('is_rejected') for item in approvals):
            return False
        if approvals and len(approvals) >= len(self.get_lines()):
            return True
        return False

    def get_lines(self):
        """return approval lines by filtering the domain rules"""
        return self.approval_lines.filtered(lambda l: l._check_domain())

    def _get_previous_approval_ids(self, vals):
        lines = self.env['approval.template.line']
        if not vals or not isinstance(vals, dict) or not vals.get('approved_vals'):
            return lines
        line_ids = [item.get('approval_line_id') for item in vals['approved_vals']]
        return lines.browse(line_ids)

    def _generate_approval_vals(self, vals=None, initial=None):
        previous_lines = self._get_previous_approval_ids(vals)
        remaining_approval_lines = self.get_lines() - previous_lines
        if initial:
            current_approval_id = self.approval_lines.browse()
        else:
            current_approval_id = remaining_approval_lines[0] if remaining_approval_lines else remaining_approval_lines
        current_approvals = current_approval_id._generate_approval_vals_json()
        next_approvals = []
        exclude_from_upcoming = [current_approval_id.id]
        if not self._context.get('is_rejected', False):
            if initial:
                next_approval_id = remaining_approval_lines[
                    0] if remaining_approval_lines else remaining_approval_lines.browse()
            else:
                next_approval_id = remaining_approval_lines[1] if len(
                    remaining_approval_lines) >= 2 else remaining_approval_lines.browse()
            next_approval_id._notify_users()
            next_approvals = next_approval_id._generate_upcoming_approval_json()
            exclude_from_upcoming.append(next_approval_id.id)
        upcoming_approvals = remaining_approval_lines.filtered(
            lambda l: l.id not in exclude_from_upcoming)._generate_upcoming_approval_json()
        return current_approvals, next_approvals, upcoming_approvals

    def _get_initial_approval_structure(self):
        new_approval, next_approval, upcoming_approvals = self._generate_approval_vals(initial=True)
        new_approval_vals = {
            "approval_id": {
                'id': self.id,
                'name': self.name
            },
            "approved_vals": [],
            "next_approval": next_approval,
            "upcoming_approvals": upcoming_approvals
        }
        return new_approval_vals

    def approve(self, previous_approvals):
        if not isinstance(previous_approvals, dict):
            previous_approvals = {}
        user_id = self.env.user
        approvals = previous_approvals.get('approved_vals', [])
        if approvals:
            approvals.sort(key=lambda x: x['approval_time'])
        current_approval, next_approval, upcoming_approvals = self._generate_approval_vals(previous_approvals)
        if current_approval and current_approval.get('approval_line_id'):
            new_approval_line_id = self.env['approval.template.line'].browse(current_approval['approval_line_id'])
            if user_id.id not in new_approval_line_id._get_approval_users().ids:
                raise UserError(_("You cannot approve/reject this request because of one of the following reasons:"
                                  "\n1. You have no permission to approve/reject this request."
                                  "\n2. There are some approvals to be done before your approval."))
        if current_approval:
            approvals.append(current_approval)

        new_approvals = {
            "approval_id": {
                'id': self.id,
                'name': self.name
            },
            "approved_vals": approvals,
            "next_approval": next_approval,
            "upcoming_approvals": upcoming_approvals
        }
        new_approvals.update({
            'is_done': self.is_done(new_approvals)
        })

        if current_approval and current_approval.get('approval_line_id'):
            self._complete_activities(new_approval_line_id)
        return new_approvals

    def reject(self, previous_approvals):
        return self.with_context(is_rejected=True).approve(previous_approvals)

    def clear_previous_approvals(self):
        for approval_template_line_id in self.approval_lines:
            self._complete_activities(approval_template_line_id.id)
        return {}

    def _complete_activities(self, new_approval_line_id):
        record_id = self._get_context_record()
        # mail_activities = record_id.activity_ids
        usr = self.env.user
        try:
            mail_activities = record_id.activity_ids
            same_approval_lines = mail_activities.filtered(
                lambda x: x.approval_template_line_id == new_approval_line_id)
            for apprvl in same_approval_lines:
                if apprvl.user_id == usr:
                    apprvl.action_feedback(feedback="Completed automatically")
                else:
                    apprvl.unlink()
                    # apprvl.action_feedback(feedback="Approval Done By " + usr.name)

        except Exception:
            pass

    def _get_context_record(self, raise_exception=False):
        context = self._context
        model = context.get('active_model') or self.res_model_name
        if not model:
            raise ValidationError(
                "No model found for the approval template validation")
        rec_id = context.get('active_id')
        record_id = self.env[model].browse(rec_id)
        if raise_exception and not record_id.exists():
            raise ValidationError(
                "There is no valid active model/active_id in the context to get the current model for the approval template")
        return record_id


class ApprovalTemplateLine(models.Model):
    _name = 'approval.template.line'
    _description = 'Approvers'
    _order = 'sequence asc, id desc'

    name = fields.Char('Level Name', required=True)
    sequence = fields.Integer(default=10)
    approval_id = fields.Many2one('approval.template', string='Approval Type', required=True)
    user_ids = fields.Many2many('res.users', 'approval_template_users_rel', 'approval_line_id', 'user_id',
                                string='Approval Users',
                                help='All users belong to these groups will be able to approve/reject the request.')
    group_ids = fields.Many2many('res.groups', string='Access Group')

    escalation_days = fields.Integer('Escalation Days',
                                     help='A notification will be sent if the approver not approved/rejected the '
                                          'request after the escalation days')
    escalation_user_ids = fields.Many2many('res.users', 'approval_template_escalation_users_rel', 'approval_line_id',
                                           'user_id', string='Escalation Users',
                                           help='A notification will be sent to these users if the approver not '
                                                'approved/rejected the request after the escalation days')
    res_model_name = fields.Char(related='approval_id.res_model_name')
    res_model_id = fields.Many2one(related='approval_id.res_model_id')
    res_user_field_ids = fields.Many2many('ir.model.fields', string='User Fields',
                                          domain="[('model', '=', res_model_name), ('relation', '=', 'res.users')]")
    domain = fields.Text(default='[]', required=True,
                         help='The approval level will be considered only if the given domain rules are met. '
                              'e.g Invoices with the total amount greater than $5000')

    @api.constrains('domain')
    def _constrains_domain(self):
        for line in self:
            try:
                domain = literal_eval(line.domain or '[]')
                if domain:
                    self.env[line.res_model_name].search(domain, limit=1)
            except Exception:
                raise exceptions.ValidationError(
                    _("The domain set in the approval line '%s' of the template '%s' is incorrectly formatted" % (
                        line.name, line.approval_id.name)))

    # @api.onchange('name', 'user_ids', 'group_ids', 'escalation_days', 'escalation_user_ids', 'domain')
    # def _onchange_basic_fields(self):
    #     if self._origin:
    #         return {'warning': {
    #             'title': _("Warning"),
    #             'message': _(
    #                 "You are about to modify some fields that might have used in some records for its approvals.")
    #         }}

    def _notify_users(self):
        today = fields.Date.context_today(self)
        context = self._context
        record_id = self.approval_id._get_context_record()
        note = "%s has requested to approve the record %s" % (
            self.env.user.name, record_id.read(fields=[record_id._rec_name])[0][record_id._rec_name])
        try:
            for rec in self:
                for user in rec.user_ids:
                    record_id.activity_schedule('web_approval.mail_activity_approval', note=note,
                                                user_id=user.id,
                                                approval_template_line_id=rec.id,
                                                date_deadline=today + relativedelta(days=rec.escalation_days))
        except Exception:
            pass

    def _generate_approval_vals_json(self):
        user_id = self.env.user
        if not self:
            return {}
        cxt = self._context
        is_rejected = cxt.get('is_rejected', False)
        vals = {
            "approval_line_id": self.id,
            "approval_time": str(fields.Datetime.now()),
            "is_rejected": is_rejected,
            "comment": cxt.get('comment', False) if is_rejected else False,
            "approval_user": {
                'id': user_id.id,
                'name': user_id.name,
                'partner_id': user_id.partner_id.id,
            },
            "level": self.name,
        }
        return vals

    def _check_domain(self):
        if not self.domain or self.domain == '[]':
            return True
        Obj = self.env[self.res_model_name]
        record_id = self.approval_id._get_context_record(raise_exception=True)
        approval_domain = expression.AND([
            literal_eval(self.domain or '[]'),
            [('id', 'in', record_id.ids)]
        ])
        record_with_domain = Obj.search(domain=approval_domain)
        if record_with_domain.exists():
            return True
        return False

    def _get_approval_users(self):
        ResUsers = self.env['res.users']
        users = self.user_ids + self.group_ids.mapped('users')
        custom_user_fields = self.res_user_field_ids.mapped('name')
        if custom_user_fields:
            record_id = self.approval_id._get_context_record()
            if record_id.exists():
                for cust_field in custom_user_fields:
                    values = record_id.read(fields=custom_user_fields)
                    for val in values:
                        custom_user_id = ResUsers.browse(val[cust_field][0])
                        if custom_user_id.exists():
                            users |= custom_user_id
        return users

    def _generate_upcoming_approval_json(self):
        vals = []
        for approval in self:
            user_vals = []
            users = approval._get_approval_users()
            for user in users:
                user_vals.append({
                    'id': user.id,
                    'name': user.name,
                })
            user_name_vals = ', '.join(users.mapped('name'))
            if len(users) > 1:
                others = len(users) - 1
                user_names = ', '.join([users[0].name]) + ' and %s others' % others
            else:
                user_names = user_name_vals
            vals.append({
                "approval_line_id": approval.id,
                'approval_users': user_vals,
                'approval_user_names': user_names,
                'approval_user_title': user_name_vals,
                'level': approval.name,
                "is_rejected": self._context.get('is_rejected', False),
            })
        return vals
