from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = 'account.move'

    property_contract_id = fields.Many2one('property.contract', string="Property Contract", readonly=True)
    is_idemp_inv = fields.Boolean(string="IS Idemp Inv", default=False, copy=False)
    rental_status = fields.Selection([('current', 'Current'), ('cased', 'Legal Cased'), ('previous', 'Previous'), ],
                                     string='Rental Status', copy=False)
    # idemp_inv = fields.Char(string="Idemp Inv")


    def action_post(self):
        res = super(AccountMove, self).action_post()
        for rec in self:
            if rec.property_contract_id:
                move_id = rec.property_contract_id.account_line.filtered(lambda x: x.move_id.id == rec.id)
                move_id.write({
                    'kg_state': 'posted'
                })
        return res

    def button_draft(self):
        res = super(AccountMove, self).button_draft()
        for rec in self:
            if rec.property_contract_id:
                move_id = rec.property_contract_id.account_line.filtered(lambda x: x.move_id.id == rec.id)
                move_id.write({
                    'kg_state': 'draft'
                })
        return res

    def button_cancel(self):
        res = super(AccountMove, self).button_cancel()
        for rec in self:
            if rec.property_contract_id:
                move_id = rec.property_contract_id.account_line.filtered(lambda x: x.move_id.id == rec.id)
                move_id.write({
                    'kg_state': 'cancel'
                })
        return res

    def action_register_payment(self):
        res = super(AccountMove, self).action_register_payment()
        res['context'] = {
            'default_property_contract_id': self.property_contract_id.id
        }
        return res

    @api.model
    def confirm_property_contract_invoice(self):
        """This scheduled action is used to confirm invoices created from property contracts and It confirms the invoice
         when the due date is today."""
        today = fields.Date.today()
        invoices = self.env['account.move'].search(
            [('date', '=', today), ('state', '=', 'draft'), ('move_type', '=', 'out_invoice')])

        if invoices:
            for inv in invoices:
                inv_obj = self.env['account.move'].browse(inv.id)
                if inv_obj.property_contract_id:
                    inv_obj.action_post()
                    revenue_line = inv_obj.property_contract_id.account_line.filtered(lambda x: x.move_id == inv_obj)
                    revenue_line.kg_state = 'posted'

    # @api.depends('ref')
    # def _compute_is_idemp_inv(self):
    #     for rec in self:
    #         rec.is_idemp_inv = bool(rec.ref and 'Idemp Inv No.' in rec.ref)
