from odoo import fields, models


class YggGiftTable(models.Model):
    _name = 'ygg.gift.table'
    _rec_name = 'ygag_gift_id'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Gift Table'

    ygag_gift_id = fields.Many2one('ygg.gifting.gift', string="Gifts")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("Database name")
    date_invoiced = fields.Datetime("Invoice Date")
    date_paid = fields.Datetime("Date Paid")
    date_added = fields.Datetime("Date Added")
    date_modified = fields.Datetime("Date Modified")
    corporate_id = fields.Many2one('res.partner', string="Corporate", domain="[('customer_rank', '>', 0)]")
    purchase_request_id = fields.Many2one('ygg.legacy.order', string="Legacy Order")
    reference_id = fields.Char("Reference")
    base_currency_id = fields.Many2one('res.currency', string="Base Currency")
    amount_in_base_currency = fields.Float("Amount in Base Currency")
    discounted_amount = fields.Float("Discounted Amount")
    discount_fixed = fields.Float("Discounted Fixed")
    brand_id = fields.Many2one(related="ygag_gift_id.brand_id")
    payment_ids = fields.Many2many('ygg.payment.table',)
    state = fields.Char()


class RewardsCorporateGift(models.Model):
    _name = 'rewards.corporate.gift'
    _rec_name = 'reference_id'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Rewards Corporate Gift'

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("Database Name")
    amount_in_aed = fields.Float("Amount")
    reference_id = fields.Char("Reference")
    brand_id = fields.Many2one("product.product", 'Brand')
    corporate_id = fields.Many2one("res.partner", 'Corporate')
    invoice_id = fields.Many2one("account.move", 'Invoice')

    def action_create_invoice(self):
        for gift in self.browse(self.env.context['active_ids']):
            invoice = self.env['account.move'].create({
                'partner_id': gift.corporate_id.id,
                'move_type': 'out_invoice',
                'is_ygg_entry': True,
                'l10n_in_gst_treatment': 'regular',
                'invoice_line_ids': [
                    (0, 0, {
                        'product_id': gift.brand_id.id,
                        'quantity': 1,
                        'tax_ids': False,
                        'price_unit': gift.amount_in_aed,

                    })
                ],
            })
            gift.invoice_id = invoice.id
            # gift.invoice_id.action_post() #manual posting
            topup = self.env['ygg.topup'].search([('reference_id', '=', gift.reference_id)])
            debit_move_dict = {}
            credit_move_dict = {}
            for line in gift.invoice_id:
                debit_move_dict[line.move_line_id.id] = line.inv_allocate_amount
            for line in topup.payment_id:
                credit_move_dict[line.move_line_id.id] = gift.amount_in_aed

            matching_list = topup.payment_id.get_matching_dict(debit_move_dict, credit_move_dict)

            for rec_val in matching_list:
                rec = self.env['account.partial.reconcile'].create(rec_val)

    def view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'view_mode': 'form',
            'res_id': self.invoice_id.id,
            'res_model': 'account.move',
            'context': "{'create': False}"
        }


