from ast import literal_eval
from datetime import date

from odoo import models, fields, _, api
from odoo.exceptions import UserError, ValidationError


class KGPurchaseRequisition(models.Model):
    _inherit = 'purchase.requisition'

    is_purchase_manager_approve = fields.Boolean(string='Purchase Manager Approve', default=False)
    is_finance_manager_approve = fields.Boolean(string='Finance Manager Approve', default=False)
    purchase_manager = fields.Many2one('res.users')
    finance_manager = fields.Many2one('res.users')

    product_name = fields.Char(string='Product', readonly=True)
    onhand_qty = fields.Char(string='On Hand Quantity', readonly=True)
    reserved_qty = fields.Char(string='Reserved Quantity', readonly=True)
    last_selling_price = fields.Monetary(currency_field='currency_id', string='Last Selling Price', readonly=True)
    ordered_qty = fields.Float()
    is_lines = fields.Boolean(string='Is Lines', default=False)

    @api.constrains('line_ids')
    def product_lines_constrains(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_("You Cannot Create Agreement without Product Line."))
            for line in rec.line_ids:
                if not line.price_unit:
                    raise UserError(_("You Cannot Create The Blanket Order Without Price."))

    @api.onchange('line_ids')
    def _onchange_is_lines(self):
        for rec in self:
            if rec.line_ids:
                rec.is_lines = True
            else:
                rec.is_lines = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('kg.req.blanket.order')
        res = super(KGPurchaseRequisition, self).create(vals_list)
        purchase_manager_list = []

        purchase_manager_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.purchase_manager_ids', self.purchase_manager)

        if not literal_eval(purchase_manager_approve_users):
            raise ValidationError(_('Need Approval, Please Select Purchase Managers in Configuration'))

        if literal_eval(purchase_manager_approve_users):
            for i in literal_eval(purchase_manager_approve_users):
                users = self.env['res.users'].browse(i)
                purchase_manager_list.append(users)

            for user in purchase_manager_list:
                res.activity_schedule('kg_indiaclub_purchase.purchase_manager_approve_notification', user_id=user.id,
                                      note=f' The user {res.create_uid.name} has created the Blanket Order {res.name}. Please Verify and approve.')



        return res

    def button_purchase_manager_approve(self):
        purchase_manager_notification_activity = self.env.ref(
            'kg_indiaclub_purchase.purchase_manager_approve_notification')
        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == purchase_manager_notification_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == purchase_manager_notification_activity)
        activity_2.action_done()

        purchase_manager_list = []
        finance_manager_list = []

        purchase_manager_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.purchase_manager_ids', self.purchase_manager)

        finance_manager_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.finance_manager_ids', self.finance_manager)

        if literal_eval(finance_manager_approve_users):
            for i in literal_eval(finance_manager_approve_users):
                users = self.env['res.users'].browse(i)
                finance_manager_list.append(users)

            for user in finance_manager_list:
                self.activity_schedule('kg_indiaclub_purchase.finance_manager_approve_notification', user_id=user.id,
                                       note=f'The user {self.env.user.name} has approved the Purchase Manager approval and request the Finance Manager to approve the Blanket Order {self.name}. Please Verify and approve.')

        if not literal_eval(purchase_manager_approve_users):
            raise ValidationError(_('Need Approval, Please Select Purchase Managers in Configuration'))

        if self.env.user.id not in literal_eval(purchase_manager_approve_users):
            raise ValidationError(_('You Have No Access To Approve Blanket Order'))

        if literal_eval(purchase_manager_approve_users):
            self.is_purchase_manager_approve = True

    def button_finance_manager_approve(self):
        finance_manager_notification_activity = self.env.ref(
            'kg_indiaclub_purchase.finance_manager_approve_notification')

        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == finance_manager_notification_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == finance_manager_notification_activity)
        activity_2.action_done()

        finance_manager_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.finance_manager_ids', self.finance_manager)

        finance_manager_list = []

        if literal_eval(finance_manager_approve_users):
            for i in literal_eval(finance_manager_approve_users):
                users = self.env['res.users'].browse(i)
                finance_manager_list.append(users)

            for user in finance_manager_list:
                self.activity_schedule('kg_indiaclub_purchase.finance_manager_approved_activities', user_id=user.id,
                                       note=f'The user {self.env.user.name} has approved the Finance Manager approval of the Blanket Order {self.name}.')


        if not literal_eval(finance_manager_approve_users):
            raise ValidationError(_('Need Approval, Please Select Finance Managers in Configuration'))

        if self.env.user.id not in literal_eval(finance_manager_approve_users):
            raise ValidationError(_('You Have No Access To Approve Blanket Order'))

        if literal_eval(finance_manager_approve_users):
            self.is_finance_manager_approve = True
            self.action_in_progress()

    def action_in_progress(self):
        if not self.is_purchase_manager_approve and not self.is_finance_manager_approve:
            raise UserError(
                _("You Can Confirm Blanket Order only after the approval of Purchase Manager And Finance Manager"))

        if not self.is_finance_manager_approve and self.is_purchase_manager_approve:
            raise UserError(
                _("You Can Confirm Blanket Order only after the approval Finance Manager "))

        finance_manager_approved_activity = self.env.ref(
            'kg_indiaclub_purchase.finance_manager_approved_activities')

        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == finance_manager_approved_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == finance_manager_approved_activity)
        activity_2.action_done()

        return super(KGPurchaseRequisition, self).action_in_progress()

    def action_draft(self):
        self.is_purchase_manager_approve = False
        self.is_finance_manager_approve = False
        return super(KGPurchaseRequisition, self).action_draft()


class KGPurchaseRequisitionLine(models.Model):
    _inherit = 'purchase.requisition.line'

    def get_product_history_data(self):
        values = []
        vendor_id = self.requisition_id.vendor_id
        vendor_order = self.env['purchase.order'].search(
            [('partner_id', '=', vendor_id.id), ('state', 'in', ('purchase', 'done'))])
        for order in vendor_order:
            for line in order.order_line:
                if line.product_id == self.product_id:
                    values.append((0, 0, {'purchase_order_id': order.id,
                                          'partner_id': order.partner_id.id,
                                          'history_price': line.price_unit,
                                          'history_qty': line.product_qty,
                                          'history_total': line.price_subtotal,
                                          }))
        history_id = self.env['product.purchase.order.history'].create({
            'product_id': self.product_id.id,
            'product_purchase_history': values
        })

        return {
            'name': 'Vendor Product Purchase History',
            'view_mode': 'form',
            'res_model': 'product.purchase.order.history',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': history_id.id
        }

    def get_product_info(self):
        if str(self.id).isdecimal():
            requisition_line = self.env['purchase.requisition.line'].browse(self.id)
            requisition_order = requisition_line.requisition_id
            product = requisition_line.product_id
            requisition_order.write({
                'product_name': product.display_name,
                'onhand_qty': product.qty_available,
                'reserved_qty': product.qty_available - product.virtual_available,
                'ordered_qty': requisition_line.product_qty,
            })
            purchase_order = self.env['purchase.order'].search(
                [('partner_id', '=', requisition_order.vendor_id.id), ('state', 'in', ('purchase', 'done'))])
            order_lines = purchase_order.order_line
            prev_product_line = order_lines.filtered(lambda line: line.product_id.id == product.id)
            if prev_product_line:
                requisition_order.last_selling_price = prev_product_line[0].price_unit
            else:
                requisition_order.last_selling_price = 0.00
