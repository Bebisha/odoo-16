from odoo import models, fields, _, api
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta


class GsmDetails(models.Model):
    _name = "gsm.details"
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char('Name', default='New')
    line_ids = fields.One2many('gsm.details.line', 'line_id')
    deduct_ids = fields.One2many('salary.deduct.line', 'deduct_id')
    from_date = fields.Date('From')
    to_date = fields.Date('To')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Validate'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    remarks = fields.Char('Remarks', required=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date",
                                 Tracking=True)
    gsm_name = fields.Char('GSM Name')

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('gsm.details') or _('New')
        res = super(GsmDetails, self).create(vals)
        return res

    def import_gsm_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'gsm.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_gsm_id': self.id}
        }

    def request(self):
        res = super(GsmDetails, self).request()
        for rec in self:
            rec.state = 'validate'
            rec.is_req_for_approval = False
        return res

    def approve(self):
        res = super(GsmDetails, self).approve()
        for rec in self:
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                rec.state = 'approve'
                deduct_lines = []
                for exceeded in rec.line_ids.filtered(lambda x: x.is_exceeds_or_not == True):
                    exceeded_amount = exceeded.amount - exceeded.allowance
                    deduct_lines.append((0, 0, {
                        'employee_id': exceeded.employee_id.id,
                        'amount': exceeded_amount
                    }))
                rec.deduct_ids = deduct_lines
                gsm_sal_rule = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.gsm_sal_rule_id')
                if not gsm_sal_rule or gsm_sal_rule == '0':
                    raise ValidationError(_("Please configure a Salary Rule for GSM in the settings."))

                for gsm in rec.deduct_ids:
                    vals = {
                        'employee_id': gsm.employee_id.id,
                        'salary_rule_id': int(gsm_sal_rule),
                        'amount': gsm.amount,
                        'date': fields.date.today(),
                        'effective_date': rec.effective_date,
                        'notes': rec.remarks,
                        'state': 'approve',
                        'gsm_id': rec.id,
                        'ref': rec.name
                    }
                    payroll_transaction = self.env['payroll.transaction'].create(vals)
                    gsm.payroll_transaction_id = payroll_transaction.id

        return res

    def cancel_le(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False
            for gsm in rec.deduct_ids:
                gsm.payroll_transaction_id.cancel_pt()

    def reset_to_draft_le(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()


class GsmDetailsLine(models.Model):
    _name = "gsm.details.line"

    line_id = fields.Many2one('gsm.details')
    employee_id = fields.Many2one('hr.employee', required=True, string='Employee')
    gsm_no = fields.Integer('GSM No.')
    is_exceeds_or_not = fields.Boolean('Exceeds or not', default=False, compute='_compute_is_exceeds_or_not')
    amount = fields.Float('Amount')
    exceeding_amount = fields.Float('Exceeding Amount')
    gsm_number = fields.Char('GSM No.')
    allowance = fields.Float('Allowance', related='employee_id.usage_limit')

    @api.depends('allowance', 'amount')
    def _compute_is_exceeds_or_not(self):
        for rec in self:
            if rec.amount - rec.allowance > 0:
                rec.is_exceeds_or_not = True
            else:
                rec.is_exceeds_or_not = False


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def compute_sheet(self):
        for payslip in self:
            if payslip.contract_id.state == 'probation':
                probation_end_date = payslip.contract_id.date_start + timedelta(days=payslip.contract_id.probation_period)
                if probation_end_date < payslip.date_to:
                    raise ValidationError(_(
                        "The probation period for employee '%s' (Contract: '%s') ended on %s, but you are trying to generate a payslip "
                        "for a period beyond probation. The contract is still in probation status"
                    ) % (payslip.employee_id.name, payslip.contract_id.name, probation_end_date.strftime('%Y-%m-%d')))

        res = super(HrPayslip, self).compute_sheet()
        for record in self:
            # record.input_line_ids = False
            gsm = self.env['gsm.details'].search([('from_date', '=', record.date_from),
                                                  ('to_date', '=', record.date_to),
                                                  ])

            for rec in gsm.deduct_ids:
                if rec.employee_id.id == record.employee_id.id:
                    rec.related_payslip_id = record.id
                    # line_vals = []
                    # line_vals.append((0, 0, {
                    #     'input_type_id': 1,
                    #     'name': 'Deduction from GSM Bildddl',
                    #     'amount': rec.amount
                    # }))
                    # record.write({
                    #     'input_line_ids': line_vals,
                    # })

        return res


class SalaryDeductLine(models.Model):
    _name = "salary.deduct.line"

    deduct_id = fields.Many2one('gsm.details')
    employee_id = fields.Many2one('hr.employee', 'Employee')
    amount = fields.Float('Amount')
    related_payslip_id = fields.Many2one('hr.payslip')
    payroll_transaction_id = fields.Many2one('payroll.transaction', 'Payroll Transaction')

