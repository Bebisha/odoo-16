from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import binascii
import tempfile
import xlrd
from datetime import datetime, timedelta


class ImportPayrollTransactionWizard(models.TransientModel):
    _name = 'import.payroll.transaction.wizard'

    file = fields.Binary(string="File", required=True)

    # The XLSX format must be like this:
    # Employee Employee Code Salary Rule Date Payroll Effective Date Amount Notes

    def import_pt_details(self):
        try:
            file_string = tempfile.NamedTemporaryFile(suffix=".xlsx")
            file_string.write(binascii.a2b_base64(self.file))
            book = xlrd.open_workbook(file_string.name)

        except:
            raise ValidationError(_("Please choose the .xlsx file"))

        company = self.env.company
        for sheet in book.sheets():
            try:
                emp_obj = self.env['hr.employee'].sudo()
                for row in range(sheet.nrows):
                    if row >= 1:
                        row_values = sheet.row_values(row)
                        emp = emp_obj.search([('employee_code', '=', row_values[0]),
                                              ('company_id', '=', company.id)],
                                             limit=1)
                        if not emp:
                            raise ValidationError(
                                _("No employee was found with with employee code '%s' at row %s." % (
                                     row_values[0], row + 1)))
                        allowed_rule = emp.mapped('contract_ids.salary_rule_ids.rule_type_id').filtered(
                            lambda rule: rule.category_id.code in ['DED', 'ALW'])
                        running_contract = emp.contract_ids.filtered(lambda x: x.state == 'open')
                        if not running_contract:
                            raise ValidationError(
                                _("The employee '%s' does not have a running contract." % emp.name))
                        pay_structure = running_contract.structure_type_id.default_struct_id
                        salary_rule = self.env['hr.salary.rule'].sudo().search(
                            [('name', '=', row_values[1]), ('struct_id', '=', pay_structure.id),
                             ])

                        if not salary_rule:
                            raise ValidationError(
                                _("No salary rule found with name '%s', structure '%s' at row %s.") % (
                                    row_values[1], pay_structure.name,  row + 1
                                )
                            )
                        # if salary_rule not in allowed_rule:
                        #     raise ValidationError(
                        #         _(" '%s' Have no salary Rule '%s' in Running contract at row %s" % (
                        #             emp.name,salary_rule.name , row + 1)))


                        row_values[2] = self.validate_and_convert_date(row_values[2], row, "Date")
                        row_values[3] = self.validate_and_convert_date(row_values[3], row, "Payroll Effective Date")
                        if not isinstance(row_values[4], (int, float)) or row_values[4] <= 0:
                            raise ValidationError(
                                _("Amount in row %s must be a positive number (greater than 0)." % (row + 1)))
                        if not row_values[5]:
                            raise ValidationError(_("No notes Found in row %s." % (row + 1)))

                        payroll_transaction = self.env['payroll.transaction'].create({'employee_id': emp.id,
                                                                                      'date': row_values[2],
                                                                                      'effective_date': row_values[3],
                                                                                      'salary_rule_id': salary_rule.id,
                                                                                      'amount': row_values[4],
                                                                                      'notes': row_values[5]})
                        # payroll_transaction.sudo().request()
                        # payroll_transaction.sudo().approve()

            except IndexError:
                pass
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def validate_and_convert_date(self, value, row, column_name):
        base_date = datetime(1899, 12, 30)
        date_format = "%Y-%m-%d"
        if isinstance(value, str):
            try:
                datetime.strptime(value, date_format)
            except ValueError:
                raise ValidationError(
                    _("Invalid date format for %s '%s' in row %s. Please use 'YYYY-MM-DD' format." % (
                        column_name, value, row + 1))
                )
        elif isinstance(value, float):
            value = (base_date + timedelta(days=value)).date()
        else:
            raise ValidationError(
                _("Invalid date type in row %s for %s. Date must be in 'YYYY-MM-DD' format." % (
                    row + 1, column_name))
            )
        return value
