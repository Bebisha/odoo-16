from odoo import fields, models, _


class YggInterCompanyTrans(models.Model):
    _name = 'ygg.intercompany.trans'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Inter Company Transaction'
    _rec_name = 'company_id'

    company_id = fields.Many2one('res.company', string='Payable Company', required=True, readonly=True,
                                 default=lambda self: self.env.user.company_id)
    start_date = fields.Date("Start Date")
    end_date = fields.Date("End Date")
    state = fields.Selection(
        [('draft', 'Draft'), ('posted', 'Posted')], default='draft')
    cost_line_ids = fields.One2many('ygg.inter.cost.line', 'inter_trans_id', string="Cost Line")
    move_ids = fields.Many2many('account.move', copy=False)
    line_ids = fields.Many2many('orders.order.line')

    def action_compute(self):
        orders = self.env['ygg.orders.order'].sudo().search([]).filtered(
            lambda x: self.start_date <= x.created_on.date() <= self.end_date)
        non_entity_lines = orders.mapped('order_lines').filtered(
            lambda x: x.company_id and x.company_id.id != self.company_id.id)
        entities = non_entity_lines.mapped('company_id')
        values = []
        for c in list(set(entities)):
            entity_lines = non_entity_lines.filtered(lambda x: x.company_id.id == c.id)
            curencies = entity_lines.mapped('order_id.currency_id')
            for cu in list(set(curencies)):
                cur_lines = entity_lines.filtered(lambda x: x.order_id.currency_id.id == cu.id)
                retailers = cur_lines.mapped('retailer_id')
                for r in list(set(retailers)):
                    val = (0, 0, {
                        'vendor_id': r.id,
                        'company_id': c.id,
                        'currency_id': cu.id,
                        'cost': sum(cur_lines.mapped('sub_total'))
                    })
                    values.append(val)
        self.cost_line_ids.unlink()
        self.cost_line_ids = values

    def action_create_entry(self):
        vals = []
        for line in self.cost_line_ids:
            vals.append((0, 0, {
                'name': 'Product Cost',
                'partner_id': line.vendor_id.id,
                'account_id': line.vendor_id.get_currency_account('clearing'), #replaced control vendor,
                'debit': line.cost,
                'credit': 0.00,
                'currency_id': line.currency_id.id,
                'amount_currency': line.cost,
            }))

        vals.append((0, 0, {
            'name': 'Payable',
            'account_id': self.company_id.property_account_payable_id.id,
            'debit': 0.00,
            'credit': sum(self.cost_line_ids.mapped('cost')),
            'currency_id': self.env.company.currency_id.id,
            'amount_currency': -1 * sum(self.cost_line_ids.mapped('cost')),
        }))
        journal = self.company_id.inter_company_journal_id
        move = self.env['account.move'].create({
            'ref': 'Inter-Company Transfer entry',
            'move_type': 'entry',
            'is_ygg_entry': True,
            'is_intercompany': True,
            'currency_id': self.company_id.currency_id.id,
            'journal_id': journal.id,
            'date': fields.Date.today(),
            'line_ids': vals,
        })
        # move.action_post() #manual posting
        self.move_ids |= move

        #     INTER-COMPANY
        companies = self.cost_line_ids.mapped("company_id")
        for com in companies:
            com_lines = self.cost_line_ids.filtered(lambda x: x.company_id.id == com.id)
            int_vals = []
            for ln in com_lines:
                int_vals.append((0, 0, {
                    'name': ln.vendor_id.name,
                    'partner_id': ln.vendor_id.id,
                    'account_id': ln.vendor_id.with_company(com).get_currency_account('clearing'), #replaced control vendor,
                    'currency_id': ln.currency_id.id,
                    'price_unit': ln.cost,
                    'amount_currency': -1 * ln.cost,
                    'display_type': 'cogs',
                }))
            int_vals.append((0, 0, {
                'name': 'Received from ' + self.company_id.name,
                'account_id': com.sudo().property_account_receivables_id.id,
                'price_unit': sum(com_lines.mapped('cost')),
                'currency_id': com_lines[0].currency_id.id,
                'amount_currency': 1 * sum(com_lines.mapped('cost')),
                'display_type': 'cogs',
            }))
            journal = com.sudo().inter_company_journal_id

            inter_move = self.env['account.move'].with_user(com.intercompany_user_id).with_context(
                default_company_id=com.id).with_company(
                com).create({
                'ref': 'Inter-Company Transfer entry',
                'move_type': 'entry',
                'is_intercompany': True,
                'currency_id': com.currency_id.id,
                'journal_id': journal.id,
                'date': fields.Date.today(),
                'line_ids': int_vals,
            })
            # inter_move.action_post() #manual posting
        self.state = 'posted'

    def view_entry(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Inter-Company Transfer Entry',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.move_ids.ids)],
            'res_model': 'account.move',
            'context': "{'create': False}"
        }


class YggInterCostLine(models.Model):
    _name = 'ygg.inter.cost.line'

    vendor_id = fields.Many2one('res.partner', string='Vendor', domain="[('supplier_rank', '>', 0)]")
    company_id = fields.Many2one('res.company', string='Receivable Company')
    currency_id = fields.Many2one('res.currency', string='Currency')
    product_id = fields.Many2one('product.product', string='Product')
    inter_trans_id = fields.Many2one('ygg.intercompany.trans', string='Inter-Company Trans')
    cost = fields.Monetary('Cost')
