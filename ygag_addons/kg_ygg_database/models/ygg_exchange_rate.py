from odoo import api, fields, models, _
from odoo.exceptions import UserError


class YggExchangeRate(models.Model):
    _name = 'ygg.exchange.rate'
    _rec_name = 'to_cur_id'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Exchange rate'

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("Database name")
    valid_time_start = fields.Datetime('Start Date')
    valid_time_end = fields.Datetime('Valid Time End')
    rate = fields.Float('Rate')
    buy_rate = fields.Float('Buy Rate(Per Unit)')
    sell_rate = fields.Float('Sell Rate(Per Unit)')
    from_cur_id = fields.Many2one('res.currency', string='Base Currency')
    to_cur_id = fields.Many2one('res.currency', string='Foreign Currency')

    @api.model
    def create(self, vals):
        res = super(YggExchangeRate, self).create(vals)
        all_companies = self.env['res.company'].sudo().search([])
        for com in all_companies:
            if res.from_cur_id == com.currency_id and com.currency_id != res.to_cur_id:
                exist_line = self.env['res.currency.rate'].sudo().search([('currency_id', '=', res.to_cur_id.id),
                                                                          ('company_id', '=', com.id),
                                                                          ('name', '=', res.valid_time_start.date())
                                                                          ])
                if exist_line:
                    exist_line.write({
                        'inverse_company_rate': res.sell_rate,
                        'company_id': com.id,
                        'per_unit_sell_rate': res.sell_rate,
                        'per_unit_buy_rate': res.buy_rate,
                        'sell_rate': res.sell_rate,
                        'buy_rate': res.buy_rate,
                    })
                else:
                    vals = [(0, 0, {
                        'name': res.valid_time_start.date(),
                        'company_id': com.id,
                        'inverse_company_rate': res.sell_rate,
                        'per_unit_sell_rate': res.sell_rate,
                        'per_unit_buy_rate': res.buy_rate,
                        'sell_rate': res.sell_rate,
                        'buy_rate': res.buy_rate,
                    })]
                    res.to_cur_id.sudo().write({'sell_rate_ids': vals})
        return res

    def write(self, vals):
        res = super(YggExchangeRate, self).write(vals)
        all_companies = self.env['res.company'].sudo().search([])
        for com in all_companies:
            if self.from_cur_id == com.currency_id and com.currency_id != self.to_cur_id:
                exist_line = self.env['res.currency.rate'].sudo().search([('currency_id', '=', self.to_cur_id.id),
                                                                          ('company_id', '=', com.id),
                                                                          ('name', '=', self.valid_time_start.date())
                                                                          ])
                if exist_line:
                    exist_line.sudo().write({
                        'inverse_company_rate': self.sell_rate,
                        'company_id': com.id,
                        'per_unit_sell_rate': self.sell_rate,
                        'per_unit_buy_rate': self.buy_rate,
                        'sell_rate': self.sell_rate,
                        'buy_rate': self.buy_rate,
                    })
                else:
                    vals = [(0, 0, {
                        'name': self.valid_time_start.date(),
                        'company_id': com.id,
                        'currency_id': self.to_cur_id.id,
                        'inverse_company_rate': self.sell_rate,
                        'per_unit_sell_rate': self.sell_rate,
                        'per_unit_buy_rate': self.buy_rate,
                        'sell_rate': self.sell_rate,
                        'buy_rate': self.buy_rate,
                    })]
                    self.to_cur_id.sudo().write({'sell_rate_ids': vals})
        return res

    def get_ygg_exchange_rate(self, from_currency, to_currency):
        """
        Returns exchange rate according to the from_currency and to_currency.
        """
        if isinstance(from_currency, str):
            from_currency = (
                self.env["res.currency"].search([("name", "=", from_currency)])
                .id
            )

        if isinstance(to_currency, str):
            to_currency = (
                self.env["res.currency"].search([("name", "=", to_currency)])
                .id
            )

        exchange_rec = self.search(
            [
                ("from_cur_id", "=", to_currency),
                ("to_cur_id", "=", from_currency)
            ],
            limit=1,
        )

        if not exchange_rec:
            raise UserError(_("No exchange rate found for this currency pair."))

        return exchange_rec.sell_rate
