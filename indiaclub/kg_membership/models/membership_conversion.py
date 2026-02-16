from odoo import _, api, fields, models
from datetime import datetime, date

from odoo.exceptions import UserError


class MembershipConversion(models.Model):
    _name = 'membership.conversion'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    partner_id = fields.Many2one('res.partner',required=True,string='Member')
    name = fields.Char(string='Reference',copy=False,
                       readonly=True, index=True, default=lambda self: _('New'))
    membership_no = fields.Char(string='Membership No')
    membership_category = fields.Many2one('member.category' ,string='Current Membership Category')
    new_category = fields.Many2one('member.category',string='New Membership Category')
    date = fields.Date(string='Date', date_format='%d/%m/%Y',default=date.today())
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve_request', 'Request for Approval'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('cancel', 'Cancelled'),
    ], string="State", required=True, tracking=True, default='draft')
    sale_id = fields.Many2one('sale.order')
    conversion_id = fields.Many2one('account.move')
    inactivate_dependents = fields.Boolean(string='Inactivate Dependents')
    is_converting = fields.Boolean(string='Converting from Family to single or vice versa')
    membership_expiry = fields.Date(string='Membership Expiry',readonly=True)
    line_ids = fields.One2many('membership.conversion.line', 'conversion_id')



    @api.onchange('partner_id')
    def onchange_membername(self):
        for rec in self:
            rec.membership_category = rec.partner_id.membership_type_id
            rec.membership_no = rec.partner_id.membership_no
            rec.membership_expiry = rec.partner_id.membership_validity
            member_vals = []
            for line in rec.partner_id.child_ids:
                member_vals.append(
                    (0, 0, {
                        'member_name': line.display_name,
                        'membership_type': line.membership_type_id,
                        'membership_no': line.membership_no,
                        'expiry': line.membership_validity,

                    }),
                )
            rec.line_ids = member_vals

    def action_approve(self):
        product_id = self.new_category.prod_id
        old_product_id = self.membership_category.prod_id

        price_old_membership = old_product_id.lst_price
        price_new_membership = product_id.lst_price
        conversion_fee = price_new_membership - price_old_membership
        if self.is_converting:
            if conversion_fee > 0:
                sale_order_vals = [
                    (0, 0, {
                        'name': product_id.name,
                        'product_id': product_id.id,
                        # 'display_type':'product',
                        'product_uom_qty': 1,
                        'product_uom': product_id.uom_id.id,
                        'price_unit': conversion_fee,
                    }
                     ), ]
            else:
                sale_order_vals = [
                    (0, 0, {
                        'name': product_id.name,
                        'product_id': product_id.id,
                        # 'display_type':'product',
                        'product_uom_qty': 1,
                        'product_uom': product_id.uom_id.id,
                        'price_unit': product_id.lst_price,
                    }
                     ), ]

        else:

            sale_order_vals = [

            (0, 0, {
                'name': product_id.name,
                'product_id': product_id.id,
                # 'display_type':'product',
                'product_uom_qty': 1,
                'product_uom': product_id.uom_id.id,
                'price_unit': product_id.lst_price,
            }
             ), ]
        sale_order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'order_line': sale_order_vals,
        })
        template_download_id = self.env.ref("kg_membership.mail_template_payment_link_category_conversion")
        for line in self:
            msg = '<p>Dear ' + str(line.partner_id.parent_id.name) + ',</p><br/>'
            msg += 'Your dependent membership category change process is initiated, Please find the attached payment link ' + '<br/><br/>'
            msg += 'Your payment link is ' + str(sale_order._compute_link(sale_order)) + '<br/><br/>'
            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
            email_values = {'email_to': str(line.partner_id.parent_id.email), 'body_html': msg, }
            mail = line.env['mail.template'].browse(template_download_id.id).send_mail(line.id,
                                                                                       email_values=email_values,
                                                                                       force_send=True)


        self.write({'state':'approve_request', 'sale_id': sale_order.id})

    def get_sale_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Order',
            'view_mode': 'form',
            'res_model': 'sale.order',
            'res_id': self.sale_id.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscript_id)],
            'context': "{'create': False}"
        }

    def action_cancel(self):
        self.write({'state':'cancel'})
    def action_confirm(self):
        for obj in self:
            if obj.sale_id.state not in ('sale', 'done'):
                raise UserError(_('You cannot confirm this without confirming sale order'))

            if obj.sale_id.invoice_status == 'to invoice':
                invoice_lines = []
                for line in obj.sale_id.order_line:
                    vals = {
                        'name': line.name,
                        'price_unit': line.price_unit,
                        'quantity': line.product_uom_qty,
                        'product_id': line.product_id.id,
                        'member_id': line.member_id.id,
                        'product_uom_id': line.product_uom.id,
                        'tax_ids': [(6, 0, line.tax_id.ids)],
                        'sale_line_ids': [(6, 0, [line.id])],
                    }
                    invoice_lines.append((0, 0, vals))

                if invoice_lines:
                    invoice_id = self.env['account.move'].create({
                        'move_type': 'out_invoice',
                        'invoice_origin': self.sale_id.name,
                        'invoice_user_id': self.sale_id.user_id.id,
                        'partner_id': self.sale_id.partner_invoice_id.id,
                        'currency_id': self.sale_id.pricelist_id.currency_id.id,
                        'invoice_line_ids': invoice_lines,
                        'conversion_id': self.id,
                    })
                    invoice_id.action_post()
                    (self.sale_id.payment_id.line_ids + self.sale_id.invoice_ids.line_ids).filtered(
                        lambda
                            line: line.account_id == self.sale_id.payment_id.destination_account_id and not line.reconciled
                    ).reconcile()

            if obj.new_category:
                if obj.membership_no and 'C' in obj.membership_no:
                    corrected_no = obj.membership_no.replace('C', 'A')
                    new_membership_no = corrected_no
                else:
                    new_membership_no = obj.membership_no
                obj.partner_id.write({'membership_type_id': obj.new_category.id,
                			'status':'active',
                                      'membership_no':new_membership_no})
            if obj.inactivate_dependents:
                dependent = obj.partner_id.child_ids
                for dependents in dependent:
                    dependents.write({'active':False,'status':'cancel'})
        self.write({'state':'approve'})

    def get_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'view_mode': 'form',
            'res_model': 'account.move',
            'res_id': self.sale_id.invoice_ids.id,
            'views': [(False, 'form')],
            # 'domain': [('id', 'in', self.sale_id.invoice_ids)],

            'context': "{'create': False}"
        }

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('membership.conversion') or _('New')
        request = super(MembershipConversion, self).create(vals)
        return request

class MembershipConversionLine(models.Model):
    _name = 'membership.conversion.line'

    conversion_id = fields.Many2one('membership.conversion')
    member_name = fields.Char(string='Member Name')
    membership_no = fields.Char(string='Membership No')
    membership_type = fields.Many2one('member.category', string='Membership Type')
    expiry = fields.Date(string='Membership Expiry')
