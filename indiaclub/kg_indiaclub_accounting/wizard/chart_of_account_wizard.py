from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class ChartOfAccountWizard(models.TransientModel):
    """Chart Of Account wizard."""

    _name = 'chart.of.account.wizard'
    _description = 'Report Wizard'

    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')

    sort_by = fields.Selection([('account_no', 'Account No'), ('account_name', 'Account Name')], default='account_no',
                               string='Sort By')

    def button_chart_of_account_report(self):
        vals = []
        account_id = self.env['account.account'].search([])
        account_type_map = account_id.mapped('account_type')
        list_account_type = list(set(account_type_map))
        account_type = {}
        if self.sort_by == 'account_no':
            for acc in list_account_type:
                account_sec_id = self.env['account.account'].search([('account_type', '=', acc)],
                                                                    order='code asc')
                for rec in account_sec_id:
                    account_type = {'type': 'account',
                                    'account_type': dict(
                                        rec.fields_get(allfields=['account_type'])['account_type']['selection'])[
                                        rec.account_type],
                                    'lines': []
                                    }
                for data in account_sec_id:
                    code = data.code
                    name = data.name
                    update_date = data['__last_update']
                    update_by = data.write_uid.name
                    account_vals = {
                        'type': 'lines',
                        'code': code,
                        'name': name,
                        'update_by': update_by,
                        'update_by_date': update_date.date(),
                    }
                    account_type['lines'].append(account_vals)
                if account_type['lines']:
                    vals.append(account_type)

        if self.sort_by == 'account_name':
            for acc in list_account_type:
                account_sec_id = self.env['account.account'].search([('account_type', '=', acc)],
                                                                    order='name asc')
                for rec in account_sec_id:
                    account_type = {'type': 'account',
                                    'account_type': dict(
                                        rec.fields_get(allfields=['account_type'])['account_type']['selection'])[
                                        rec.account_type],
                                    'lines': []
                                    }
                for data in account_sec_id:
                    code = data.code
                    name = data.name
                    update_date = data['__last_update']
                    update_by = data.write_uid.name
                    account_vals = {
                        'type': 'lines',
                        'code': code,
                        'name': name,
                        'update_by': update_by,
                        'update_by_date': update_date.date(),
                    }
                    account_type['lines'].append(account_vals)
                if account_type['lines']:
                    vals.append(account_type)

        if not vals:
            raise UserError(_('No Data In This Date Range'))

        data = {
            'form_data': self.read()[0],
            'values': vals,
            'company_name': self.company_id.name,
            'sort_by': dict(self.fields_get(allfields=['sort_by'])['sort_by']['selection'])[self.sort_by],
        }
        return self.env.ref('kg_indiaclub_accounting.kg_action_chart_of_account_report').report_action(self, data=data)
