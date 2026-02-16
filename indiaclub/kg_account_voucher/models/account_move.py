from odoo import models, fields


class AccountMove(models.Model):
    _inherit = "account.move"

    voucher_id = fields.Many2one("account.voucher.receipt", "Voucher")


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _create_reconciliation_partials(self):
        """create the partial reconciliation between all the records in self
        :return: A recordset of account.partial.reconcile.
        """
        data_list = []
        for line in self:
            if "reconcile_move_id" in self.env.context and line.move_id.id == self.env.context["reconcile_move_id"]:
                # TODO: convert amount based on currency
                amount_residual = self.env.context["paid_amount"]
                amount_residual_currency = self.env.context["paid_amount"]
            else:
                amount_residual = line.amount_residual
                amount_residual_currency = line.amount_residual_currency
            data_list.append(
                {
                    "record": line,
                    "balance": line.balance,
                    "amount_currency": line.amount_currency,
                    "amount_residual": amount_residual,
                    "amount_residual_currency": amount_residual_currency,
                    "company": line.company_id,
                    "currency": line.currency_id,
                    "date": line.date,
                    "reconciled": line.reconciled,
                }
            )
        partials_vals_list, exchange_data = self._prepare_reconciliation_partials(data_list)
        partials = self.env["account.partial.reconcile"].create(partials_vals_list)

        # ==== Create exchange difference moves ====
        for index, exchange_vals in exchange_data.items():
            partials[index].exchange_move_id = self._create_exchange_difference_move(exchange_vals)

        return partials
