import base64
import io

from odoo import models, fields, api
from odoo.tools import image_data_uri


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    # def get_conversion_rate(self, currency):
    #     for rec in self:
    #         return rec.currency_id.rate * currency

    def rfq_comparison_report(self):
        vendors_lst = []
        grouped_lines = {}

        for rfq in self.alternative_po_ids:
            currency_val = rfq.currency_id.inverse_rate
            currency_rate = currency_val * (sum(rfq.order_line.mapped('rfq_comparison_sub_total')) + sum(
                rfq.order_line.mapped('rfq_comparison_tax_amount')))

            vendor = {'name': rfq.partner_id.name,
                      'vendor_id': rfq.partner_id.id,
                      'tax': round(currency_val * (sum(rfq.order_line.mapped('rfq_comparison_tax_amount'))),
                                   2),
                      'disc': round(currency_val * (sum(rfq.order_line.mapped('total_disc'))), 2),
                      'payment_term': rfq.payment_term_id.name,
                      'amount': round(currency_rate, 2),
                      # 'amount': rfq.amount_total,
                      'quot_no_date': rfq.vendor_reference_date,
                      'ref': rfq.partner_ref,
                      'remarks': rfq.description,
                      'delivery_date': rfq.date_planned.strftime('%Y-%m-%d')
                      }
            # 'amount': sum(rfq.order_line.mapped('total_amt')) + sum(
            #     rfq.order_line.mapped('rfq_comparison_tax_amount')) - sum(
            #     rfq.order_line.mapped('total_disc')),
            vendors_lst.append(vendor)
        alter_id = self.alternative_po_ids.mapped('order_line')
        product_ids = alter_id.mapped('product_id')
        low_price_order_line = []
        for product_id in product_ids:
            order_lines = alter_id.filtered(lambda x: x.product_id == product_id)
            order_vendor_lst = order_lines.mapped('partner_id').ids
            vendor_dtls = []
            for vendor in vendors_lst:
                for order_line in order_lines:
                    crncy_val = order_line.order_id.currency_id.inverse_rate
                    if vendor['vendor_id'] == order_line.partner_id.id:
                        if order_line.last_po_date:
                            last_po_date = order_line.last_po_date.date()
                        else:
                            last_po_date = False
                        vendor_dtls.append({
                            'vendor_id': order_line.order_id.partner_id.id,
                            'name': order_line.order_id.partner_id.name,
                            'item_spec': order_line.vendor_spec,
                            'offer_price': round(crncy_val * order_line.price_without_discount, 2),
                            'amount': round((order_line.pr_qty * order_line.price_without_discount) * crncy_val, 2),
                            'negotiated': round(order_line.price_unit * crncy_val, 2),
                            'last_po_price': order_line.po_price,
                            'last_po_date': last_po_date,
                            'state': order_line.state,
                            'qty': order_line.product_qty,
                            'product_id': order_line.product_id.id,
                            'least_amount': order_line.pr_qty * order_line.price_unit,
                            'is_choosed': order_line.is_choosed,
                            'is_lowest': False
                        })

                if vendor['vendor_id'] not in order_vendor_lst:
                    vendor_dtls.append({
                        'vendor_id': vendor['vendor_id'],
                        'name': vendor['name'],
                        'item_spec': '',
                        'offer_price': '',
                        'amount': '',
                        'negotiated': '',
                        'state': '',
                        'qty': '',
                        'product_id': '',
                    })

                grouped_lines[product_id.id] = [{
                    'prdct': product_id.name,
                    'qty': order_line.pr_qty,
                    'uom': order_line.product_id.uom_po_id.name,
                    'vendor_dtls': vendor_dtls,
                    'product_id': order_line.product_id.id
                }]

            if vendor_dtls:
                lowest_price_vendor = min(filter(lambda x: x['negotiated'] is not '', vendor_dtls),
                                          key=lambda x: x['negotiated'])
                lowest_price_vendor['is_lowest'] = True
                low_price_order_line.append({
                    'product_id': lowest_price_vendor['product_id'],
                    'offer_price': lowest_price_vendor['offer_price'],
                    'amount': lowest_price_vendor['least_amount'],
                    'negotiated': lowest_price_vendor['negotiated'],
                    'last_po_price': lowest_price_vendor['last_po_price'],
                    'last_po_date': lowest_price_vendor['last_po_date']
                })

        data = {
            'vendors': vendors_lst,
            'rfq_name': self.name,
            'purch_req_no': ', '.join(self.pr_requisition_ids.mapped('display_name')),
            'grouped_lines': grouped_lines,
            'logo': self.company_id.logo and image_data_uri(self.company_id.logo),
            'date': self.create_date,
            'low_price_order_line': low_price_order_line,
            'currency_decimal_places': self.env.company.currency_id.decimal_places
        }
        return self.env.ref('kg_reports.action_rfq_comparison_report').report_action(None, data=data)


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    total_amt = fields.Integer(compute='_compute_total_amt', help="qty*price_without_discount")
    pr_qty = fields.Float(string="PR Qty",
                          help="used to store qty, when we choose a PO line from alternative, Quantity become Zero, so we keep qty into this field")
    total_disc = fields.Integer(compute='_compute_total_disc', help="qty*discount")
    is_choosed = fields.Boolean(string="Is Choosed")

    @api.depends('pr_qty', 'price_without_discount')
    def _compute_total_amt(self):
        for rec in self:
            rec.total_amt = rec.pr_qty * rec.price_without_discount

    @api.depends('pr_qty', 'discount')
    def _compute_total_disc(self):
        for rec in self:
            rec.total_disc = rec.pr_qty * rec.discount

    def action_choose(self):
        result = super(PurchaseOrderLine, self).action_choose()
        for rec in self:
            rec.is_choosed = True
        return result
