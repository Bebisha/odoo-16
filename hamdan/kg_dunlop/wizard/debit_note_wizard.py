# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class DebitNote(models.TransientModel):
    _name = "debit.note.wizard"

    date_from = fields.Date("Date From", required=True)
    date_to = fields.Date("Date To", required=True)
    partner_id = fields.Many2one('res.partner', "Customer", required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')

    @api.onchange('date_from', 'date_to')
    def onchange_date(self):
        if (self.date_from and self.date_to) and (self.date_from > self.date_to):
            raise ValidationError("Choose a valid period")

    def print_debit_note_pdf(self):
        currency = 0
        debit = []
        category = []
        total = 0
        if self.partner_id:
            brand = self.env['fleet.vehicle.model.brand'].search([])
            for brands in brand:
                categorys = {}
                brand_total = 0
                invoice_id = self.env['account.move'].search(
                    [('invoice_date', '>', self.date_from), ('invoice_date', '<=', self.date_to),
                     ('partner_id', '=', self.partner_id.id), ('company_id', '=', self.company_id.id),
                     ('state', '=', 'posted')])
                for i in invoice_id:
                    if i.line_ids.sale_line_ids.order_id.partner_vehicle_id.brand_id.id == brands.id:
                        brand_total += sum(i.mapped('amount_total'))
                        total += sum(i.mapped('amount_total'))
                        debit_total = i.amount_total
                        brand_name = brands.name
                        currency = i.currency_id

                        debits = {
                            'date': i.invoice_date.strftime('%d.%m.%Y'),
                            'invoice_no': i.name,
                            'vehicle_no': i.line_ids.sale_line_ids.order_id.partner_vehicle_id.vehicle_num,
                            'lpo_reference': i.line_ids.sale_line_ids.order_id.lpo,
                            'vehicle_name': i.line_ids.sale_line_ids.order_id.partner_vehicle_id.name,
                            'amount': debit_total

                        }
                        debit.append(debits)
                        if brand_name not in categorys:
                            categorys = {
                                'brand': brand_name,
                                brands.name: {
                                },
                                'brand_total': brand_total,
                            }
                            category.append(categorys)

                        else:
                            categorys[brands.name] = brand_total
                            categorys['brand_total'] = brand_total

        # docs = self.env['debit.note.wizard'].browse(self.id)

        currency_id = self.currency_id
        amount_in_words = str(currency_id.amount_to_text(total)).upper()

        data = {
            'form': self.read()[0],
            'partner_id': self.partner_id,
            'street': self.partner_id.street,
            'street2': self.partner_id.street2,
            'city': self.partner_id.city,
            'state': self.partner_id.state_id.name,
            'country': self.partner_id.country_id.name,
            'customer_code': self.partner_id.customer_code,
            'category': category,
            'currency': currency,
            'amount_in_words': amount_in_words,
            'debit': debit,
            'doc_ids': self.ids,
            # 'docs': docs

        }
        return self.env.ref('kg_dunlop.action_print_debit_note').report_action(self, data=data)
