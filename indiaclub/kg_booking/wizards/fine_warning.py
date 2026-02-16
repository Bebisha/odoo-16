from odoo import models, fields, api


class InvoiceWarningWizard(models.TransientModel):
    _name = 'fine.warning'
    _description = 'Invoice Warning Wizard'

    message = fields.Text(string='Warning Message', readonly=True)
    invoice_id = fields.Many2one('account.move', "Invoice")

    def action_approve(self):
        self.invoice_id.is_fine = True

        penalty_product = self.env['ir.config_parameter'].sudo().get_param('penalty_product')
        prod = self.env['product.product'].browse(int(penalty_product))

        invoice = self.invoice_id

        # Step 1: Collect payments before removing partial reconciles
        payments = self.env['account.payment']
        if invoice.state == 'posted' and invoice.payment_state != 'not_paid':
            payments = (
                    invoice.line_ids.mapped('matched_credit_ids.credit_move_id.payment_id') |
                    invoice.line_ids.mapped('matched_debit_ids.debit_move_id.payment_id')
            ).filtered(lambda p: p)

            # Step 2: Remove partial reconciles using same method as JS
            for partial in invoice.line_ids.mapped('matched_credit_ids') | invoice.line_ids.mapped('matched_debit_ids'):
                invoice.js_remove_outstanding_partial(partial.id)

        # Step 3: If posted, revert to draft
        if invoice.state != 'draft':
            invoice.button_draft()

        # Step 4: Add penalty line
        invoice.write({
            'invoice_line_ids': [(0, 0, {
                'product_id': prod.id,
                'name': prod.name,
                'quantity': 1,
                'price_unit': 500,
            })]
        })

        # Step 5: Repost the invoice
        invoice.action_post()

        # Step 6: Reconcile payments with invoice (only destination account & not reconciled)
        for payment in payments:
            (payment.line_ids + invoice.line_ids).filtered(
                lambda line: line.account_id == payment.destination_account_id and not line.reconciled
            ).reconcile()
