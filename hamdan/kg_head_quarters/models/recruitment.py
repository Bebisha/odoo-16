# -*- coding: utf-8 -*-


from odoo import models, fields, _, api
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import UserError
from datetime import date, datetime, timedelta


class RecruitmentInherit(models.Model):
    _name = 'hr.applicant'
    _inherit = ['hr.applicant', 'approval.mixin']

    mail_sent = fields.Boolean(string='Mail Sent', default=False)
    interview_count = fields.Integer(string='Interview Count', default=0)
    portal_user_id = fields.Many2one('res.users', string="Portal User")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    stage_report_ids = fields.One2many('hr.applicant.stage', 'application_id', ondelete="cascade",
                                       help="Used to keep Report stage for KPI: duration to track it")
    is_vc_approval_stage = fields.Boolean(related='stage_id.is_vc_approval_stage')
    is_req_for_approval = fields.Boolean(default=True)
    is_reject_stage = fields.Boolean(related='stage_id.is_rejected_stage')
    screening_source = fields.Char(string="Screening Source")
    qualification = fields.Char(string="Qualification")
    year_of_experience = fields.Float(string="year Of Experience")
    date_of_application = fields.Date(string="Date of Application")
    languages = fields.Char(string="Languages")
    country_id = fields.Many2one('res.country', string="Nationality")
    status = fields.Char(string="Status")
    date_of_birth = fields.Date(string="Date Of Birth")
    location = fields.Char(string="Current Location")


    def website_form_input_filter(self, request, values):
        res = super(RecruitmentInherit, self).website_form_input_filter(request, values)
        partner = self.env['res.partner'].sudo().search([('email', '=', values['email_from'])], limit=1)
        if partner:
            user = self.env['res.users'].sudo().search([('partner_id', '=', partner.id)], limit=1)
            if user:
                res['portal_user_id'] = user.id
        return res

    def _get_application_status(self):
        """Returns the status of the application"""
        if not self:
            return ''
        if self.mail_sent:
            return "Offer Letter Sent"
        elif self.interview_count > 0:
            if self.interview_count == 1:
                return "First Interview"
            elif self.interview_count == 2:
                return "Second Interview"
            elif self.interview_count == 3:
                return "Third Interview"
            elif self.interview_count == 4:
                return "Fourth Interview"
        elif self.interview_count == 0:
            return "No Interviews Yet"

    def create_interview_letter(self):
        """ Function for send interview call for applicants"""
        if self.is_done == False:
            raise UserError(_("Please get the Approval before Interview call"))
        mail_template = self.env.ref('kg_head_quarters.interview_letter_email')
        if mail_template:
            mail_template.with_context(is_reminder=True).send_mail(
                self.id,
                force_send=True,
                raise_exception=False,
            )
        self.interview_count = self.interview_count + 1

    def create_offer_letter(self):
        """ Function for create and send offer letter for applicant """
        if self.is_done == False:
            raise UserError(_("Please get the Approval before creating Offer Letter"))
        mail_template = self.env.ref('kg_head_quarters.offer_letter_email')
        if mail_template:
            mail_template.with_context(is_reminder=True).send_mail(
                self.id,
                force_send=True,
                raise_exception=False,
            )
        self.mail_sent = True

    @api.onchange('stage_id')
    def _onchange_stage_id(self):
        for rec in self:
            if rec._origin.stage_report_ids:
                last_stage = rec._origin.stage_report_ids[-1]
                last_stage.stage_closed_date = datetime.now()
                days_difference = last_stage.stage_closed_date - last_stage.stage_opened_date
                last_stage.number_of_days = days_difference.days if days_difference else False

            if rec.stage_id:
                batch_lines = []
                batch_lines.append((0, 0, {'stage_id': rec.stage_id.id,
                                           'stage_opened_date': datetime.now()}))
                rec.stage_report_ids = batch_lines

    def request_for_approval(self):
        self.is_req_for_approval = False

    def reject(self):
        res = super(RecruitmentInherit, self).reject()
        reject_stage = self.env['hr.recruitment.stage'].search([('is_rejected_stage', '=', True)], limit=1)
        self.stage_id = reject_stage.id
        self.is_req_for_approval = True
        return res

    def reject_applicant(self):
        reject_stage = self.env['hr.recruitment.stage'].search([('is_rejected_stage', '=', True)], limit=1)
        self.stage_id = reject_stage.id

    def approve(self):
        self.reset()
        res = super(RecruitmentInherit, self).approve()
        offer_letter_stage = self.env['hr.recruitment.stage'].search([('is_offer_letter_stage', '=', True)], limit=1)
        self.stage_id = offer_letter_stage.id
        self.is_req_for_approval = True
        return res


class HrApplicantStage(models.Model):
    _name = 'hr.applicant.stage'

    application_id = fields.Many2one('hr.applicant')

    stage_id = fields.Many2one('hr.recruitment.stage', string="Stage", required=True)
    stage_closed_date = fields.Datetime(string="Closed Date", )
    stage_opened_date = fields.Datetime(string="Opened Date")
    number_of_days = fields.Integer(string="Days Duration",
                                    help="Used to store the difference b/w stages opened date and close date")
