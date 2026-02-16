
from datetime import date, datetime

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, _
from odoo import http
from odoo.exceptions import ValidationError

class HrEmployeePrivate(models.Model):
    _inherit = "hr.employee"

    employee_type_new = fields.Selection([
        ('site', 'Site Staff'),
        ('office', 'Office Staff')], string="Staff Type", copy=False, tracking=True, default='site')
    employment_status = fields.Selection([
        ('probation', 'Probation'),
        ('confirmed', 'Confirmed')], string="Employment Status", copy=False, tracking=True,
        compute='compute_confirmation', store=True)
    employee_code = fields.Char("Staff ID", copy=False, tracking=True)
    designation = fields.Char("Designation", copy=False, tracking=True)
    is_allow = fields.Boolean("Is allow?", default=False, copy=False, help="Allow to take leave during probation")
    is_approve = fields.Boolean("Is Approve?", default=False, copy=False,
                                help="Allow to take leave during Current Year of join")
    asset_id = fields.Many2one('asset.master', string="Asset", copy=False, tracking=True)
    asset_code = fields.Char("Asset Code", related='asset_id.code', copy=False, tracking=True)
    confirmation_date = fields.Date("Probation Completion Date", copy=False, tracking=True,
                                    compute='compute_confirmation', store=True)
    attachment_ids = fields.One2many('employee.attachments', 'employee_id', copy=False)
    dependent_ids = fields.One2many('employee.dependents', 'employee_id', copy=False)
    allow_join_year_leave = fields.Boolean(default=False)
    last_vacation = fields.Date()
    prv_last_vacation = fields.Date()
    leave_due = fields.Float(compute='get_leave_due', store=True)
    normal_ot = fields.Float(string="Normal OT", compute='compute_hour', default=0.00)
    holiday_ot = fields.Float(string="Holiday OT", compute='compute_hour', default=0.00)
    passport_expiry = fields.Date(string="Passport Expiry")
    first_contract_date = fields.Date(compute='_compute_first_contract_date', groups=False, store=True)
    asset_count = fields.Integer(compute='_get_asset_count')
    employee_cars_count = fields.Integer(compute="_compute_employee_cars_count", string="Cars History",
                                         groups="fleet.fleet_group_manager")
    employee_current_car_count = fields.Integer(compute="_compute_employee_current_cars_count", string="Current Car",
                                                copy=False)

    def _compute_employee_current_cars_count(self):
        for rec in self:
            rec.employee_current_car_count = False
            rec.employee_current_car_count = self.env['fleet.vehicle'].search_count(
                [('driver_employee_id', '=', self.id)])

    def action_open_employee_current_cars(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "fleet.vehicle",
            "views": [[self.env.ref("fleet.fleet_vehicle_view_tree").id, "tree"],
                      [False, "form"]],
            "domain": [("driver_employee_id", "=", self.id)],
            "context": dict(self._context, default_driver_id=self.user_id.partner_id.id,
                            default_driver_employee_id=self.id),
            "name": "Current Car",
        }

    def _get_asset_count(self):
        for rec in self:
            ast = self.env['asset.history'].search([('employee_id', '=', rec.id)])
            rec.asset_count = len(ast)

    def action_open_asset(self):
        return {
            'name': 'Asset Log',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'asset.history',
            'context': {'default_employee_id': self.id},
            # 'search_default_partner_id': self.partner_id.id,
            'domain': [('employee_id', '=', self.id)],
            'target': 'current'
        }

    def compute_hour(self):
        for k in self:
            overtime = self.env['hr.overtime.attendance'].sudo().search([('employee_id', '=', k.id)])
            if overtime:
                Normal_ot = 0.00
                Holiday_ot = 0.00
                for i in overtime:
                    if i.overtime_type == 'normal':
                        Normal_ot += i.ot_hour
                    else:
                        Holiday_ot += i.ot_hour
                k.normal_ot = Normal_ot
                k.holiday_ot = Holiday_ot
            else:
                k.holiday_ot = 0.00
                k.normal_ot = 0.00

    @api.depends('last_vacation')
    def get_leave_due(self):
        for rec in self:
            if rec.last_vacation:
                days_diff = (date.today() - rec.last_vacation).days
                rec.leave_due = days_diff / 365 * 12 * 2.5
            else:
                rec.leave_due = 0

    @api.model
    def notify_customer_expiry_date(self):
        template_download_id = self.env.ref("kg_hrms.document_expiry_employee_notification")
        employee = self.env['hr.employee'].search([])
        # user_list = []
        # users = self.env['res.users'].search([])
        send_mail = True
        # for user in users:
        #     if user.has_group('kg_hrms.group_hr_executive') or user.has_group('hr.group_hr_manager') or user.has_group(
        #             'kg_hrms.group_general_manager'):
        #         user_list.append(user.partner_id.email)
        for emp in employee:
            att = []
            for line in emp.attachment_ids:
                if line.expiry < date.today():
                    att.append(line)
            if len(att) == 1:
                for rec in att:
                    subject_date = rec.expiry
                    coverting_subject_date = subject_date.strftime("%d/%m/%Y")
                    # action = self.env['ir.actions.act_window']._for_xml_id('documents.document_action')
                    # id = action['id']
                    # model = action['res_model']
                    # view = action['views'][0][1]
                    # employee_route = f'/web#action={id}&active_id={emp.id}&&model={model}&view_type={view}&cids{emp.id}'
                    subject_name = "Document " + str(rec.document_name) + " is expired on " + str(
                        coverting_subject_date)
                    mail_content = ("<strong>Dear " + str(emp.name) + " ,</strong>" + str(
                        "<br/><br/>" +
                        "This is to notify you that the document, referenced as <strong>" + rec.document_name + "</strong> , has expired on <br/>") + str(
                        coverting_subject_date) +
                                    ".<br/><br/>" +
                                    #     "<a href='" + http.request.env['ir.config_parameter'].sudo().get_param(
                                    # 'web.base.url') + employee_route + "'style='text-decoration: none;'>" +
                                    #     "<button style='background-color: #714b67; border-radius: 20px; height:28px; color:white; border: none; text-align: center;'>Document</button>" +
                                    #     "</a>" +
                                    "<br/><br/>" +
                                    "Kindly do the needful" +
                                    "<br/><br/>" +
                                    "Thanks " + str(emp.company_id.name)
                                    )
                    email_values = {
                        'email_from': emp.company_id.email,
                        'email_to': emp.work_email,
                        'subject': subject_name,
                        'body_html': mail_content,
                    }
                    if send_mail:
                        self.env['mail.template'].browse(template_download_id.id
                                                         ).send_mail(self.id, email_values=email_values,
                                                                     force_send=True)
            elif len(att) != 0 and len(att) > 1:
                att_data = []
                for line in emp.attachment_ids:
                    if line.expiry < date.today():
                        att_data.append(line.document_name)
                data_att = str(att_data)
                data_att = data_att.replace('[', '').replace(']', '').replace("'", '')
                subject_name = "Documents " + data_att + "  are expired"
                mail_content = "<strong>Dear " + str(emp.name) + " ;</strong>" + "<br/><br/>"
                mail_content += 'Following Employee documents are expired:'
                mail_content += ('<table style="width:30%; border-color: #333;" class="table table-bordered">'
                                 '<tr style="height:40px">'
                                 '<th style="font-weight: bold;text-align:center;font-size:16px">Document Name</th>'
                                 '<th style="font-weight: bold;text-align:center;font-size:16px">Expiry Date</th>'
                                 '</tr>' + "<br/><br/>")
                for data in att:
                    current_date = data.expiry
                    coverting_date = current_date.strftime("%d/%m/%Y")
                    mail_content += '<tr><td>' + data.document_name + '</td><td style="text-align:center">' + coverting_date + '</td></tr>'
                mail_content += '</table>' + "Kindly do the needful" + "<br/><br/>" + "Thanks " + str(
                    emp.company_id.name + ".")

                email_values = {
                    'email_from': emp.company_id.email,
                    'email_to': emp.work_email,
                    'subject': subject_name,
                    'body_html': mail_content,
                }
                if send_mail:
                    self.env['mail.template'].browse(template_download_id.id
                                                     ).send_mail(self.id, email_values=email_values,
                                                                 force_send=True)

    # @api.model
    # def notify_customer_expiry_date(self):
    #     template_download_id = self.env.ref("kg_hrms.document_expiry_employee_notification")
    #     employee = self.env['hr.employee'].search([])
    #     msg = '<p>Dear,</p>'
    #     msg += 'Folowing Employee documents are expired:\n\n'
    #     msg += '<table width=100%><tr><th width=30%>Employee</th><th width=70%>Documents</th></tr>'
    #     user_list = []
    #     users = self.env['res.users'].search([])
    #     send_mail = False
    #     for user in users:
    #         if user.has_group('kg_hrms.group_hr_executive') or user.has_group('hr.group_hr_manager') or user.has_group(
    #                 'kg_hrms.group_general_manager'):
    #             user_list.append(user.partner_id.email)
    #     for emp in employee:
    #         att = []
    #         for line in emp.attachment_ids:
    #             if line.expiry < date.today():
    #                 att.append(line.document_name)
    #         if len(att) > 0:
    #             send_mail = True
    #             msg += '<tr><td>' + str(emp.name) + '</td><td>' + str(','.join(att)) + '</td></tr>'
    #     msg += '</table>'
    #     email_values = {
    #         'email_to': str(','.join(user_list)),
    #         'body_html': msg,
    #     }
    #     if send_mail:
    #         _ = self.env['mail.template'].browse(template_download_id.id
    #                                              ).send_mail(self.id, email_values=email_values,
    #                                                          force_send=True)

    @api.model_create_multi
    def create(self, vals):
        res = super(HrEmployeePrivate, self).create(vals)
        if res:
            if res.asset_id:
                if res.asset_id.is_consume:
                    raise ValidationError(_("The Asset Already Consumed"))
                else:
                    res.asset_id.is_consume = True
        return res

    def write(self, vals):
        result = super(HrEmployeePrivate, self).write(vals)
        if self.asset_id:
            if self.asset_id.is_consume:
                raise ValidationError(_("The Asset Already Consumed"))
            else:
                self.asset_id.is_consume = True
        return result

    @api.depends('first_contract_date')
    def compute_confirmation(self):
        for rec in self:
            # Added for Employee Probation Confirmation
            current_date = date.today()
            if rec.first_contract_date:
                confirmation_date = rec.first_contract_date + relativedelta(days=-1, months=6)
            else:
                confirmation_date = current_date + relativedelta(days=-1, months=6)
            rec.confirmation_date = confirmation_date
            if rec.confirmation_date <= current_date:
                rec.employment_status = 'confirmed'
            else:
                rec.employment_status = 'probation'

    def allow_request(self):
        for rec in self:
            if not rec.is_allow:
                rec.is_allow = True

    def allow_approve(self):
        for rec in self:
            if not rec.is_approve:
                rec.is_approve = True
                rec.allow_join_year_leave = True

    def return_allow(self):
        for i in self:
            if i.is_allow:
                i.is_allow = False

    def return_approve(self):
        for i in self:
            if i.is_approve:
                i.is_approve = False
                i.allow_join_year_leave = False


