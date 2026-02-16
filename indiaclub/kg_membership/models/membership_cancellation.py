from datetime import date

from odoo import _, api, fields, models

class MembershipCancellation(models.Model):
    _name = 'membership.cancellation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # name = fields.Char(string='Member Name')
    name = fields.Char(string='Name', copy=False,
                       readonly=True, index=True, )
    member_id = fields.Many2one('member.registration')
    partner_id = fields.Many2one('res.partner',required=True,string='Member')
    member_type = fields.Many2one('member.category',string='Membership Category')
    membership_no = fields.Char(string='Membership No')
    date_joined = fields.Date(string='Date Joined')
    date_expiry = fields.Date(string='Card Expiry')
    date_today = fields.Date(string='Date',default=date.today())
    prepared_by = fields.Many2one('res.users',string='Prepared By',default=lambda self: self.env.user)
    closing_date = fields.Date(string='Cancellation Date',default=date.today())
    closing_reason = fields.Many2one('closing.reasons',string='Cancellation Reason')
    line_ids = fields.One2many('membership.cancellation.line','cancel_line_id')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('reject', 'Rejected'),
        ('paid', 'Paid'),
    ], string="States", required=True, tracking=True, default='draft')
    amount = fields.Integer(string='Amount to be Paid')
    remarks = fields.Char(string="Remarks")



    @api.onchange('partner_id')
    def onchange_membername(self):

        for rec in self:
            rec.line_ids = False
            rec.member_type= rec.partner_id.membership_type_id
            rec.membership_no = rec.partner_id.membership_no
            rec.date_joined = rec.partner_id.date_join
            rec.date_expiry = rec.partner_id.membership_validity
            member_vals = []

            for line in rec.partner_id.child_ids:
                member_vals.append(
                    (0, 0, {
                        'member_name': line.name,
                        'member_id': line,
                        # 'sur_name':line.surname,
                        'dependent_type':line.dependent_type,
                        'membership_num':line.membership_no,
                        # 'age':line.age,

                    }),
                )
            rec.line_ids = member_vals
            if rec.partner_id.is_dependent ==True:
                rec.date_joined = rec.partner_id.date_join
                rec.date_expiry = rec.partner_id.membership_validity

    def action_register_payment_1(self):
        return {
            'name': _('Register Payment'),
            'res_model': 'payment.register',
            'view_mode': 'form',
            'context': {'default_cancel_id':self.id,
                        'default_partner_id': self.partner_id.id,
                        'default_amount':self.amount,
                        },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    @api.model
    def get_website_values(self, member_type):
        if member_type:
            member_id = self.env['res.partner'].sudo().search([('id', '=', member_type)])
            dependents = []
            for dep in member_id.child_ids:
                dependents.append({
                                   'member_name': dep.name,
                                   'sur_name': dep.surname,
                                   'membership_num': dep.membership_no,
                                   'age': dep.age,
                                   'dependent_type': dep.dependent_type,
                                   })

            return { 'membership_category': member_id.membership_type_id.name,
                     'membership_category_id': member_id.membership_type_id.id,
                     'expiry_date':member_id.membership_validity,
                     'date_joined':member_id.date_join,
                     'membership_no':member_id.membership_no,
                     'dependent_lines': dependents}


    def get_payment(self):
        journal = self.env['account.move'].search([('cancel_id','=',self.id)])
        action = self.env.ref("account.action_move_journal_line").sudo().read()[0]
        action["domain"] = [('cancel_id', '=', self.id)]
        return action


    def action_confirm(self):
        if self.partner_id:
            for rec in self:
                dependent = rec.partner_id.child_ids
                user = self.env['res.users'].search(
                    [('partner_id', '=', self.partner_id.id), ('active', '=', True)], limit=1)
                if user:
                    user.active = False
                self.partner_id.write({'status': 'cancel'})

                for dependents in dependent:
                    dependents.write({'status': 'cancel'})
                self.env['kg.notification'].create({
                    'name': f"Membership Cancelled",
                    'type': 'user_noti',
                    'description': f"Dear {self.partner_id.name},\n\nYour membership (No. {self.partner_id.membership_no}) has been cancelled. If you have any questions, please contact our support team.\n\nThank you for being with us.",
                    'state': 'un_read',
                    'member_id': self.partner_id.id if self.partner_id else False,
                })

        return self.write({'state': 'confirm'})

    def action_cancel(self):
        return self.write({'state': 'reject'})

class MembershipCancellationLine(models.Model):
    _name = 'membership.cancellation.line'

    member_name = fields.Char(string='Member Name')
    sur_name = fields.Char(string='Surname')
    age = fields.Char(string='Age')
    membership_num= fields.Char(string='Membership No')
    dependent_type = fields.Char(string='Dependent Type')
    cancel_line_id = fields.Many2one('membership.cancellation')
    member_id = fields.Many2one('res.partner')
    dob = fields.Date(string='Dob')


