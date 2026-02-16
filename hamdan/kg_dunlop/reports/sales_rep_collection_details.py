import datetime

from odoo import fields, models, _, api


class SalesRepCollectionDetails(models.TransientModel):
    _name = 'sales.rep.collection.details'

    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    sales_person_ids = fields.Many2many('res.users', 'sales_person_ids_rel', string="Sales Rep", required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    def pdf_report(self):
        import datetime
        end_date = self.end_date if self.end_date else datetime.datetime.today()
        start = self.start_date.strftime("%d-%b-%y").upper()
        end = end_date.strftime("%d-%b-%y").upper()
        start_date = self.start_date
        sales_person_ids = self.sales_person_ids
        company_logo = self.company_id.logo
        sales_rep_data = {}
        data = {
            'start': start,
            'end': end,
            'company_id': company_logo,
            'form': self.read()[0],
            'customers': [],
        }
        for sales_person in sales_person_ids:
            sales_orders = self.env['account.move'].search([
                ('state', '=', 'posted'),
                ('invoice_date', '>=', start_date),
                ('invoice_date', '<=', end_date),
                ('invoice_user_id', '=', sales_person.id),
                ('move_type', '=', 'out_invoice'),
                ('company_id', '=', self.env.company.id)

            ])

            sale_lst = []
            for sale in sales_orders:
                doc_date = sale.invoice_date.strftime("%d-%b-%y")
                doc_no = sale.name
                customer_name = sale.partner_id.name
                sales_amount = sale.amount_total
                collection = sales_amount - sale.amount_residual

                customer = {
                    'doc_date': doc_date,
                    'doc_no': doc_no,
                    'customer_name': customer_name,
                    'sales_amount': sales_amount,
                    'collection': collection,
                    'doc_ids': self.ids,
                }
                sale_lst.append(customer)

            if sales_person.name not in sales_rep_data:
                sales_rep_data[sales_person.name] = {'sales_rep': sales_person.name, 'customer': sale_lst}
            else:
                sales_rep_data[sales_person.name]['customer'].extend(sale_lst)

            pos_orders = self.env['pos.order'].sudo().search([
                ('state', '=', 'done'),
                ('date_order', '>=', start_date),
                ('date_order', '<=', end_date),
                ('user_id', '=', sales_person.id)
            ])

            sale_lst = []
            for pos_order in pos_orders:
                collection = pos_order.amount_total
                customer = {
                    'doc_date': pos_order.date_order.strftime("%d-%b-%y"),
                    'doc_no': pos_order.name,
                    'customer_name': pos_order.partner_id.name if pos_order.partner_id else False,
                    'sales_amount': pos_order.amount_paid,
                    'collection': collection,
                    'doc_ids': self.ids,
                }
                sale_lst.append(customer)

            if sales_person.name not in sales_rep_data:
                sales_rep_data[sales_person.name] = {'sales_rep': sales_person.name, 'customer': sale_lst}
            else:
                sales_rep_data[sales_person.name]['customer'].extend(sale_lst)

        data['customers'] = list(sales_rep_data.values())

        # data['customers'] = sorted(data['customers'], key=lambda x: (x['doc_date'], x['doc_no']))
        return self.env.ref('kg_dunlop.action_print_sales_rep_collection_report').report_action(None, data=data)