class HrEmployeePublic(models.Model):
    _inherit = "hr.employee.public"

    employee_type_new = fields.Selection([
        ('site', 'Site Staff'),
        ('office', 'Office Staff')], string="Staff Type", copy=False, tracking=True, default='site')
    employment_status = fields.Selection([
        ('probation', 'Probation'),
        ('confirmed', 'Confirmed')], string="Employment Status", copy=False, tracking=True)
    employee_code = fields.Char("Staff ID", copy=False, tracking=True)
    designation = fields.Char("Designation", copy=False, tracking=True)
    is_allow = fields.Boolean("Is allow?", default=False, copy=False, help="Allow to take leave during probation")
    is_approve = fields.Boolean("Is Approve?", default=False, copy=False,
                                help="Allow to take leave during Current Year of join")
    confirmation_date = fields.Date("Probation Completion Date", copy=False, tracking=True, default=fields.date.today())
    is_approve = fields.Boolean("Is Approve?", default=False, copy=False,
                                help="Allow to take leave during Current Year of join")
    asset_id = fields.Many2one('asset.master', string="Asset", copy=False, tracking=True)
    asset_code = fields.Char("Asset Code", related='asset_id.code', copy=False, tracking=True)
    confirmation_date = fields.Date("Probation Completion Date", copy=False, tracking=True, store=True)
    attachment_ids = fields.One2many('employee.attachments', 'employee_id', copy=False)
    dependent_ids = fields.One2many('employee.dependents', 'employee_id', copy=False)
    allow_join_year_leave = fields.Boolean(default=False)
    last_vacation = fields.Date()
    prv_last_vacation = fields.Date()
    leave_due = fields.Float(compute='get_leave_due', store=True)
    normal_ot = fields.Float(string="Normal OT", compute='compute_hour', default=0.00)
    holiday_ot = fields.Float(string="Holiday OT", compute='compute_hour', default=0.00)
    passport_expiry = fields.Date(string="Passport Expiry")

    religion = fields.Selection([('islam','Islam'),('hindu','Hindu'),('christian','Christian'),('other','Other')])
    is_hajj_performed = fields.Boolean(default=False)
    # grade_id = fields.Many2one('hr.payroll.structure.type',related='contract_id.structure_type_id',)
    slip_ids = fields.One2many('hr.payslip', 'employee_id', string='Payslips', readonly=True, help="payslip")
    payslip_count = fields.Integer(compute='_compute_payslip_count', string='Payslip Count')

    def compute_hour(self):
        for k in self:
            overtime = self.env['hr.overtime.attendance'].sudo().search([('employee_id', '=', k.id)])
            if overtime:
                Normal_ot = 0.00
                Holiday_ot = 0.00
                for i in overtime:
                    if i.overtime_type == 'normal':
                        Normal_ot += i.ot_hour
                    else:
                        Holiday_ot += i.ot_hour
                k.normal_ot = Normal_ot
                k.holiday_ot = Holiday_ot
            else:
                k.holiday_ot = 0.00
                k.normal_ot = 0.00

    def _compute_payslip_count(self):

        payslip_data = self.env['hr.payslip'].sudo().read_group([('employee_id', 'in', self.ids)],
                                                                ['employee_id'], ['employee_id'])
        result = dict((data['employee_id'][0], data['employee_id_count']) for data in payslip_data)
        for employee in self:
            employee.payslip_count = result.get(employee.id, 0)


class EmployeeAttachments(models.Model):
    _name = 'employee.attachments'
    _description = 'Attach Documents Related to the Employee'
    employee_id = fields.Many2one('hr.employee', index=True, ondelete='cascade', required=True)
    document_name = fields.Char()
    expiry = fields.Date()
    doc_attachment_id = fields.Many2many('ir.attachment', 'doc_attach_rel', 'doc_id1', 'attach_id1',
                                         string=" Attachment", help='You can attach documents', copy=False)


class HrEmployeeAttachment(models.Model):
    _inherit = 'ir.attachment'
    doc_attach_rel = fields.Many2many('employee.attachments', 'doc_attachment_id', 'attach_id1', 'doc_id1',
                                      string="Attachment", invisible=1)


class EmployeeDependents(models.Model):
    _name = 'employee.dependents'
    _description = 'Employee Dependent Details'
    employee_id = fields.Many2one('hr.employee', index=True, ondelete='cascade', required=True)
    name = fields.Char()
    visa_expiry = fields.Date()
    insured = fields.Selection(
        string='Insured',
        selection=[('yes', 'Insured'),
                   ('no', 'Not Insured'), ],
        required=False, default='yes')
