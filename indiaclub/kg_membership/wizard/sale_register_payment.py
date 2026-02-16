# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime


class PaymentRegister(models.TransientModel):
    _name = 'kg.payment.register'
    _description = 'Register Payment'


    partner_id = fields.Many2one('res.partner')
    amount =fields.Float(string='Amount')
    journal_id = fields.Many2one(
        comodel_name='account.journal',domain="[('type', 'in', ('bank', 'cash'))]"
        )
    payment_date = fields.Date(string="Payment Date", required=True,
                               default=fields.Date.context_today)
    # account_id = fields.Many2one('account.account',string='account')
    sale_id = fields.Many2one('sale.order')
    member_id = fields.Many2one('res.partner')
    state = fields.Selection([
        ('paid', 'Paid')],string='State')
    currency_id = fields.Many2one('res.currency')
    ref = fields.Char(string='Memo')



    def action_create_payment(self):

        payment = self.env['account.payment'].create({
            'amount': self.amount,
            'journal_id': self.journal_id.id,
            'partner_id': self.partner_id.id,
            'ref': self.sale_id.name,
            'sale_id':self.sale_id.id

        })
        payment.action_post()
        if self.sale_id.renewal_id:
            today = datetime.today()
            exp_date = datetime(today.year + 1, 3, 31).date()
            self.sale_id.partner_id.write({'membership_validity': exp_date, 'active': True, 'status': 'active'
                    })
            if self.sale_id.partner_id.membership_type_id.is_family:
                if self.sale_id.partner_id.child_ids:
                    for rec in self.sale_id.partner_id.child_ids:
                        age_year = rec.age
                        if int(age_year.split(' ')[0]) < 21 or (rec.dependent_type in ('wife', 'husband') and not rec.late):
                            rec.write({'active': True, 'status': 'active', 'membership_validity': exp_date})

            if self.sale_id.renewal_id.partner_ids:
                for partner in self.sale_id.renewal_id.partner_ids:
                    partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
        if self.sale_id.dep_renewal_id:
            print('dependentttttttt')
            today = datetime.today()
            exp_date = datetime(today.year + 1, 3, 31).date()
            # self.sale_id.partner_id.write({'membership_validity': exp_date, 'active': True, 'status': 'active'
            #         })

            existing_depents = self.sale_id.order_line.mapped('member_ids')
            print(existing_depents,'pppppppppppppp')

            if existing_depents:
                for partner in existing_depents:
                    partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
                # self.sale_id.dep_renewal_id.




        self.sale_id.action_confirm()