from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class PurchaseBillingWizard(models.TransientModel):
    _name = "purchase.billing.wizard"
    _description = "Milestone Billing Wizard"

    purchase_id = fields.Many2one("purchase.order")
    payment_type = fields.Selection([
        ('percent', 'Percentage'),
        ('amount', 'Amount'),
    ], default='percent', required=True)

    percentage = fields.Float("Percentage")
    amount = fields.Float("Amount", digits=(16, 8))

    line_ids = fields.One2many(
        "purchase.billing.wizard.line",
        "wizard_id",
        string="Bill Lines"
    )

    total_billing_amt = fields.Float("Total Billing Amount")
    already_billed = fields.Float("Already Billed Qty", compute="_compute_qty", digits=(16, 8))
    remaining_qty = fields.Float("Remaining Quantity", compute="_compute_qty", digits=(16, 8))
    total_billed_amount = fields.Float("Billed Untaxed Amount", compute="_compute_total_amount", digits=(16, 8))
    total_remaining_amount = fields.Float("Remaining Billed Amount", compute="_compute_total_amount", digits=(16, 8))

    @api.depends('line_ids')
    def _compute_total_amount(self):
        for wizard in self:
            wizard.total_billed_amount = sum(
                line.billed * line.unit_price for line in wizard.line_ids
            )
            wizard.total_remaining_amount = sum(
                line.remaining * line.unit_price for line in wizard.line_ids
            )

    @api.depends('line_ids')
    def _compute_qty(self):
        for wizard in self:
            wizard.already_billed = sum(wizard.line_ids.mapped('billed'))
            wizard.remaining_qty = sum(wizard.line_ids.mapped('remaining'))

    @api.onchange('percentage', 'amount', 'payment_type')
    def _onchange_billing(self):
        for wizard in self:

            total = 0.0

            for line in wizard.line_ids:
                po_line = line.purchase_order_line_id

                bill_qty = 0.0

                # -----------------------------
                # 1) PERCENTAGE BILLING
                # widget="percentage" → value in decimals (0.2 = 20%)
                # -----------------------------
                if wizard.payment_type == 'percent':
                    if wizard.percentage <= 0:
                        line.billing_qty = 0
                        continue

                    # Because percentage=0.20 means 20%
                    bill_amount = po_line.price_subtotal * wizard.percentage
                    bill_qty = bill_amount / (po_line.price_unit or 1)

                # -----------------------------
                # 2) AMOUNT BILLING
                # -----------------------------
                else:
                    if wizard.amount <= 0:
                        line.billing_qty = 0
                        continue

                    total_po = wizard.purchase_id.amount_untaxed or 1
                    ratio = po_line.price_subtotal / total_po
                    bill_amount = wizard.amount * ratio
                    bill_qty = bill_amount / (po_line.price_unit or 1)

                # -----------------------------
                # 3) PREVENT OVER-BILLING
                # -----------------------------
                remaining = po_line.product_qty - po_line.billed_qty  # Your custom billed qty
                bill_qty = min(bill_qty, remaining)

                line.billing_qty = bill_qty
                total += bill_amount

            wizard.total_billing_amt = total

    def action_create_bill(self):
        self.ensure_one()

        # ⛔ Prevent invoice creation if nothing is billed
        if all(line.billing_qty <= 0 for line in self.line_ids):
            raise ValidationError(_("There is nothing to bill"))

        invoice_lines = []
        for line in self.line_ids:
            if line.billing_qty <= 0:
                continue

            po_line = line.purchase_order_line_id

            # Additional safety: prevent over-billing
            if line.billing_qty > po_line.remaining_qty:
                raise ValidationError(_(
                    "Billing quantity cannot exceed remaining quantity for product: %s"
                ) % po_line.product_id.display_name)

            # Update billed qty
            po_line.write({
                'billed_qty': po_line.billed_qty + line.billing_qty
            })

            invoice_lines.append((0, 0, {
                'product_id': po_line.product_id.id,
                'name': po_line.name,
                'quantity': line.billing_qty,
                'price_unit': po_line.price_unit,
                'purchase_line_id': po_line.id,
            }))

        # Create invoice
        invoice = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.purchase_id.partner_id.id,
            'invoice_origin': self.purchase_id.name,
            'invoice_line_ids': invoice_lines,
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': invoice.id,
        }


class PurchaseBillingWizardLine(models.TransientModel):
    _name = "purchase.billing.wizard.line"
    _description = "Milestone Billing Wizard Line"

    wizard_id = fields.Many2one("purchase.billing.wizard")
    purchase_order_line_id = fields.Many2one("purchase.order.line", string="Bill Lines")

    quantity = fields.Float(related="purchase_order_line_id.product_qty")
    unit_price = fields.Float(related="purchase_order_line_id.price_unit")
    billed = fields.Float(related="purchase_order_line_id.qty_invoiced")
    remaining = fields.Float(related="purchase_order_line_id.remaining_qty")

    billing_qty = fields.Float("Billing Qty", digits=(16, 8))
