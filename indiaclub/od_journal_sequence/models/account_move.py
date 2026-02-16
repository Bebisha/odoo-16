# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AccountMove(models.Model):
    _inherit = "account.move"

    name = fields.Char(compute="_compute_name_by_sequence")

    @api.depends("state", "journal_id", "date")
    def _compute_name_by_sequence(self):
        for move in self:
            name = move.name or "/"
            if (
                    move.state == "posted"
                    and (not move.name or move.name == "/")
                    and move.journal_id
                    and move.journal_id.sequence_id
            ):
                fiscal_year = self.env['account.fiscal.year'].search([
                    ('date_from', '<=', move.date),
                    ('date_to', '>=', move.date),
                    ('company_id', '=', move.company_id.id)
                ], limit=1)
                if not fiscal_year:
                    raise ValidationError("Fiscal year is not configured")

                fiscal_year_name = f"{fiscal_year.date_from.year}-{fiscal_year.date_to.year}"
                month_name = move.date.strftime('%b').upper()

                # Check if invoice is linked to event
                if move.event_id and move.move_type == 'out_invoice':
                    # Get outlet name
                    outlet_name = move.event_id.hall_id[0].hall_code if move.event_id.hall_id and move.event_id.hall_id[0].hall_code else 'HALL'

                    seq = self.env['ir.sequence'].with_company(move.company_id).next_by_code(
                        'account.move.event') or '000'
                    name = f"FNB/{outlet_name}/{month_name}/{fiscal_year_name}/{seq}"
                else:
                    # Fallback: use regular journal-based sequence
                    if (
                            move.move_type in ("out_refund", "in_refund")
                            and move.journal_id.type in ("sale", "purchase")
                            and move.journal_id.refund_sequence
                            and move.journal_id.refund_sequence_id
                    ):
                        seq = move.journal_id.refund_sequence_id
                    else:
                        seq = move.journal_id.sequence_id

                    seq_number = seq.next_by_id(sequence_date=move.date)
                    name = f"{move.journal_id.code}/{month_name}/{fiscal_year_name}/{seq_number}"

            move.name = name

    def _constrains_date_sequence(self):
        return True
