# -*- coding: utf-8 -*-
from odoo import models, _, fields


class ApprovalInheritTemplate(models.Model):
    _inherit = 'approval.template'

    int_approval_lines = fields.One2many('approval.template.line', 'approval_id',
                                         domain=[('internal_approval', '=', True)])

    # def is_done(self, approvals):
    #     """ Override to set approvals condition in purchase order """
    #     approved_vals = approvals.get('approved_vals', []) if approvals else []
    #     purchase_limit_amount = float(self.env['ir.config_parameter'].sudo().get_param('kg_purchase.purchase_amount'))
    #     if self._context.get('active_model') == 'purchase.order':
    #         active_id = self._context.get('active_id')
    #         purchase_order = self.env['purchase.order'].browse(active_id)
    #         purchase_order_amount = purchase_order.amount_total
    #         approval_lines = self.approval_lines
    #         internal_approvals = len(approval_lines.filtered(lambda line: line.internal_approval))
    #         internal_and_approval = len(
    #             approval_lines.filtered(lambda line: line.internal_approval and line.is_approval))
    #         if approved_vals and purchase_order.project_rel_id.is_internal:
    #             if purchase_order_amount <= purchase_limit_amount and len(
    #                     approved_vals) == internal_and_approval:
    #                 return True
    #             elif len(approved_vals) == internal_approvals:
    #                 return True
    #         if approved_vals and purchase_order_amount <= purchase_limit_amount and len(approved_vals) == len(
    #                 approval_lines.filtered(lambda line: line.is_approval)):
    #             return True
    #     if approved_vals and any(item.get('is_rejected') for item in approved_vals):
    #         return False
    #     if approved_vals and len(approved_vals) >= len(self.approval_lines):
    #         return True
    #     return False

    def is_done(self, approvals):
        """ Override to set approvals condition in purchase order """
        approved_vals = approvals.get('approved_vals', []) if approvals else []
        if not approved_vals:
            return False
        if any(item.get('is_rejected') for item in approved_vals):
            return False
        purchase_limit_amount = float(self.env['ir.config_parameter'].sudo().get_param('kg_purchase.purchase_amount'))
        num_approval_lines = len(self.approval_lines)
        if self._context.get('active_model') == 'purchase.order':
            active_id = self._context.get('active_id')
            purchase_order = self.env['purchase.order'].browse(active_id)
            order_amount_within_limit = purchase_order.amount_total <= purchase_limit_amount
            internal_approvals = len(self.approval_lines.filtered(lambda line: line.internal_approval))
            internal_and_approval = len(
                self.approval_lines.filtered(lambda line: line.internal_approval and line.is_approval))
            if purchase_order.project_rel_id.is_internal:
                if order_amount_within_limit and len(approved_vals) == internal_and_approval:
                    return True
                elif len(approved_vals) == internal_approvals:
                    return True
            elif order_amount_within_limit and len(approved_vals) == len(
                    self.approval_lines.filtered(lambda line: line.is_approval)):
                return True
        return len(approved_vals) >= num_approval_lines

    def _generate_approval_vals(self, vals=None, initial=None):
        purchase_limit_amount = float(
            self.env['ir.config_parameter'].sudo().get_param('kg_purchase.purchase_amount'))
        active_model = self._context.get('active_model')
        if active_model == 'purchase.order':
            purchase_order = self.env['purchase.order'].browse(self._context.get('active_id'))
            purchase_order_amount = purchase_order.amount_total if purchase_order else 0.0
            approval_lines = self.approval_lines

            if purchase_order.project_rel_id.is_internal:
                approval_lines = approval_lines.filtered(lambda line: line.internal_approval)
                approval_lines = approval_lines.sorted(key='order', reverse=False)
            # else:
            if purchase_order_amount <= purchase_limit_amount:
                approval_lines = approval_lines.filtered(lambda line: line.is_approval)
            else:
                approval_lines = approval_lines
        else:
            approval_lines = self.approval_lines

        previous_lines = self._get_previous_approval_ids(vals)
        remaining_approval_lines = approval_lines - previous_lines
        if initial:
            current_approval_id = approval_lines.browse()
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


class ApprovalInheritMixin(models.AbstractModel):
    _inherit = 'approval.mixin'

    def approve(self):
        self = self.with_context(active_id=self.id, active_model=self._name)
        res = super(ApprovalInheritMixin, self).approve()
        model = self._context.get('active_model')
        record_id = self
        record_id.write({'approved_by': self.env.user.id,})
        if record_id.approval_state == 'approve' and model == 'purchase.order':
            activity_type = self.env.ref('web_approval.mail_activity_approval')
            activitie = self.env['mail.activity'].search(
                [('activity_type_id', '=', activity_type.id), ('res_id', '=', record_id.id)])
            for act in activitie:
                act.unlink()
        return res
