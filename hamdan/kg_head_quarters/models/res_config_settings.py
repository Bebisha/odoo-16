from odoo import fields, models, api
from ast import literal_eval


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    division_user = fields.Many2one("res.users")
    hr_user = fields.Many2one("res.users")
    it_user = fields.Many2one("res.users")
    payroll_user = fields.Many2one("res.users")
    property_user = fields.Many2one('res.users', string="Property User")
    purchase_user = fields.Many2one('res.users', string="Purchase User")
    ceo_user = fields.Many2one('res.users', string="CEO")
    vehicle_image = fields.Binary(string="Vehicle Image")
    probation_period = fields.Integer('Probation Period')
    buffer_period = fields.Integer(string="Tolerance Time for OT")
    loan_salary_rule_id = fields.Many2one('hr.salary.rule', string="Loan Salary Rule")
    advance_salary_rule_id = fields.Many2one('hr.salary.rule', string="Advance Salary's Salary Rule")
    gratuity_salary_rule_id = fields.Many2one('hr.salary.rule', string="Gratuity Salary Rule")
    leave_salary_rule_id = fields.Many2one('hr.salary.rule', string="Leave Salary Rule")
    ot_week_salary_rule_id = fields.Many2one('hr.salary.rule', string="OT week Salary Rule")
    ot_leave_day_salary_rule_id = fields.Many2one('hr.salary.rule', string="OT Dat Salary Rule")
    ot_night_salary_rule_id = fields.Many2one('hr.salary.rule', string="OT Night Salary Rule")
    adv_sal_rule_refund_id = fields.Many2one('hr.salary.rule', string="Advance Salary's Salary Rule Refund")
    leave_sal_rule_refund_id = fields.Many2one('hr.salary.rule', string="Leave Salary Rule Refund")
    gsm_sal_rule_id = fields.Many2one('hr.salary.rule', string="GSM Salary Rule")
    ticket_sal_rule_id = fields.Many2one('hr.salary.rule', string="Ticket Salary Rule")
    #Debit Credit Journal for LOan Request
    loan_cr_account_id = fields.Many2one('account.account',related='company_id.loan_cr_account_id',readonly=False, string="Credit Account")
    loan_deb_account_id = fields.Many2one('account.account',related='company_id.loan_deb_account_id',readonly=False,  string="Debit Account")
    loan_journal_id = fields.Many2one('account.journal', string="Journal",related='company_id.loan_journal_id',readonly=False,)
    # Debit Credit Journal for Advance Salary
    adv_cr_account_id = fields.Many2one('account.account', string="Credit Account",related='company_id.adv_cr_account_id',readonly=False)
    adv_deb_account_id = fields.Many2one('account.account', string="Debit Account",related='company_id.adv_deb_account_id',readonly=False)
    adv_journal_id = fields.Many2one('account.journal', string="Journal",related='company_id.adv_journal_id',readonly=False)
    # Debit Credit Journal for Settlement
    settlement_cr_account_id = fields.Many2one('account.account',related='company_id.settlement_cr_account_id', string="Credit Account",readonly=False)
    settlement_deb_account_id = fields.Many2one('account.account',related='company_id.settlement_deb_account_id', string="Debit Account",readonly=False)
    settlement_journal_id = fields.Many2one('account.journal',related='company_id.settlement_journal_id', string="Journal",readonly=False)
    # Debit Credit Journal for Workmen Compensation
    wc_cr_account_id = fields.Many2one('account.account',related='company_id.wc_cr_account_id', string="Credit Account",readonly=False)
    wc_deb_account_id = fields.Many2one('account.account',related='company_id.wc_deb_account_id', string="Debit Account",readonly=False)
    wc_journal_id = fields.Many2one('account.journal',related='company_id.wc_journal_id', string="Journal",readonly=False)
    employee_manager_id = fields.Many2one('hr.employee', string="Employee Manager")
    ot_leve_day_rate = fields.Monetary('OT Leave Day Rate',related='company_id.ot_leve_day_rate', currency_field='company_currency_id', readonly=False)
    ot_week_day_rate = fields.Monetary('OT week Day Rate',related='company_id.ot_week_day_rate', currency_field='company_currency_id', readonly=False)
    ot_night_rate = fields.Monetary('OT Night Rate',related='company_id.ot_night_rate', currency_field='company_currency_id', readonly=False)
    allow_probation_benefits = fields.Boolean(help='Allow employees to Take benefits like Loan,advance Salary, etc.. during Probation period",string="Probation Benefits',related='company_id.allow_probation_benefits', readonly=False)
    bonus_sal_rule_id = fields.Many2one('hr.salary.rule', string="Bonus Salary Rule")

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.division_user', int(self.division_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.hr_user', int(self.hr_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.it_user', int(self.it_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.payroll_user', int(self.payroll_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.property_user', int(self.property_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.purchase_user', int(self.purchase_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.ceo_user', int(self.ceo_user.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.vehicle_image', self.vehicle_image)
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.probation_period', self.probation_period)
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.buffer_period', self.buffer_period)
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.loan_salary_rule_id', int(self.loan_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.advance_salary_rule_id', int(self.advance_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.gratuity_salary_rule_id', int(self.gratuity_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.leave_salary_rule_id', int(self.leave_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.ot_week_salary_rule_id', int(self.ot_week_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.ot_leave_day_salary_rule_id', int(self.ot_leave_day_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.ot_night_salary_rule_id', int(self.ot_night_salary_rule_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.adv_sal_rule_refund_id', int(self.adv_sal_rule_refund_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.leave_sal_rule_refund_id', int(self.leave_sal_rule_refund_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.gsm_sal_rule_id', int(self.gsm_sal_rule_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.loan_cr_account_id', int(self.loan_cr_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.loan_deb_account_id', int(self.loan_deb_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.loan_journal_id', int(self.loan_journal_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.adv_cr_account_id', int(self.adv_cr_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.adv_deb_account_id', int(self.adv_deb_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.adv_journal_id', int(self.adv_journal_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.settlement_cr_account_id', int(self.settlement_cr_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.settlement_deb_account_id', int(self.settlement_deb_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.settlement_journal_id', int(self.settlement_journal_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.ticket_sal_rule_id', int(self.ticket_sal_rule_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.wc_cr_account_id', int(self.wc_cr_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.wc_deb_account_id', int(self.wc_deb_account_id.id))
        # self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.wc_journal_id', int(self.wc_journal_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.employee_manager_id', int(self.employee_manager_id.id))
        self.env['ir.config_parameter'].sudo().set_param('kg_head_quarters.bonus_sal_rule_id', int(self.bonus_sal_rule_id.id))

        return res

    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        get_param = self.env['ir.config_parameter'].sudo().get_param
        res['division_user'] = int(get_param('kg_head_quarters.division_user'))
        res['hr_user'] = int(get_param('kg_head_quarters.hr_user'))
        res['it_user'] = int(get_param('kg_head_quarters.it_user'))
        res['payroll_user'] = int(get_param('kg_head_quarters.payroll_user'))
        res['property_user'] = int(get_param('kg_head_quarters.property_user'))
        res['purchase_user'] = int(get_param('kg_head_quarters.purchase_user'))
        res['ceo_user'] = int(get_param('kg_head_quarters.ceo_user'))
        res['vehicle_image'] = get_param('kg_head_quarters.vehicle_image')
        res['probation_period'] = get_param('kg_head_quarters.probation_period')
        res['buffer_period'] = get_param('kg_head_quarters.buffer_period')
        res['loan_salary_rule_id'] = int(get_param('kg_head_quarters.loan_salary_rule_id'))
        res['advance_salary_rule_id'] = int(get_param('kg_head_quarters.advance_salary_rule_id'))
        res['gratuity_salary_rule_id'] = int(get_param('kg_head_quarters.gratuity_salary_rule_id'))
        res['leave_salary_rule_id'] = int(get_param('kg_head_quarters.leave_salary_rule_id'))
        res['ot_week_salary_rule_id'] = int(get_param('kg_head_quarters.ot_week_salary_rule_id'))
        res['ot_leave_day_salary_rule_id'] = int(get_param('kg_head_quarters.ot_leave_day_salary_rule_id'))
        res['ot_night_salary_rule_id'] = int(get_param('kg_head_quarters.ot_night_salary_rule_id'))
        res['adv_sal_rule_refund_id'] = int(get_param('kg_head_quarters.adv_sal_rule_refund_id'))
        res['leave_sal_rule_refund_id'] = int(get_param('kg_head_quarters.leave_sal_rule_refund_id'))
        res['gsm_sal_rule_id'] = int(get_param('kg_head_quarters.gsm_sal_rule_id'))
        # res['loan_cr_account_id'] = int(get_param('kg_head_quarters.loan_cr_account_id'))
        # res['loan_deb_account_id'] = int(get_param('kg_head_quarters.loan_deb_account_id'))
        # res['loan_journal_id'] = int(get_param('kg_head_quarters.loan_journal_id'))
        # res['adv_cr_account_id'] = int(get_param('kg_head_quarters.adv_cr_account_id'))
        # res['adv_deb_account_id'] = int(get_param('kg_head_quarters.adv_deb_account_id'))
        # res['adv_journal_id'] = int(get_param('kg_head_quarters.adv_journal_id'))
        # res['settlement_cr_account_id'] = int(get_param('kg_head_quarters.settlement_cr_account_id'))
        # res['settlement_deb_account_id'] = int(get_param('kg_head_quarters.settlement_deb_account_id'))
        # res['settlement_journal_id'] = int(get_param('kg_head_quarters.settlement_journal_id'))
        res['ticket_sal_rule_id'] = int(get_param('kg_head_quarters.ticket_sal_rule_id'))
        # res['wc_cr_account_id'] = int(get_param('kg_head_quarters.wc_cr_account_id'))
        # res['wc_deb_account_id'] = int(get_param('kg_head_quarters.wc_deb_account_id'))
        # res['wc_journal_id'] = int(get_param('kg_head_quarters.wc_journal_id'))
        res['employee_manager_id'] = int(get_param('kg_head_quarters.employee_manager_id'))
        res['bonus_sal_rule_id'] = int(get_param('kg_head_quarters.bonus_sal_rule_id'))
        return res

    @api.model
    def default_get(self, flds):
        result = super(ResConfigSettings, self).default_get(flds)
        loan_salary_rule = self.env.ref('kg_head_quarters.hr_rule_loan', raise_if_not_found=False)
        grat_salary_rule = self.env.ref('kg_head_quarters.hr_payslip_rule_gratuity', raise_if_not_found=False)
        adv_salary_rule = self.env.ref('kg_head_quarters.hr_payslip_rule_advance', raise_if_not_found=False)
        # leave_salary_rule = self.env.ref('kg_head_quarters.leave_salary_rule_id', raise_if_not_found=False)
        adv_salary_refund_rule = self.env.ref('kg_head_quarters.hr_payslip_rule_advance_refund', raise_if_not_found=False)
        leave_sal_rule_refund = self.env.ref('kg_head_quarters.hr_payslip_rule_leave_sal_refund', raise_if_not_found=False)
        rule_ot_leave = self.env.ref('kg_head_quarters.hr_payslip_rule_ot_leave', raise_if_not_found=False)
        rule_ot_week = self.env.ref('kg_head_quarters.hr_payslip_rule_ot_week', raise_if_not_found=False)
        rule_ot_night = self.env.ref('kg_head_quarters.hr_payslip_rule_ot_night', raise_if_not_found=False)
        salary_air_ticket_rule = self.env.ref('kg_head_quarters.salary_airticket_rule', raise_if_not_found=False)
        employee_bonus_rule = self.env.ref('kg_head_quarters.hr_payslip_rule_employee_bonus', raise_if_not_found=False)

        if loan_salary_rule:
            result['loan_salary_rule_id'] = loan_salary_rule.id
        if grat_salary_rule:
            result['gratuity_salary_rule_id'] = grat_salary_rule.id
        if adv_salary_rule:
            result['advance_salary_rule_id'] = adv_salary_rule.id
        # if leave_salary_rule:
        #     result['leave_salary_rule_id'] = leave_salary_rule.id
        # if adv_salary_refund_rule:
        #     result['ot_leave_day_salary_rule_id'] = adv_salary_refund_rule.id
        if adv_salary_refund_rule:
            result['adv_sal_rule_refund_id'] = adv_salary_refund_rule.id
        if leave_sal_rule_refund:
            result['leave_sal_rule_refund_id'] = leave_sal_rule_refund.id
        if rule_ot_leave:
            result['ot_leave_day_salary_rule_id'] = rule_ot_leave.id
        if rule_ot_week:
            result['ot_week_salary_rule_id'] = rule_ot_week.id
        if salary_air_ticket_rule:
            result['ticket_sal_rule_id'] = salary_air_ticket_rule.id
        if rule_ot_night:
            result['ot_night_salary_rule_id'] = rule_ot_night.id
        if employee_bonus_rule:
            result['bonus_sal_rule_id'] = employee_bonus_rule.id
        return result


class ResCompany(models.Model):
    _inherit = 'res.company'

    ot_leve_day_rate = fields.Monetary('OT Leave Day Rate',
                                       currency_field='currency_id', readonly=False)
    ot_week_day_rate = fields.Monetary('OT week Day Rate',
                                       currency_field='currency_id', readonly=False)
    ot_night_rate = fields.Monetary('OT Night Rate', currency_field='currency_id',
                                    readonly=False)


    loan_cr_account_id = fields.Many2one('account.account', string="Employee loan Credit Account")
    loan_deb_account_id = fields.Many2one('account.account', string="Employee loan Debit Account")
    loan_journal_id = fields.Many2one('account.journal', string="Employee loan Journal")
    # Debit Credit Journal for Advance Salary
    adv_cr_account_id = fields.Many2one('account.account', string="Employee Advance Salary Credit Account")
    adv_deb_account_id = fields.Many2one('account.account', string="Employee Advance Salary Debit Account")
    adv_journal_id = fields.Many2one('account.journal', string="Employee Advance Salary Journal")
    # Debit Credit Journal for Settlement
    settlement_cr_account_id = fields.Many2one('account.account', string="Employee Settlement Credit Account")
    settlement_deb_account_id = fields.Many2one('account.account', string="Employee Settlement Debit Account")
    settlement_journal_id = fields.Many2one('account.journal', string="Employee Settlement Journal")
    # Debit Credit Journal for Workmen Compensation
    wc_cr_account_id = fields.Many2one('account.account', string="Workmen Compensation Credit Account")
    wc_deb_account_id = fields.Many2one('account.account', string="Workmen Compensation Debit Account")
    wc_journal_id = fields.Many2one('account.journal', string="Workmen Compensation Journal")
    allow_probation_benefits = fields.Boolean(help = "Allow employees to Take benefits like Loan,advance Salary, etc.. during Probation period",string="Allow Benefits During Probation", readonly=False)
