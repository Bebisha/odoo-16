from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SalesRegisterWizard(models.TransientModel):
    """Sales Register wizard."""

    _name = 'sales.register.report.wizard'
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    is_print = fields.Boolean(default=False)

    def _export(self, report_type):
        return self._print_report(report_type)

    def button_sales_register_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))
        else:
            self.is_print = True
            self.ensure_one()
            report_type = "qweb-pdf"
            return self._export(report_type)

    def _print_report(self, data):
        res = {}
        data = {
            'model': 'sales.register.report.wizard',
            'form': self.read()[0]
        }
        if self.is_print:
            return self.env.ref('kg_ultracare_sale.action_sales_register_report').with_context(
                landscape=False).report_action(self, data=data)
        else:
            return self.env.ref('kg_ultracare_sale.action_view_sales_register_report').with_context(
                landscape=False).report_action(self, data=data)

    def button_view_sales_register_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))
        else:
            self.ensure_one()
            report_type = "qweb-html"
            return self._export(report_type)
