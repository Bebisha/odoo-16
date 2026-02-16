# -*- coding: utf-8 -*-
from datetime import date

from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError
from odoo.tools import formatLang


class AccountMoveInherited(models.Model):
    _name = 'account.move'
    _inherit = ['approval.mixin', 'account.move']

    def _get_comapny_bank_domain(self):
        """methode to get company banks"""
        bank_ids = self.env.company.bank_ids.mapped('bank_id')
        return [('id', 'in', bank_ids.ids)]

    def _get_company_bank_acc(self):
        """methode to get company banks"""
        self = self.sudo()
        bank_ids = self.env.company.partner_id.bank_ids
        return [('id', 'in', bank_ids.ids)]

    payment_state = fields.Selection(selection_add=[('pdc_received', 'PDC Received')],
                                     ondelete={'pdc_received': 'cascade'})
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    arab_narration = fields.Html()
    desc = fields.Char(string="Description")
    vendor_reference = fields.Char()
    vendor_reference_date = fields.Date()
    is_purchase = fields.Boolean(compute='compute_is_purchase')
    company_bank_id = fields.Many2one('res.bank', string="Company Bank",
                                      help="To notify the customer the Bank to which payment has to be made",
                                      domain=_get_comapny_bank_domain)
    company_bank_acc_id = fields.Many2one('res.partner.bank', string="Company Bank Account",
                                          help="To notify the customer the Bank to which payment has to be made",
                                          domain=_get_company_bank_acc)
    arabic_narration_html = fields.Html(string='Arabic Terms and Conditions', compute='compute_arabic_narration_html',
                                        default=False)
    is_pos_order = fields.Boolean('is POS Order', default=False)
    active = fields.Boolean(string='Active', default=True)

    @api.depends('invoice_line_ids')
    def compute_is_purchase(self):
        for rec in self:
            rec.is_purchase = False
            purchase = rec.invoice_line_ids.mapped('purchase_line_id')
            if purchase:
                rec.is_purchase = True

    def action_post(self):
        res = super(AccountMoveInherited, self).action_post()
        for rec in self:
            if (rec.partner_id.is_credit_customer and rec.move_type == 'out_invoice' and
                    rec.partner_id.partner_status == 'credit_hold'):
                raise UserError(_("Partner is a Credit Hold "))

        return res

    def due_invoice(self):
        today = fields.Date.today()
        invoices = self.env['account.move'].search([('invoice_date_due', '=', today),
                                                    ('state', '=', 'posted')])
        if invoices:
            invoices.partner_id.partner_status = 'credit_hold'

    # def action_post(self):
    #     res = super(AccountMoveInherited, self).action_post()
    #     if self.branch_id:
    #         sequence_code = self.branch_id.name
    #         seq = 'INV' + '/' + str(date.today().year) + '/' + self.env['ir.sequence'].next_by_code(
    #         'account.move.branch') + '/' + sequence_code
    #         self.name = seq
    #
    #     return res

    def get_lpo_ref(self):
        lpo_list = self.invoice_line_ids.mapped('sale_line_ids.order_id')
        lpo_names = self.env['purchase.order.line'].search([('sale_order_id', 'in', lpo_list.ids)]).mapped(
            'order_id.name')
        return ', '.join(lpo_names)

    def compute_arabic_narration_html(self):
        params = self.env['ir.config_parameter'].sudo()
        arabic_narration = params.get_param('arabic_narration_html', default=False)
        self.arabic_narration_html = arabic_narration

    @api.depends('bank_partner_id')
    def _compute_partner_bank_id(self):
        """Overriding Recipient Bank Compute function and return False. Dont need to bank account by default"""
        return False


class AccountMoveReport(models.Model):
    _inherit = 'account.invoice.report'

    partner_group_id = fields.Many2one('invoice.group', string='Partner Group')
    brand = fields.Many2one('product.brand', string='Product Brand')
    origin = fields.Many2one('res.country', string='Origin')

    # price_unit = fields.Float(string="Price")

    @api.model
    def _select(self):
        return super()._select() + """,
                contact_partner.group_id as partner_group_id, pro.brand_id as brand, pro.origin_id as origin
            """

    @api.model
    def _from(self):
        return super()._from() + """
            LEFT JOIN res_partner contact_partner ON contact_partner.id = move.partner_id
            LEFT JOIN product_template pro ON pro.id = product.product_tmpl_id
            """


class ReportInvoiceWithPayment(models.AbstractModel):
    # _name = 'report.account.report_invoice_with_payments'
    # _description = 'Account report with payment lines'
    _inherit = 'report.account.report_invoice'

    @api.model
    def _get_report_values(self, docids, data=None):
        rslt = super()._get_report_values(docids, data)
        rslt['report_type'] = data.get('report_type') if data else ''
        sale_count = 0
        lpo = ''
        deli_count = 0
        lpo_count = 0
        delivery_date = ''
        sale_order = ""
        for i in rslt['docs'].line_ids.sale_line_ids.order_id:
            sale_count += 1
            if i.lpo:
                lpo_count += 1
                if lpo_count == 1:
                    lpo += i.lpo
                    if i.lpo_date:
                        lpo += ' (' + str(i.lpo_date.strftime('%d/%m/%Y')) + ')'
                elif lpo_count > 1:
                    if i.lpo not in lpo:
                        lpo += " ," + i.lpo
                        if i.lpo_date:
                            lpo += ' (' + str(i.lpo_date.strftime('%d/%m/%Y')) + ')'
            if sale_count == 1:
                sale_order += i.name + ' (' + str(i.date_order.strftime('%d/%m/%Y')) + ') '
            elif sale_count > 1:
                sale_order += ' ,' + i.name + ' (' + str(i.date_order.strftime('%d/%m/%Y')) + ')'
            if i.commitment_date:
                deli_count += 1
                if deli_count == 1:
                    delivery_date += str(i.commitment_date.strftime('%d/%m/%Y'))
                elif deli_count > 1:
                    delivery_date += ' ,' + str(i.commitment_date.strftime('%d/%m/%Y'))
        rslt['lpo'] = lpo
        rslt['sale_order'] = sale_order
        rslt['delivery_date'] = delivery_date

        return rslt


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    # tax_amt = fields.Float(compute='compute_tax_discount')
    discount_amt = fields.Float(compute='compute_discount_amt')

    def compute_discount_amt(self):
        for rec in self:
            rec.discount_amt = (rec.quantity * rec.price_unit) - rec.price_subtotal
