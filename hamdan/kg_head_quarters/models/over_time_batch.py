from datetime import timedelta, datetime
from email.policy import default

from odoo import models, fields, api, _
from odoo.addons.test_impex.models import field
from odoo.tools.populate import compute
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError
import binascii
import tempfile
import xlrd
from odoo import models, fields, _
from odoo.exceptions import UserError
from odoo import fields, models, api
from datetime import timedelta
from datetime import date
from dateutil.relativedelta import relativedelta



class OverTimeBatch(models.Model):
    _name = 'overtime.batch'
    _description = 'Over Time Batch Request'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string="Name", default='New')
    start_date = fields.Date(default=lambda self: date.today().replace(day=1),string="Start Date",required=True)
    end_date = fields.Date(default=lambda self: (date.today().replace(day=1) + relativedelta(months=1, days=-1)),string="End Date",required=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date",
                                 tracking=True)
    ref = fields.Char(string="Reference", required=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)
    ot_line_ids = fields.One2many('overtime.request', 'ot_batch_id')
    company_id = fields.Many2one('res.company', 'Company', help="Company",
                                 default=lambda self: self.env.company)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        company = self.env.company
        for vals in vals_list:
            if company.real_estate:
                sequence_code = 'overtime.batch.seq.real'
            elif company.dunlop:
                sequence_code = 'overtime.batch.seq.dunlop'
            elif company.transport:
                sequence_code = 'overtime.batch.seq.transport'
            elif company.travel_tourism:
                sequence_code = 'overtime.batch.seq.travel_tourism'
            elif company.head_quarters:
                sequence_code = 'overtime.batch.seq.head_quarters'
            else:
                sequence_code = 'overtime.batch.seq'
            vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code)
        return super(OverTimeBatch, self).create(vals_list)

    def request(self):
        res = super(OverTimeBatch, self).request()
        for rec in self:
            if not rec.ot_line_ids:
                raise ValidationError(_("Please import OT before requesting approval."))
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()

    def approve(self):
        res = super(OverTimeBatch, self).approve()
        for rec in self:
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                rec.state = 'approve'
                for ot in rec.ot_line_ids:
                    ot.approve_ot()
        return res

    def cancel(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False
            for ot in rec.ot_line_ids:
                ot.cancel_ot()
            # rec.payroll_transaction_id.state = 'cancel'

    def import_ot(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'overtime.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_ot_id': self.id}
        }


class OverTimeBatchLine(models.Model):
    _name = 'overtime.batch.line'

    ot_batch_id = fields.Many2one('overtime.batch')
    name = fields.Char(string="Name", required=True)
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True)
    date = fields.Date(default=fields.Date.today(), string="Date", required=True)
    hours_worked = fields.Float('Hours', required=True)
    ref = fields.Char(string="Reference", required=True)
    type = fields.Selection([('week_days', 'Week Days'), ('leave_days', 'Leave Days')], string="OT Type", required=True)
    ot_id = fields.Many2one('overtime.request')
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True, related='ot_id.state',
        readonly=True, tracking=True, default='draft')


class OtWizard(models.TransientModel):
    _name = "overtime.wizard"

    file = fields.Binary(string="File", required=True)
    ot_id = fields.Many2one('overtime.batch')

    def import_ot_details(self):
        try:
            file_string = tempfile.NamedTemporaryFile(suffix=".xlsx")
            file_string.write(binascii.a2b_base64(self.file))
            book = xlrd.open_workbook(file_string.name)

        except:
            raise UserError(_("Please choose the .xlsx file"))
        from datetime import datetime, timedelta
        ot_type_mapping = {
            'Week Days': 'week_days',
            'Leave Days': 'leave_days',
            'Night' : 'night'
        }
        date_format = "%Y-%m-%d"
        for sheet in book.sheets():
            try:
                emp_obj = self.env['hr.employee'].sudo()
                line_vals = []
                base_date = datetime(1899, 12, 30)  # Excel's base date
                for row in range(sheet.nrows):
                    if row >= 1:
                        row_values = sheet.row_values(row)
                        emp = emp_obj.search([('employee_code', '=', row_values[0])],
                                             limit=1)
                        if not emp:
                            raise UserError(
                                _("No employee was found with code '%s' at row %s." % (
                                    row_values[0], row + 1)))

                        if isinstance(row_values[1], str):
                            try:
                                # Attempt to parse the date to check format
                                datetime.strptime(row_values[1], date_format)
                            except ValueError:
                                raise UserError(
                                    _("Invalid date format '%s' in row %s. Please use 'YYYY-MM-DD' format." % (
                                        row_values[1], row + 1)))
                        elif isinstance(row_values[1], float):
                            # Convert Excel float date to datetime
                            row_date = base_date + timedelta(days=row_values[1])
                            row_values[1] = row_date.date()
                        else:
                            raise UserError(
                                _("Invalid date type in row %s. Date must be in 'YYYY-MM-DD' format." % (row + 1))
                            )
                        if row_values[1] < self.ot_id.start_date or row_values[1] > self.ot_id.end_date:
                            raise ValidationError(
                                _("The date must fall within the overtime period at row %s." % (row + 1))
                            )
                        # Map the OT type from the Excel file to the internal code
                        ot_type_string = row_values[3]
                        ot_type = ot_type_mapping.get(ot_type_string)
                        # Validate OT type mapping
                        if ot_type is None:
                            raise UserError(
                                _("Invalid OT Type '%s' in row %s. Please use 'Week Days' or 'Leave Days'." % (
                                    ot_type_string, row + 1)))
                        if not row_values[2] or row_values[2] <= 0:
                            raise UserError(_("OT Hours must be greater than 0 in row %s." % (row + 1)))

                        line_vals.append((0, 0, {
                            'employee_id': emp.id,
                            'date': row_values[1],
                            'hours_worked': row_values[2],
                            'type': ot_type,
                            'effective_date': self.ot_id.effective_date,
                            'ref': self.ot_id.ref,
                        }))

                if line_vals:
                    self.ot_id.write({
                        'ot_line_ids': line_vals,
                    })

            except IndexError:
                pass
