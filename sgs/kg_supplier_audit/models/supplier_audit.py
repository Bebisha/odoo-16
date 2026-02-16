from odoo import api, fields, models, _
import uuid
import logging
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class SupplierAudit(models.Model):
    _name = 'supplier.audit'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id DESC'

    name = fields.Char('Name', copy=False,
                       readonly=True, index=True, default=lambda self: _('New'))
    # company details
    supplier_ids = fields.Many2many('res.partner', compute="_compute_suppliers")
    supplier_id = fields.Many2one('res.partner', required=True, domain="[('id', 'in', supplier_ids)]")
    pro_categ_ids = fields.Many2many('food.production.categ', string="Product category")
    manufacturing_activities = fields.Text('Manufacturing Activities')
    ven_supp_code = fields.Char('Vendor/Supplier Code')
    repre_user = fields.Char(string="Representative")
    tel_no = fields.Char("Telephone")
    email = fields.Char("Email")
    technical_reviewer = fields.Boolean("Technical Reviewer")
    technical_reviewer_id = fields.Many2one('res.users', 'Technical Reviewer')
    show_graph = fields.Boolean(related="partner_id.show_graph", string='Show Summary Graph')

    # Assessor details
    assessor_id = fields.Many2one('res.users', 'Assessor/Auditor', required=True)
    asse_tel_no = fields.Char("Telephone")
    asse_email = fields.Char("Email")
    street = fields.Char('Street')
    street2 = fields.Char('Street2')
    zip = fields.Char('Zip')
    city = fields.Char('City')
    state_id = fields.Many2one("res.country.state", string='State')
    country_id = fields.Many2one('res.country', string='Country')

    # Assessment Details & Checklist settings
    assessment_date = fields.Date("Date", required=True)
    assessment_duration = fields.Float("Duration(Hour)")
    assessment_scope = fields.Text("Scope")
    assessment_level = fields.Selection([('basic', 'Basic'), ('intermediate', 'Intermediate')], default="basic",
                                        required=True, string="Level")
    pass_mark = fields.Float("Pass Mark")
    total_score = fields.Float("Total Score", default=100, required=True, compute="compute_total_score")
    total_achieved = fields.Float("Total Achieved", default=100, required=True, compute="compute_total_score")
    score_out_of_100 = fields.Float("Total Score Achieved(%)", compute="compute_total_score")
    final_assessment = fields.Selection([('fail', 'FAIL'), ('pass', 'PASS')], required=True,
                                        string="Final Assessment", compute="_compute_final_assessment")

    capa_line_status = fields.Selection(
        [('not_approved', 'Not Approved'), ('partially', 'Partially Approved'), ('approved', 'Approved All'),
         ('rejected', 'Rejected')], string="CAPA Report Status", compute="_compute_capa_line_status")
    state = fields.Selection([
        ('draft', 'Audit'),
        ('audit_creation', 'Audit Creation'),
        ('schedule', 'Schedule Assessment'),
        ('audit_commencement', 'Audit Commencement'),
        ('submission', 'Report Submission'),
        ('supplier_submitted', 'Supplier Submitted'),
        ('technical', 'Technical Review'),
        ('final', 'Final Submission'),
        ('done', 'Done'),
        ('canceled', 'Canceled'),
    ], string='Status', default="draft", readonly=True, tracking=True)
    return_reason = fields.Text("Return Reason", copy=False)

    audit_status = fields.Selection([
        ('approved', 'Approved'),
        ('con_approved', 'Conditionally Approved '),
        ('failed', 'Audit Failed'),
    ], string='Audit Status', readonly=True, tracking=True, compute="_compute_audit_status")

    partner_id = fields.Many2one("res.partner", string="Customer", required=True,
                                 domain="[('is_audit_customer', '=', True)]")
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    access_token = fields.Char('Security Token', copy=False, compute="_portal_ensure_token", store=True)

    # Checklist Details
    checklist_ids = fields.Many2many('audit.checklist', compute="_compute_checklists")
    checklist_count = fields.Integer(compute='compute_count')

    # CAPA
    checklist_line_ids = fields.One2many('audit.checklist.line', 'audit_id', domain=[
        ('checklist_id.state', '!=',
         'canceled')])
    capa_line_ids = fields.One2many('audit.checklist.line', 'audit_id',
                                    domain=[('meet_requirement', 'not in', ['A', 'NA', False]), ('item', '!=', False),
                                            ('checklist_id.state', '!=', 'canceled')])
    assessment_result_line_ids = fields.One2many('assessment.result.line', 'audit_id', )
    technical_review = fields.Boolean('Technical Review', copy=False)

    @api.depends('checklist_line_ids', 'total_score')
    @api.onchange('checklist_line_ids', 'total_score')
    def compute_total_score(self):
        for rec in self:
            rec.total_score = len(rec.checklist_line_ids.filtered(lambda x: not x.display_type)) * 20
            rec.total_achieved = sum(rec.checklist_line_ids.mapped('score'))
            rec.score_out_of_100 = 0
            if rec.total_score:
                rec.score_out_of_100 = round(((rec.total_achieved/rec.total_score) * 100), 2)

    def get_section_wise_data(self):
        section_wise_data = []
        current_section = None
        for rec in self:
            for line in rec.checklist_line_ids:
                if line.display_type == 'line_section':
                    if current_section:
                        section_wise_data.append(current_section)
                    current_section = {'section': line.name, 'item_line': []}
                elif current_section is not None:
                    # if line.meet_requirement:
                    current_section['item_line'].append(line.id)
                else:
                    pass
        if current_section:
            section_wise_data.append(current_section)

        return section_wise_data

    def get_grade_section_wise_data(self):
        section_wise_data = []
        current_section = None
        for rec in self:
            for line in rec.checklist_line_ids:
                if line.display_type == 'line_section':
                    if current_section:
                        section_wise_data.append(current_section)
                    current_section = {'section': line.name, 'item_line': []}
                elif current_section is not None:
                    current_section['item_line'].append(line.id)
                else:
                    pass
        if current_section:
            section_wise_data.append(current_section)

        return section_wise_data

    @api.model
    def view_section_graph(self, audit_id):
        audit_obj = self.env['supplier.audit'].browse(int(audit_id))
        section_datas = audit_obj.get_section_wise_data()
        sections = []
        ratings = ['A', 'B', 'C', 'D', 'Critical', 'NA']
        section_grade_vals = []
        for r in ratings:
            grade_vals = {'grade': r,
                          'grade_count': []}

            for s in section_datas:
                if s['item_line']:
                    if r == 'Critical':
                        r = 'Major'
                    checklist_lines = self.env['audit.checklist.line'].browse(s['item_line'])
                    grade_lines = checklist_lines.filtered(lambda x: x.meet_requirement == r)
                    grade_vals['grade_count'].append(len(grade_lines))
            section_grade_vals.append(grade_vals)
        for s in section_datas:
            if s['item_line']:
                sections.append(s['section'])
        datasets = []
        count = 0
        for grade_val in section_grade_vals:
            colors = ["green", "yellow", "orange", "red", "black", "grey"]
            datasets.append({
                'label': grade_val['grade'],
                'data': grade_val['grade_count'],
                'backgroundColor': colors[count],
            })
            count += 1
        return {
            'section_vals': section_grade_vals,
            'labels': sections,
            'datasets': datasets,
        }

    @api.model
    def view_section_status(self, audit_id):
        audit_obj = self.env['supplier.audit'].browse(int(audit_id))
        section_datas = audit_obj.get_section_wise_data()
        section_vals = []
        for s in section_datas:
            if s['item_line']:
                checklist_lines = self.env['audit.checklist.line'].browse(s['item_line'])
                if all(x.meet_requirement == 'A' for x in checklist_lines):
                    val = {'section': s['section'],
                           'status': 'success'}
                    section_vals.append(val)
                elif any(x.meet_requirement in ['D', 'Major'] for x in checklist_lines):
                    val = {'section': s['section'],
                           'status': 'failed'}
                    section_vals.append(val)
                elif any(x.meet_requirement in ['B', 'C'] for x in checklist_lines):
                    val = {'section': s['section'],
                           'status': 'partial'}
                    section_vals.append(val)
                else:
                    val = {'section': s['section'],
                           'status': 'draft'}
                    section_vals.append(val)
        return {
            'section_vals': section_vals,
        }

    # @api.model
    # def view_grade_section_graph(self, audit_id):
    #     audit_obj = self.env['supplier.audit'].browse(int(audit_id))
    #     section_datas = audit_obj.get_grade_section_wise_data()
    #     sections = []
    #     labels = ['A', 'B', 'C', 'D', 'Critical']
    #     section_vals = []
    #     for s in section_datas:
    #         sections.append(s['section'])
    #         vals = {'section': s['section'],
    #                 'req_count': [0, 0, 0, 0, 0, 0]}
    #         checklist_lines = self.env['audit.checklist.line'].browse(s['item_line'])
    #         ratings = checklist_lines.mapped('meet_requirement')
    #         ratings = [rating for rating in ratings if rating is not False]
    #
    #         for r in ratings:
    #             if r != 'NA':
    #                 rating_lines = checklist_lines.filtered(lambda x: x.meet_requirement == r)
    #                 if r == 'A':
    #                     vals['req_count'][0] = sum(rating_lines.mapped('score'))
    #                 elif r == 'B':
    #                     vals['req_count'][1] = sum(rating_lines.mapped('score'))
    #                 elif r == 'C':
    #                     vals['req_count'][2] = sum(rating_lines.mapped('score'))
    #                 elif r == 'D':
    #                     vals['req_count'][3] = sum(rating_lines.mapped('score'))
    #                 elif r == 'Major':
    #                     vals['req_count'][4] = sum(rating_lines.mapped('score'))
    #                 else:
    #                     vals['req_count'][5] = sum(rating_lines.mapped('score'))
    #                 section_vals.append(vals)
    #     datasets = []
    #     count = 0
    #     for sec_val in section_vals:
    #         colors = ["#142d4c", "#385170", "#9fd3c7", "#53a8b6", "#79c2d0", "#f95959", "#ffb5b5", "#f70776", "#c3195d",
    #                   "#680747", "#141010", "#42b883", "#347474", "#35495e", "#ff7e67", "#cbf078", "#f8f398", "#f1b963",
    #                   "#e46161", "#1d1716", "#402a23", "#a55233", "#f3bc77", "#ff007b", "#ff5757", "#ff8585", "#260c1a",
    #                   "#f05d23", "#c5d86d", "#240041", "#900048", "#ff4057", "#ff8260", "#225763", "#41d8bf", "#2f89b3",
    #                   "#3b50b2", "#f7ec77", "#da5151", "#ed9f66", "#876464", "#2f1b41", "#9f1e49", "#fecd51", "#062925",
    #                   "#044a42", "#3a9188", "#b8e1dd", "#004a2f", "#002f35", "#ff6337", "#ffa323", "#ff004d", "#9d0b28",
    #                   "#5a082d", "#33030d", "#efbfc6", "#c22828", "#8a0f0f", "#3c0303", "#feceab", "#ff847c", "#eb4a5f",
    #                   "#2a363b", "#7fa998", "#f1f1b0", "#df8543", "#9d2503", "#2d5c7f", "#fff1a8", "#ff8f56", "#984a59",
    #                   "#e7759a", "#ffa35f", "#ba78cd", "#755da3", "#489cc1", "#74f6a7", "#43a680", "#236969", "#252525",
    #                   "#ff0000", "#af0404", "#414141", "#4b4a5a", "#a55540", "#e79a58", "#144c52", "#053220", "#d34c26",
    #                   "#f33535", "#33425b", "#29252c", "#681313", "#d25959", "#5c7658", "#e6d385", "#142d4c", "#385170",
    #                   "#9fd3c7", "#53a8b6", "#79c2d0", "#f95959", "#ffb5b5", "#f70776", "#c3195d", "#680747", "#141010",
    #                   "#42b883", "#347474", "#35495e", "#ff7e67", "#cbf078", "#f8f398", "#f1b963", "#e46161", "#1d1716",
    #                   "#402a23", "#a55233", "#f3bc77", "#ff007b", "#ff5757", "#ff8585", "#260c1a", "#f05d23", "#c5d86d",
    #                   "#240041", "#900048", "#ff4057", "#ff8260", "#225763", "#41d8bf", "#2f89b3", "#3b50b2", "#f7ec77",
    #                   "#da5151", "#ed9f66", "#876464", "#2f1b41", "#9f1e49", "#fecd51", "#062925", "#044a42", "#3a9188",
    #                   "#b8e1dd", "#004a2f", "#002f35", "#ff6337", "#ffa323", "#ff004d", "#9d0b28", "#5a082d", "#33030d",
    #                   "#efbfc6", "#c22828", "#8a0f0f", "#3c0303", "#feceab", "#ff847c", "#eb4a5f", "#2a363b", "#7fa998",
    #                   "#f1f1b0", "#df8543", "#9d2503", "#2d5c7f", "#fff1a8", "#ff8f56", "#984a59", "#e7759a", "#ffa35f",
    #                   "#ba78cd", "#755da3", "#489cc1", "#74f6a7", "#43a680", "#236969", "#252525", "#ff0000", "#af0404",
    #                   "#414141", "#4b4a5a", "#a55540", "#e79a58", "#144c52", "#053220", "#d34c26", "#f33535", "#33425b",
    #                   "#29252c", "#681313", "#d25959", "#5c7658", "#e6d385", "#144c52", "#053220", "#d34c26", "#f33535",
    #                   "#33425b", "#29252c", "#681313", "#d25959", "#5c7658", "#e6d385", "#142d4c", "#385170", "#9fd3c7",
    #                   "#53a8b6", "#79c2d0", "#f95959", "#ffb5b5", "#f70776", "#c3195d", "#680747", "#141010", "#42b883",
    #                   "#347474", "#35495e", "#ff7e67", "#cbf078", "#f8f398", "#f1b963", "#e46161", "#1d1716", "#402a23",
    #                   "#a55233", "#f3bc77", "#ff007b", "#ff5757", "#ff8585", "#260c1a", "#f05d23", "#c5d86d", "#240041",
    #                   "#900048", "#ff4057", "#ff8260", "#225763", "#41d8bf", "#2f89b3", "#3b50b2", "#f7ec77", "#da5151",
    #                   "#ed9f66", "#876464", "#2f1b41", "#9f1e49", "#fecd51", "#062925", "#044a42", "#3a9188", "#b8e1dd",
    #                   "#004a2f", "#002f35", "#ff6337", "#ffa323", "#ff004d", "#9d0b28", "#5a082d", "#33030d", "#efbfc6",
    #                   "#c22828", "#8a0f0f", "#3c0303", "#feceab", "#ff847c", "#eb4a5f", "#2a363b", "#7fa998", "#f1f1b0",
    #                   "#df8543", "#9d2503", "#2d5c7f", "#fff1a8", "#ff8f56", "#984a59", "#e7759a", "#ffa35f", "#ba78cd",
    #                   "#755da3", "#489cc1", "#74f6a7", "#43a680", "#236969", "#252525", "#ff0000", "#af0404", "#414141",
    #                   "#4b4a5a", "#a55540", "#e79a58", "#144c52", "#053220", "#d34c26", "#f33535", "#33425b", "#29252c",
    #                   "#681313", "#d25959", "#5c7658", "#e6d385"]
    #         datasets.append({
    #             'label': sec_val['section'],
    #             'data': sec_val['req_count'],
    #             'backgroundColor': colors[count],
    #         })
    #         count += 1
    #
    #     return {
    #         'sections': sections,
    #         'section_vals': section_vals,
    #         'labels': labels,
    #         'datasets': datasets,
    #     }

    @api.depends('capa_line_ids')
    def _compute_capa_line_status(self):
        for rec in self:
            if all(x.capa_status == 'Approved' for x in rec.capa_line_ids):
                rec.capa_line_status = 'approved'
            elif all(x.capa_status == 'Rejected' for x in rec.capa_line_ids):
                rec.capa_line_status = 'rejected'
            elif all(x.capa_status != 'Approved' for x in rec.capa_line_ids):
                rec.capa_line_status = 'not_approved'
            else:
                rec.capa_line_status = 'partially'

    @api.onchange('pass_mark', 'total_score', 'capa_line_ids')
    @api.depends('pass_mark', 'total_score', 'capa_line_ids')
    def _compute_final_assessment(self):
        if any(x.is_ko for x in self.capa_line_ids):
            self.final_assessment = 'fail'
        elif self.pass_mark:
            if self.total_achieved >= self.pass_mark:
                self.final_assessment = 'pass'
            else:
                self.final_assessment = 'fail'
        else:
            self.final_assessment = 'fail'

    @api.onchange('audit_status')
    @api.depends('audit_status')
    def _compute_audit_status(self):
        for rec in self:
            rec.audit_status = False

    def action_return_back(self):
        # self.state = 'supplier_submitted'
        return {
            'type': 'ir.actions.act_window',
            'name': 'Return Back Reason',
            'view_mode': 'form',
            'target': 'new',
            'res_model': 'audit.back.reason',
            'context': {'default_audit_id': self.id,
                        }
        }

    def get_audits(self, days, start):
        d = days
        no_days = self.numberOfDays(start.year, start.month)
        if d <= no_days:
            day_date = start.replace(day=d)
        else:
            day_date = False
        return self.env['supplier.audit'].search([('assessment_date', '=', day_date)])

    def numberOfDays(self, y, m):
        leap = 0
        if y % 400 == 0:
            leap = 1
        elif y % 100 == 0:
            leap = 0
        elif y % 4 == 0:
            leap = 1
        if m == 2:
            return 28 + leap
        list = [1, 3, 5, 7, 8, 10, 12]
        if m in list:
            return 31
        return 30

    @api.depends('access_token', 'partner_id')
    def _portal_ensure_token(self):
        """ Get the current record access token """
        for rec in self:
            if not rec.access_token:
                rec.sudo().write({'access_token': str(uuid.uuid4())})
            else:
                rec.access_token = rec.access_token

    # def get_portal_url(self):
    #     self.ensure_one()
    #     url = '/audit/capa?access_token=%s%s%s%s%s'% (self.partner_id.access_token)
    #     return url

    @api.onchange('assessor_id')
    @api.depends('assessor_id')
    def _onchange_assessor_id(self):
        self.asse_email = self.assessor_id.email
        self.company_id = self.assessor_id.company_id.id
        self.asse_tel_no = self.assessor_id.phone
        self.street = self.assessor_id.partner_id.street
        self.street2 = self.assessor_id.partner_id.street2
        self.zip = self.assessor_id.partner_id.zip
        self.city = self.assessor_id.partner_id.city
        self.state_id = self.assessor_id.partner_id.state_id.id
        self.country_id = self.assessor_id.partner_id.country_id.id

    @api.onchange('partner_id')
    @api.depends('partner_id')
    def _compute_suppliers(self):
        for rec in self:
            suppliers = self.env['audit.cust.line'].search([('supplier_id', '=', rec.partner_id.id)]).mapped(
                'partner_id').ids
            rec.supplier_ids = suppliers

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('supplier.audit') or _('New')
        res = super(SupplierAudit, self).create(vals)
        return res

    @api.depends('checklist_ids')
    def _compute_checklists(self):
        for rec in self:
            checklists = self.env['audit.checklist'].search([('audit_id', '=', rec.id)])
            rec.checklist_ids = checklists.ids

    def action_view_graph(self):
        ratings = ['A', 'B', 'C', 'D', 'Critical']
        number_vals = []
        for r in ratings:
            if r == 'Critical':
                r = 'Major'
            rating_lines = self.checklist_line_ids.filtered(lambda x: x.meet_requirement == r)
            number_vals.append(len(rating_lines))
        section_vals = self.view_section_status(self.id)
        return {
            'type': 'ir.actions.client',
            'name': 'Assessment Result',
            'tag': 'capa_report_graph',
            'target': 'new',
            'audit_id': self.id,
            'audit_name': self.name,
            'pass_mark': self.pass_mark,
            'number_vals': number_vals,
            'section_vals': section_vals,
            'final_assessment': 'PASS' if self.final_assessment == 'pass' else 'FAIL',
            'score_out_of_100': self.score_out_of_100,
        }

    # def action_view_graph(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'CAPA Report',
    #         'view_mode': 'graph',
    #         'res_model': 'audit.checklist.line',
    #         'domain': [('id', 'in', self.capa_line_ids.ids)],
    #         'target': 'new'
    #     }

    def get_checklist(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Checklist',
            'view_mode': 'tree,form',
            'res_model': 'audit.checklist',
            'domain': [('audit_id', '=', self.id)],
            'context': {'default_audit_id': self.id,
                        'default_date': self.assessment_date,
                        'default_partner_id': self.partner_id.id,
                        'default_supplier_id': self.supplier_id.id,
                        }
        }

    def compute_count(self):
        for record in self:
            record.checklist_count = len(record.checklist_ids)

    def action_audit_creation(self):
        self.state = 'audit_creation'
        self.activity_schedule('kg_supplier_audit.audit_notification', user_id=self.env.user.id,
                               note=f' The user {self.create_uid.name} has created Supplier Audit {self.name}.')
        audit_notification_activity2 = self.env.ref(
            'kg_supplier_audit.audit_draft')
        activity_12 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity2)
        activity_12.unlink()

        checklist = self.env['audit.checklist'].create({
            'name': self.name + ' - Checklist',
            'audit_id': self.id,
            'date': self.assessment_date,
            'partner_id': self.partner_id.id,
            'supplier_id': self.supplier_id.id,
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Checklist',
            'view_mode': 'form',
            'res_model': 'audit.checklist',
            'res_id': checklist.id,
        }

    def action_compute_score(self):
        ratings = self.checklist_line_ids.mapped('meet_requirement')
        ratings = [rating for rating in ratings if rating is not False]
        values = []
        for r in sorted(list(set(ratings))):
            if r != 'NA':
                rating_lines = self.checklist_line_ids.filtered(lambda x: x.meet_requirement == r)
                rating = r
                if r == 'Major':
                    rating = 'Critical'
                vals = (0, 0, {
                    'rating': 'Number of ' + rating + ' NC',
                    'number': len(rating_lines),
                    'score': sum(rating_lines.mapped('score'))
                })
                values.append(vals)
        self.assessment_result_line_ids.unlink()
        self.assessment_result_line_ids = values

    def action_schedule(self):
        self.state = 'schedule'
        checklist_obj = self.env['audit.checklist'].search([('audit_id', '=', self.id), ('state', '!=', 'canceled')],
                                                           limit=1)
        audit_notification_activity = self.env.ref(
            'kg_supplier_audit.audit_notification')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()

        checklist_obj.activity_schedule('kg_supplier_audit.audit_scheduled', user_id=self.assessor_id.id,
                                        date_deadline=self.assessment_date,
                                        note=f' The user {self.create_uid.name} has scheduled Supplier Audit {self.name}.')

        email_values = {
            'email_to': self.assessor_id.email,
            'email_from': self.env.user.email_formatted,
            'author_id': self.env.user.partner_id.id,
        }
        mail_template = self.env.ref('kg_supplier_audit.report_assessor_mail_template')
        mail_template.sudo().send_mail(checklist_obj.id, force_send=True, email_values=email_values)

    def action_audit_commencement(self):
        self.state = 'audit_commencement'
        # audit_notification_activity = self.env.ref(
        #     'kg_supplier_audit.audit_scheduled')
        # activity_1 = self.activity_ids.filtered(
        #     lambda l: l.activity_type_id == audit_notification_activity)
        # activity_1.unlink()
        #
        # self.activity_schedule('kg_supplier_audit.audit_commencement', user_id=self.env.user.id,
        #                        note=f' The user {self.create_uid.name} has submitted Supplier Audit {self.name}.')

    def send_capa_supplier(self):
        self.state = 'submission'
        self.activity_schedule('kg_supplier_audit.audit_submitted', user_id=self.env.user.id,
                               note=f' The user {self.create_uid.name} has submitted CAPA report of Supplier Audit({self.name}) .')
        email_values = {
            'email_to': self.supplier_id.email,
            'email_from': self.env.user.email_formatted,
            'author_id': self.env.user.partner_id.id,
        }
        mail_template = self.env.ref('kg_supplier_audit.report_submission_mail_template')
        mail_template.sudo().send_mail(self.id, force_send=True, email_values=email_values)

    def action_technical_review(self):
        self.state = 'technical'
        self.technical_review = True
        audit_notification_activity = self.env.ref(
            'kg_supplier_audit.audit_submitted')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()

        self.activity_schedule('kg_supplier_audit.audit_technical', user_id=self.env.user.id,
                               note=f' The user {self.create_uid.name} has send for technical review - Supplier Audit {self.name}.')
        email_values = {
            'email_to': self.technical_reviewer_id.email,
            'email_from': self.env.user.email_formatted,
            'author_id': self.env.user.partner_id.id,
        }
        mail_template = self.env.ref('kg_supplier_audit.report_technical_reviewer_mail_template')
        mail_template.sudo().send_mail(self.id, force_send=True, email_values=email_values)

    def action_final_submission(self):
        if not self.assessment_result_line_ids:
            raise UserError(_("Compute the score before submitting the final report"))
        self.state = 'final'
        audit_submitted_activity = self.env.ref('kg_supplier_audit.audit_submitted')
        submitted_activity = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_submitted_activity)
        submitted_activity.unlink()

        audit_notification_activity = self.env.ref('kg_supplier_audit.audit_technical')
        activity_1 = self.activity_ids.filtered(lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()

        self.activity_schedule('kg_supplier_audit.audit_final', user_id=self.env.user.id,
                               note=f' The user {self.create_uid.name} has send for final submission - Supplier Audit {self.name}.')

        emails = [self.supplier_id.email, self.partner_id.email]
        team_members = self.partner_id.child_ids.mapped('email')
        emails = emails + team_members
        email_to = ",".join(emails)

        email_values = {
            'email_to': email_to,
            'email_from': self.env.user.email_formatted,
            'author_id': self.env.user.partner_id.id,
        }
        mail_template = self.env.ref('kg_supplier_audit.report_final_report_submission_mail_template')
        mail_template.sudo().send_mail(self.id, force_send=True, email_values=email_values)

    def action_done(self):
        self.state = 'done'
        audit_notification_activity = self.env.ref(
            'kg_supplier_audit.audit_final')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()

        checklist_obj = self.env['audit.checklist'].search([('audit_id', '=', self.id), ('state', '!=', 'canceled')],
                                                           limit=1)
        checklist_obj.state = 'completed'
        capa_report_activity = self.env.ref(
            'kg_supplier_audit.audit_capa_report_submitted')
        capa_activity = checklist_obj.activity_ids.filtered(
            lambda l: l.activity_type_id == capa_report_activity)
        capa_activity.unlink()

        emails = [self.supplier_id.email, self.partner_id.email]

        email_to = ",".join(emails)

        email_values = {
            'email_to': email_to,
            'email_from': self.env.user.email_formatted,
            'author_id': self.env.user.partner_id.id,
        }
        mail_template = self.env.ref('kg_supplier_audit.action_done_mail_template')
        mail_template.sudo().send_mail(self.id, force_send=True, email_values=email_values)

    def object_url(self):
        return '/mail/view?model=%s&res_id=%s' % ('supplier.audit', self.id)

    def action_cancel(self):
        self.state = 'canceled'
        audit_notification_activity = self.env.ref(
            'kg_supplier_audit.audit_final')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()

        audit_notification_activity1 = self.env.ref(
            'kg_supplier_audit.audit_done')
        activity_11 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity1)
        activity_11.unlink()

        audit_notification_activity2 = self.env.ref(
            'kg_supplier_audit.audit_technical')
        activity_12 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity2)
        activity_12.unlink()

        audit_notification_activity3 = self.env.ref(
            'kg_supplier_audit.audit_submitted')
        activity_13 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity3)
        activity_13.unlink()

        audit_notification_activity4 = self.env.ref(
            'kg_supplier_audit.audit_scheduled')
        activity_14 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity4)
        activity_14.unlink()

        audit_notification_activity5 = self.env.ref(
            'kg_supplier_audit.audit_notification')
        activity_15 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity5)
        activity_15.unlink()

        audit_notification_activity6 = self.env.ref(
            'kg_supplier_audit.audit_draft')
        activity_16 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity6)
        activity_16.unlink()

        self.activity_schedule('kg_supplier_audit.audit_cancel', user_id=self.env.user.id,
                               note=f' The user {self.create_uid.name} has canceled the Supplier Audit {self.name}.')

    def action_audit(self):
        self.state = 'draft'
        audit_notification_activity = self.env.ref(
            'kg_supplier_audit.audit_cancel')
        activity_1 = self.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()
        self.activity_schedule('kg_supplier_audit.audit_draft', user_id=self.env.user.id,
                               note=f' The user {self.create_uid.name} has set to audit the Supplier Audit {self.name}.')


class AuditBackReason(models.TransientModel):
    _name = 'audit.back.reason'

    name = fields.Text("Reason", required=True)
    audit_id = fields.Many2one("supplier.audit")

    def action_return(self):
        self.audit_id.state = 'audit_commencement'
        self.audit_id.technical_review = True
        self.audit_id.return_reason = self.name
        self.audit_id.message_post(body=self.name)
        audit_submitted_activity = self.env.ref('kg_supplier_audit.audit_submitted')
        submitted_activity = self.audit_id.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_submitted_activity)
        submitted_activity.unlink()

        audit_notification_activity = self.env.ref('kg_supplier_audit.audit_technical')
        activity_1 = self.audit_id.activity_ids.filtered(lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()
        return {'type': 'ir.actions.act_window_close'}
