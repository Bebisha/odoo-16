from ast import literal_eval
from datetime import date

from odoo import models, fields, _, api
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, SUPERUSER_ID


class KGPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    kg_bill_reference = fields.Char(string='Bill Reference')
    kg_purchase_manager_approve = fields.Boolean(string='Purchase Manager Approve', default=False)
    kg_finance_manager_approve = fields.Boolean(string='Finance Manager Approve', default=False)
    kg_ceo_approve = fields.Boolean(string='CEO Approve', default=False)
    kg_fnb_approve = fields.Boolean(string='CEO Approve', default=False)
    purchase_manager = fields.Many2one('res.users')
    pm = fields.Many2one('res.users','Purchase Manager')
    finance_manager = fields.Many2one('res.users')
    fm = fields.Many2one('res.users','Finance Manager')
    ceo = fields.Many2one('res.users','CEO')
    chief_executive_officer = fields.Many2one('res.users')
    fnb_id = fields.Many2one('res.users')
    dep_id = fields.Many2one('hr.department',string="Department")

    @api.model_create_multi
    def create(self, vals_list):
        for i in vals_list:
            today_date = date.today()
            today_month = str(today_date.strftime("%b")).upper()
            fiscal_year = self.env['account.fiscal.year'].search([
                ('date_from', '<=', today_date),
                ('date_to', '>=', today_date),
                ('company_id', '=', self.env.company.id)], limit=1)
            if fiscal_year:
                fiscal_year_name = f"{fiscal_year.date_from.year}-{fiscal_year.date_to.year}"
                purchase_order_sequence = 'PO' + '/' + today_month + '/' + str(fiscal_year_name) + '/' + self.env[
                    'ir.sequence'].next_by_code('kg.purchase.order.seq')
                update_sequence = {'name': purchase_order_sequence}
                i.update(update_sequence)
            else:
                raise ValidationError("Please configure fiscal year")

            purchase_manager_approve = self.env['hr.department'].browse(i['dep_id'])


        res = super(KGPurchaseOrder, self).create(vals_list)

        purchase_manager_list = []

        purchase_manager_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.purchase_manager_ids', self.purchase_manager)

        if not purchase_manager_approve.manager_id:
            raise ValidationError(_('Need Approval, Please Select Department Manager'))

        if purchase_manager_approve.manager_id:
            users = purchase_manager_approve.manager_id.user_id
            if users:
                purchase_manager_list.append(users)

            for user in purchase_manager_list:
                res.activity_schedule('kg_indiaclub_purchase.purchase_manager_order_approve_notification',
                                      user_id=user.id,
                                      note=f' The User {res.create_uid.name} has created the Purchase Order {res.name}. Please Verify and approve.')

        res.kg_fnb_approve = True
        return res

    def button_fnb_approve(self):
        return True
        # fnb_notification_activity = self.env.ref(
        #     'kg_indiaclub_purchase.fnb_order_approve_notification')
        #
        # activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == fnb_notification_activity)
        # not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)
        #
        # for ccc in not_current_user_confirm:
        #     ccc.unlink()
        #
        # activity_2 = self.activity_ids.filtered(
        #     lambda l: l.activity_type_id == fnb_notification_activity)
        # activity_2.action_done()
        #
        # purchase_manager_approve_users = self.env['ir.config_parameter'].sudo().get_param(
        #     'kg_indiaclub_purchase.purchase_manager_ids', self.purchase_manager)
        #
        # fnb_list = []
        # purchase_manager_list = []
        #
        # fnb_approve_users = self.env['ir.config_parameter'].sudo().get_param(
        #     'kg_indiaclub_purchase.fnb_ids', self.fnb_id)
        #
        # if literal_eval(fnb_approve_users):
        #     for i in literal_eval(fnb_approve_users):
        #         users = self.env['res.users'].browse(i)
        #         fnb_list.append(users)
        #
        #     for user in fnb_list:
        #         self.activity_schedule('kg_indiaclub_purchase.fnb_order_approve_notification',
        #                                user_id=user.id,
        #                                note=f'The user {self.env.user.name} has approved the FNB approval and request the Purchase Manager to approve the Purchase Order {self.name}. Please Verify and approve.')
        #
        # if not literal_eval(fnb_approve_users):
        #     raise ValidationError(_('Need Approval, Please Select FNB in Configuration'))
        #
        # if self.env.user.id not in literal_eval(fnb_approve_users):
        #     raise ValidationError(_('You Have No Access to Approve Purchase Order'))
        #
        # if literal_eval(fnb_approve_users):
        #     self.kg_fnb_approve = True

    def button_purchase_manager_approve(self):
        purchase_manager_notification_activity = self.env.ref(
            'kg_indiaclub_purchase.purchase_manager_order_approve_notification')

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
                self.activity_schedule('kg_indiaclub_purchase.finance_manager_order_approve_notification',
                                       user_id=user.id,
                                       note=f'The user {self.env.user.name} has approved the Department Manager approval and request the Finance Manager to approve the Purchase Order {self.name}. Please Verify and approve.')

        if not self.dep_id.manager_id.user_id:
            raise ValidationError(_('Need Approval, Please Select Department Manager'))

        if self.env.user.id != self.dep_id.manager_id.user_id.id:
            print('')
            raise ValidationError(_('You Have No Access to Approve Purchase Order'))

        if self.dep_id.manager_id.user_id:
            self.pm = self.env.user
            self.kg_purchase_manager_approve = True

    def button_finance_manager_approve(self):
        finance_manager_notification_activity = self.env.ref(
            'kg_indiaclub_purchase.finance_manager_order_approve_notification')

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
        ceo_list = []

        ceo_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.ceo_ids', self.chief_executive_officer)

        if literal_eval(ceo_approve_users):
            for i in literal_eval(ceo_approve_users):
                users = self.env['res.users'].browse(i)
                ceo_list.append(users)

            # for user in ceo_list:
            #     self.activity_schedule('kg_indiaclub_purchase.ceo_order_approve_notification',
            #                            user_id=user.id,
            #                            note=f'The user {self.env.user.name} has approved the Finance Manager approval and request the CEO to approve the Purchase Order {self.name}. Please Verify and approve.')

        if not literal_eval(finance_manager_approve_users):
            raise ValidationError(_('Need Approval, Please Select Finance Managers in Configuration'))

        if self.env.user.id not in literal_eval(finance_manager_approve_users):
            raise ValidationError(_('You Have No Access to Approve Purchase Order'))

        if literal_eval(finance_manager_approve_users):
            self.fm = self.env.user
            self.kg_finance_manager_approve = True

    def button_ceo_approve(self):
        if not self.kg_finance_manager_approve:
            raise (ValidationError
                   ("This PO(%s) is pending for Finance Approval" %self.name))
        ceo_notification_activity = self.env.ref(
            'kg_indiaclub_purchase.ceo_order_approve_notification')

        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == ceo_notification_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == ceo_notification_activity)
        activity_2.action_done()

        ceo_list = []

        ceo_approve_users = self.env['ir.config_parameter'].sudo().get_param(
            'kg_indiaclub_purchase.ceo_ids', self.chief_executive_officer)

        if literal_eval(ceo_approve_users):
            for i in literal_eval(ceo_approve_users):
                users = self.env['res.users'].browse(i)
                ceo_list.append(users)


        if not literal_eval(ceo_approve_users):
            raise ValidationError(_('Need Approval, Please Select Chief Executive Officer in Configuration'))

        if self.env.user.id not in literal_eval(ceo_approve_users):
            raise ValidationError(_('You Have No Access to Approve Purchase Order'))

        if literal_eval(ceo_approve_users):
            self.ceo = self.env.user
            self.kg_ceo_approve = True
            self.button_confirm()

    def button_confirm(self):
        if not self.kg_purchase_manager_approve and not self.kg_finance_manager_approve and not self.kg_ceo_approve:
            raise UserError(
                _("You can confirm Purchase Order only after the approval of Purchase Manager, Finance Manager and CEO "))

        if self.kg_purchase_manager_approve and not self.kg_finance_manager_approve and not self.kg_ceo_approve:
            raise UserError(
                _("You can confirm Purchase Order only after the approval of Finance Manager and CEO"))

        if self.kg_purchase_manager_approve and self.kg_finance_manager_approve and not self.kg_ceo_approve:
            raise UserError(
                _("You can confirm Purchase Order only after the approval of  CEO "))

        ceo_approved_activity = self.env.ref(
            'kg_indiaclub_purchase.ceo_order_approved_activities')

        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == ceo_approved_activity)
        not_current_user_confirm = activity_1.filtered(lambda l: l.user_id != self.env.user)

        for ccc in not_current_user_confirm:
            ccc.unlink()

        activity_2 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == ceo_approved_activity)
        activity_2.action_done()

        return super(KGPurchaseOrder, self).button_confirm()


class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    def unlink(self):
        for rec in self:
            if rec.res_model in ['sale.order', 'purchase.order'] and rec.create_uid != self.env.user:
                raise ValidationError("Sorry, you are not allowed to delete the attachment.")
        return super(IrAttachment, self).unlink()
