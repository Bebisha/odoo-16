# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import Warning, UserError, ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_credit_customer = fields.Boolean(string="Is a Credit customer", default=False, company_dependent=True)
    check = fields.Boolean("Check", default=False)
    document_ids = fields.One2many('credit.documents', 'partner_id', string="Documents")
    partner_status = fields.Selection([('credit_hold', 'Credit Hold'),
                                       ('credit_okay', 'Credit Okay'),
                                       ('credit_watch', 'Credit Watch'),
                                       ('no_credit_check', 'No Credit Check')], company_dependent=True)
    partner_capital = fields.Float("Customer Capital", help="To capture the customers capital")
    sponsor_attachment = fields.Binary(string='Sponsor ID Attachment', attachment=True,
                                       help="To capture the sponsors  id attachments")
    sponsor_expiry = fields.Date("Sponsor ID expiry")
    # customer_type_id = fields.Many2one('customer.type', "Customer Type", tracking=True)
    partner_vehicle_ids = fields.One2many('partner.vehicle.line', 'partner_id', "Vehicle Info", tracking=True)

    sponsor_doc_ids = fields.One2many('sponsor.document', 'partner_id')
    vendor_code = fields.Char(string='Vendor Code')
    customer_code = fields.Char(string="Customer Code")
    group_id = fields.Many2one('invoice.group', string='Category')
    cr_no = fields.Char(string="Commercial Registration Number")
    pdc_amount = fields.Monetary(string="PDC Amount", compute='_compute_pdc_amount')

    _sql_constraints = [
        ('customer_code_uniq', 'unique (customer_code)', 'Customer Code must be unique.'),
        ('vendor_code_uniq', 'unique (vendor_code)', 'Vendor Code must be unique.'),
    ]

    @api.depends('name')
    def _compute_pdc_amount(self):
        self.pdc_amount = False
        for rec in self:
            pdc = self.env['pdc.wizard'].search([('partner_id', '=', rec.id), ('state', '=', 'done')])
            amount = sum(pdc.mapped('payment_amount'))
            rec.pdc_amount = amount

    def action_pdc(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'PDC',
            'res_model': 'pdc.wizard',
            'view_type': 'form',
            'view_mode': 'tree,form',
            'domain': [('partner_id', '=', self.id)],
        }

    def write(self, vals):
        today = fields.Date.today()
        result = super(ResPartner, self).write(vals)
        if vals.get('sponsor_doc_ids'):
            for rec in self.sponsor_doc_ids:
                if rec.doc_expiry_date:
                    if rec.doc_name.cr and rec.doc_expiry_date <= today:
                        self.partner_status = 'credit_hold'
        # if vals.get('credit_limit'):
        #     self.message_post(
        #         body="Partner credit limit was Updated to <b>%s</b>" % (self.credit_limit,))
        return result

    @api.onchange('is_credit_customer')
    def onchange_customer_credit(self):
        vals = [(5, 0, 0)]
        mandatory_doc_type = self.env['document.type'].sudo().search([('is_mandatory', '=', True)])
        if self.is_credit_customer and not self.sponsor_doc_ids:
            for doc in mandatory_doc_type:
                vals.append((0, 0, {
                    'doc_name': doc.id
                }))
            self.sponsor_doc_ids = vals
        if not self.is_credit_customer and self.sponsor_doc_ids:
            raise ValidationError(
                _('Customer type cannot be changed as there are sponsor documents related to the customer.'))
        if self.is_credit_customer:
            self.check = True
        else:
            self.check = False

    def cr_document_expiry_reminder(self):
        """checking the expiry date of CR document and send notification mail"""
        for customer in self.search([('is_credit_customer', '=', True)]):
            for cr_exp in customer.sponsor_doc_ids:
                if cr_exp.doc_name.cr == True and cr_exp.doc_expiry_date == fields.Date.today():
                    group_accountant_mail = []
                    group_accountant = self.env.ref('account.group_account_manager')
                    all_users = group_accountant.users.mapped('partner_id')
                    for usr in all_users:
                        if usr.email:
                            group_accountant_mail.append(usr.email)
                    if customer.user_id.login:
                        group_accountant_mail.append(customer.user_id.login)
                    users_mail = ",".join(group_accountant_mail)
                    email_values = {
                        'email_to': users_mail,
                        'email_from': customer.email,
                        'author_id': customer.id,
                    }
                    mail_template = self.env.ref('kg_dunlop.cr_document_expiry_reminder_mail_template')
                    mail_template.sudo().send_mail(customer.id, force_send=True, email_values=email_values)
                    self.write({'partner_status': 'credit_hold'})
                    break

    @api.constrains('cr_no', 'business_group_id')
    def _check_cr_number(self):
        if self.cr_no:
            cr_numbers = self.search([('cr_no', '=', self.cr_no)])
            if self.business_group_id:
                for cr_nmbr in cr_numbers:
                    if cr_nmbr.business_group_id.id != self.business_group_id.id:
                        raise ValidationError(_('Commercial Registration No must be unique'))
            else:
                if len(cr_numbers) > 1:
                    raise ValidationError(_('Commercial Registration No must be unique'))

class ResPartnerVehicleLine(models.Model):
    _name = 'partner.vehicle.line'
    _description = 'Partner Vehicle Line'

    name = fields.Char('Name')
    partner_id = fields.Many2one('res.partner', "Customer")
    odo_meter_val = fields.Float('Odometer value')
    vehicle_num = fields.Char('Vehicle Number')
    vehicle_id = fields.Many2one('partner.vehicle', "Vehicle")
    date = fields.Date("Date", required=True, default=lambda self: fields.Date.context_today(self))


class CustomerType(models.Model):
    _name = 'customer.type'
    _description = 'Customer Type'

    name = fields.Char("Customer Type")
    note = fields.Char("Notes")
    is_credit_customer = fields.Boolean("Is a credit customer")
