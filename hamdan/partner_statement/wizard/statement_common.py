# Copyright 2018 Graeme Gellatly
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models


class StatementCommon(models.AbstractModel):
    _name = "statement.common.wizard"
    _description = "Statement Reports Common Wizard"

    def get_default_partner_ids(self):
        if self._context.get('active_ids'):
            return len(self._context['active_ids'])
        else:
            return len(self.env['res.partner'].search([]).ids)

    name = fields.Char()
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )
    partners_ids = fields.Many2many('res.partner', string='Partner')
    date_previous = fields.Date()
    is_as_on_date = fields.Boolean("Reporting as on Date", default=True)
    date_start = fields.Date()
    date_end = fields.Date(required=True, default=fields.Date.context_today)
    show_aging_buckets = fields.Boolean(default=True)
    number_partner_ids = fields.Integer(
        default=get_default_partner_ids
    )
    filter_partners_non_due = fields.Boolean(
        string="Don't show partners with no due entries", default=True
    )
    filter_negative_balances = fields.Boolean("Exclude Negative Balances", default=True)

    aging_type = fields.Selection(
        [("days", "Age by Days"), ("months", "Age by Months")],
        string="Aging Method",
        default="days",
        required=True,
    )

    account_type = fields.Selection(
        [("asset_receivable", "Receivable"), ("liability_payable", "Payable")],
        default="asset_receivable",
    )
    salesperson_wise = fields.Boolean("Salesperson Wise Report", default=False)
    salesperson_id = fields.Many2one('res.users')
    is_purchase = fields.Boolean(default=False, string="Is Purchase")
    is_sale = fields.Boolean(default=False, string="Is Sale")


    @api.onchange('is_as_on_date')
    def onchange_start_date(self):
        if self.is_as_on_date:
            self.date_start = False

    #
    # @api.onchange("date_start")
    # def onchange_date_start(self):
    #     if self.date_start:
    #         self.date_previous = self.date_start + timedelta(days=-1)

    @api.onchange("aging_type")
    def onchange_aging_type(self):
        if self.aging_type == "months":
            self.date_end = fields.Date.context_today(self).replace(
                day=1
            ) - relativedelta(days=1)
        else:
            self.date_end = fields.Date.context_today(self)

    def get_default_partner_ids_report(self):
        if self._context.get('active_ids'):
            return self._context['active_ids']
        else:
            if self.partners_ids:
                return self.env['res.partner'].search([('id', 'in', self.partners_ids.ids)]).ids
            else:
                return self.env['res.partner'].search([]).ids

    def _prepare_statement(self):
        self.ensure_one()

        return {
            "date_end": self.date_end,
            "date_start": self.date_start,
            "date_previous": self.date_previous,
            "reporting_as_on_date": self.is_as_on_date,
            "company_id": self.company_id.id,
            "partner_ids": self.get_default_partner_ids_report(),
            "show_aging_buckets": self.show_aging_buckets,
            "filter_non_due_partners": self.filter_partners_non_due,
            "account_type": self.account_type,
            "aging_type": self.aging_type,
            "filter_negative_balances": self.filter_negative_balances,
            "salesperson_wise": self.salesperson_wise,
            "salesperson_id": self.salesperson_id.id,
        }

    def button_export_html(self):
        self.ensure_one()
        report_type = "qweb-html"
        return self._export(report_type)

    def button_export_pdf(self):
        self.ensure_one()
        report_type = "qweb-pdf"
        return self._export(report_type)

    def button_export_xlsx(self):
        self.ensure_one()
        report_type = "xlsx"
        return self._export(report_type)
