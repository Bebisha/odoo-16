from odoo import models, fields, api
from odoo.addons.web.controllers.utils import clean_action


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    cheque_series = fields.Many2one('cheque.leaf', string="Cheque Book", domain=[('state', '=', 'confirm')])
    journal_type = fields.Boolean(string="Journal Type")
    cheque_leaf_no = fields.Many2one('cheque.leaf.line', string="Cheque No.", tracking=True)
    cheque_payee_name = fields.Char('Payee Name')
    vendor_name_id = fields.Many2one('res.partner', string="Vendor Name")
    cheque_transaction_date = fields.Date(string="Cheque Date")
    pdc_cdc = fields.Selection([('pdc', 'PDC'), ('cdc', 'CDC')], string="Check Type")
    is_open_cheque_leaf = fields.Boolean(string="Is Open Cheque")
    is_guarantee_cheque = fields.Boolean(string="Is Guarantee Cheque")
    is_vendor_prepayment = fields.Boolean(string="Vendor Prepayment", default=False)

    def _seek_for_lines(self):
        res = super(AccountPayment, self)._seek_for_lines()
        if self.is_vendor_prepayment:
            res[1].write({'account_id': self.journal_id.company_id.adv_account_creditors_id.id})
        return res

    @api.onchange('cheque_series')
    def _onchange_cheque_series(self):
        self.cheque_leaf_no = False
        available_cheque_leaf = []
        if self.cheque_series:
            available_cheque_leaf = self.cheque_series.cheque_leaf_line_ids.filtered(
                lambda x: x.status == 'draft' and x.cheque_leaf_line_id.state == 'confirm').ids
        return {
            'domain': {
                'cheque_leaf_no': [
                    ('id', 'in', available_cheque_leaf)
                ]
            }
        }

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id.display_name:
            self.cheque_payee_name = self.partner_id.name

    @api.onchange('journal_id')
    def _onchange_journal_id(self):
        for rec in self:
            if rec.journal_id:
                if rec.journal_id.type == 'bank':
                    self.journal_type = 1

    def action_post(self):
        res = super(AccountPayment, self).action_post()
        if self.cheque_leaf_no:
            self.cheque_leaf_no.status = 'issued'
            self.cheque_leaf_no.account_payment_id = self.id
        return res

    def action_cancel(self):
        res = super(AccountPayment, self).action_cancel()
        if self.cheque_leaf_no:
            self.cheque_leaf_no.status = 'cancel'
        return res

    def action_cheque_open(self):
        if self:
            if self.cheque_leaf_no:
                self.cheque_leaf_no.status = 'draft'
                self.is_open_cheque_leaf = True

    def update_cheque_leaf_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Update Cheque',
            'res_model': 'update.payment.cheque',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_account_payment_id': self.id,
                'default_current_cheque_leaf_id': self.cheque_leaf_no.id
            }
        }

    def action_matched_journal_entries(self):
        entry = self.move_id
        line = entry.line_ids.filtered(
            lambda l: l.account_id.account_type in ('asset_receivable', 'liability_payable'))
        if self.payment_type == 'outbound':
            ids = line.matched_credit_ids.credit_move_id.ids
        else:
            ids = line.matched_debit_ids.debit_move_id.ids
        action = self.env['ir.actions.act_window']._for_xml_id('account.action_account_moves_all_grouped_matching')
        action['domain'] = [('id', 'in', ids)]
        return clean_action(action, self.env)
