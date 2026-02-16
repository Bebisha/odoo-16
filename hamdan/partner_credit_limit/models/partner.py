# See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def get_remaining_credit(self):
        for i in self:
            moveline_obj = self.env['account.move.line']
            sale_obj = self.env['sale.order']
            movelines = moveline_obj.search(
                [('partner_id', '=', i.id),
                 ('move_id.move_type', 'in', ['out_invoice']),

                 # ('account_id.user_type_id.name', 'in',
                 #  ['Receivable', 'Payable']),
                 ('parent_state', '!=', 'cancel')]
            )
            confirm_sale_order = sale_obj.search(
                [('partner_id', '=', i.id),
                 ('state', '=', 'sale'),
                 ('invoice_status', '!=', 'invoiced')])
            debit, credit = 0.0, 0.0
            amount_total = 0.0
            for status in confirm_sale_order:
                amount_total += status.amount_total
            for line in movelines:
                credit += line.credit
                debit += line.debit
            partner_credit_limit = (debit + amount_total) - credit
            available_credit_limit = round(
                i.credit_limit - partner_credit_limit, 2)
            i.remaining_credit = available_credit_limit

    over_credit = fields.Boolean('Allow Over Credit?')
    warning_limit = fields.Float(compute='calculate_amount')
    remaining_credit = fields.Float(compute='get_remaining_credit')
    days_date = fields.Date()
    warning_percentage = fields.Integer(string="Warning Percentage", default=0)
    user_group_check = fields.Boolean(string="User Group field", compute='get_user', copy=False)
    credit_limit = fields.Float(
        string='Credit Limit', help='Credit limit specific to this partner.',
        groups='base.group_user',
        company_dependent=True, copy=False, readonly=False)
    vendor_credit_limit = fields.Float(
        string='Vendor Credit Limit', help='Vendor Credit limit specific to this partner.',
        groups='base.group_user',
        company_dependent=True, copy=False, readonly=False)
    # credit_limit = fields.Float(
    #     string='Credit Limit', help='Credit limit specific to this partner.',
    #     company_dependent=True, copy=False)
    # use_partner_credit_limit = fields.Boolean(
    #     string='Partner Limit',
    #     compute='_compute_use_partner_credit_limit', inverse='_inverse_use_partner_credit_limit')

    def get_user(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        partner_group = res_user.has_group('sales_team.group_sale_salesman') and not res_user.has_group(
            'sales_team.group_sale_manager') and not res_user.has_group(
            'sales_team.group_sale_manager')
        if partner_group:
            self.user_group_check = True
        else:
            self.user_group_check = False

    @api.depends('credit_limit', 'warning_percentage')
    def calculate_amount(self):
        for i in self:
            limit = i.credit_limit
            percentage = i.warning_percentage
            total = (limit * percentage) / 100
            i.warning_limit = total

    _sql_constraints = [
        ('partner_email_ult_uniq', 'unique (email)',
         'The Email of the customer/vendor must be unique per company !'),
        ('partner_name_ult_uniq', 'unique (name)',
         'The Name of the customer/vendor must be unique per company !')
    ]
