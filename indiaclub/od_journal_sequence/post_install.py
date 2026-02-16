# -*- coding: utf-8 -*-
from datetime import date

from odoo import SUPERUSER_ID, api


def create_journal_sequences(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    journals = env["account.journal"].with_context(active_test=False).search([])
    today_date = date.today()

    today_month = str(today_date.strftime("%b")).upper()

    for journal in journals:
        vals = {}
        journal_vals = {
            "code": journal.code,
            "name": journal.name,
            "company_id": journal.company_id.id,
            "today_month":today_month,
        }

        seq_vals = journal._prepare_sequence(journal_vals)
        vals["sequence_id"] = env["ir.sequence"].create(seq_vals).id
        if journal.type in ("sale", "purchase") and journal.refund_sequence:
            rseq_vals = journal._prepare_sequence(journal_vals, refund=True)
            vals["refund_sequence_id"] = env["ir.sequence"].create(rseq_vals).id
        journal.write(vals)
    return
