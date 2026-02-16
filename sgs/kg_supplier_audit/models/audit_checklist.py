import tempfile
import binascii
import xlrd
from dateutil.relativedelta import relativedelta

from odoo import models, fields, _, api
from odoo.exceptions import UserError
from datetime import datetime


class AuditChecklistTemplate(models.Model):
    _name = 'audit.checklist.template'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name', required=True)
    partner_id = fields.Many2one("res.partner", string="Customer", domain="[('is_audit_customer', '=', True)]")
    date_from = fields.Date("From")
    date_to = fields.Date("To")
    checklist_line_ids = fields.One2many('audit.checklist.temp.line', 'checklist_temp_id')

    def action_import_lines(self):
        ctx = {
            'default_checklist_temp_id': self.id,
        }
        action = {
            'name': 'Import Checklist',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'sgs.import.xlsx',
            'context': ctx,
            'target': 'new'
        }
        return action


class AuditChecklistTempLine(models.Model):
    _name = 'audit.checklist.temp.line'

    checklist_temp_id = fields.Many2one('audit.checklist.template', string="Checklist Template")
    item = fields.Char("Item")
    name = fields.Text('Requirement Point', required=True)
    observations = fields.Text('Comments / Observations')
    non_conformity = fields.Text('Non Conformity')
    display_type = fields.Selection(
        selection=[
            ('line_section', "Section"),
            ('line_note', "Note"),
        ],
        default=False)
    is_ko = fields.Boolean("KO")


class AuditChecklist(models.Model):
    _name = 'audit.checklist'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name', required=True)
    date = fields.Date("Date")
    audit_id = fields.Many2one("supplier.audit", string="Supplier Audit", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Customer", domain="[('is_audit_customer', '=', True)]")
    template_id = fields.Many2one("audit.checklist.template", string="Checklist Template")
    checklist_line_ids = fields.One2many('audit.checklist.line', 'checklist_id')
    capa_line_ids = fields.One2many('audit.checklist.line', 'checklist_id', domain=[('meet_requirement', 'not in', ['A', 'NA', False]),('item', '!=', False), ('checklist_id.state', '!=', 'canceled')])
    supplier_ids = fields.Many2many('res.partner', compute="_compute_suppliers")
    supplier_id = fields.Many2one('res.partner', required=True, domain="[('id', 'in', supplier_ids)]")

    @api.onchange('partner_id', 'date')
    @api.depends('partner_id', 'date')
    def _domain_template_id(self):
        self.template_id = False
        template_ids = self.env['audit.checklist.template'].search([
            ('partner_id', '=', self.partner_id.id),
            ('date_from', '<=', self.date),
            ('date_to', '>=', self.date)
        ])
        return {'domain': {'template_id': [('id', 'in', template_ids.ids)]}}

    def _domain_product_id(self):
        domain = "product_tmpl_id and [('product_tmpl_id', '=', product_tmpl_id)] or []"
        if self.env.context.get('base_model_name') == 'product.template':
            domain = "[('product_tmpl_id', '=', parent.id)]"
        elif self.env.context.get('base_model_name') == 'product.product':
            domain = "[('product_tmpl_id', '=', parent.product_tmpl_id)]"
        return domain

    @api.onchange('partner_id')
    @api.depends('partner_id')
    def _compute_suppliers(self):
        for rec in self:
            suppliers = self.env['audit.cust.line'].search([('partner_id', '=', rec.partner_id.id)]).mapped(
                'supplier_id').ids
            rec.supplier_ids = suppliers

    state = fields.Selection([
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('canceled', 'Canceled')
    ], string='Status', default="new", readonly=True)

    @api.model_create_multi
    def create(self, vals):
        res = super(AuditChecklist, self).create(vals)
        if res.audit_id:
            checklist = res.audit_id.checklist_ids.filtered(lambda x : x.id != res.id and x.state != 'canceled')
            if checklist:
                raise UserError(_("You cannot create more than one active checklist against this audit"))
        return res

    def action_start_audit(self):
        self.state = 'in_progress'
        self.audit_id.action_audit_commencement()

    def object_url(self):
        return '/mail/view?model=%s&res_id=%s' % ('audit.checklist', self.id)

    def action_import_lines(self):
        ctx = {
            'default_checklist_id': self.id,
        }
        action = {
            'name': 'Import Checklist',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'sgs.import.xlsx',
            'context': ctx,
            'target': 'new'
        }
        return action

    @api.onchange('template_id')
    @api.depends('template_id')
    def _onchange_template_id(self):
        vals = []
        for temp in self.template_id.checklist_line_ids:
            vals.append((0, 0, {'item': temp.item,
                                'name': temp.name,
                                'is_ko': temp.is_ko,
                                'display_type': temp.display_type,
                                'observations': temp.observations,
                                'non_conformity': temp.non_conformity,
                                }))
        self.checklist_line_ids.unlink()
        self.update({'checklist_line_ids': vals})


class AuditChecklistLine(models.Model):
    _name = 'audit.checklist.line'

    checklist_id = fields.Many2one('audit.checklist', string="Checklist")
    audit_id = fields.Many2one(related="checklist_id.audit_id", string="Supplier Audit")
    item = fields.Char("Item")
    name = fields.Text('Requirement', required=True)
    observations = fields.Text('Comments / Observations')
    meet_requirement = fields.Selection(
        [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D'), ('Major', 'Critical'), ('NA', 'NA')], string="Rating")
    warnings = fields.Text('Technical Reviewer Comment')
    technical_status = fields.Selection(
        [('Approved', 'Approved'), ('Rejected', 'Rejected')], string="Technical Reviewer Status")
    display_type = fields.Selection(
        selection=[
            ('line_section', "Section"),
            ('line_note', "Note"),
        ],
        default=False)
    is_ko = fields.Boolean("KO")
    score = fields.Float("Score")

    #CAPA Lines

    non_conformity = fields.Text('Non Conformity')
    root_cause = fields.Text('Root Cause')
    corrective_action = fields.Text('Corrective Action')
    responsibility = fields.Char('Responsibility')
    date_implementation = fields.Char('Implementation Date')
    review_acceptance = fields.Text('Review & Acceptance')
    document = fields.Binary("Document", attachment=True)
    document_ids = fields.Many2many("ir.attachment", attachment=True)
    capa_status = fields.Selection(
        [('Approved', 'Approved'), ('Rejected', 'Rejected'), ], string="Auditor Status")

    @api.onchange('meet_requirement')
    @api.depends('meet_requirement')
    def _onchange_meet_requirement(self):
        if self.meet_requirement:
            if self.meet_requirement == 'A':
                self.score = self.env['ir.config_parameter'].sudo().get_param("kg_supplier_audit.score_a")
            elif self.meet_requirement == 'B':
                self.score = self.env['ir.config_parameter'].sudo().get_param("kg_supplier_audit.score_b")
            elif self.meet_requirement == 'C':
                self.score = self.env['ir.config_parameter'].sudo().get_param("kg_supplier_audit.score_c")
            elif self.meet_requirement == 'D':
                self.score = self.env['ir.config_parameter'].sudo().get_param("kg_supplier_audit.score_d")
            elif self.meet_requirement == 'Major':
                self.score = -20
            else:
                self.score = 0.00
        else:
            self.score = 0.00

    @api.model
    def view_capa_graph(self, audit_id):
        audit_obj = self.env['supplier.audit'].browse(int(audit_id))
        ratings = audit_obj.checklist_line_ids.mapped('meet_requirement')
        ratings = [rating for rating in ratings if rating is not False]
        datasets = []
        count = 0
        meet_requirement = []
        for r in ratings:
            if r == 'A':
                color = '#377B2B'
            elif r == 'B':
                color = '#7AC142'
            elif r == 'C':
                color = '#FDBB2F'
            elif r == 'D':
                color = '#F47A1F'
            elif r == 'Major':
                color = '#007CC3'
            else:
                color = '#00529B'
            datas = []
            for l in ratings:
                datas.append(0)
            rating_lines = audit_obj.checklist_line_ids.filtered(lambda x: x.meet_requirement == r)
            datas[count] = sum(rating_lines.mapped('score'))
            rating = r
            if r == 'Major':
                rating = 'Critical'
                meet_requirement.append('Critical')
            else:
                meet_requirement.append(r)

            datasets.append({
                'label': rating,
                'data': datas,
                'backgroundColor': color,
                'borderColor': color,
                'borderWidth': 1,
                'type': 'bar',
                'fill': False
            })
            count += 1
        return {
            'ratings': meet_requirement,
            'datasets': datasets,
        }

    @api.model
    def view_capa_pie(self, audit_id):
        audit_obj = self.env['supplier.audit'].browse(int(audit_id))
        ratings = ['A', 'B', 'C', 'D', 'Critical']
        numbers = []
        for r in ratings:
            if r != 'NA':
                if r == 'Critical':
                    r = 'Major'
                rating_lines = audit_obj.checklist_line_ids.filtered(lambda x: x.meet_requirement == r)
                numbers.append(len(rating_lines))
        return {
            'numbers': numbers,
            'ratings': ratings,
        }


class AssessmentResultLine(models.Model):
    _name = 'assessment.result.line'

    audit_id = fields.Many2one('supplier.audit', string="Supplier Audit", readonly=True)
    rating = fields.Char("Rating", readonly=True)
    number = fields.Integer("Number", readonly=True)
    score = fields.Float("Points", readonly=True)


class TsImportXlsx(models.Model):
    _name = 'sgs.import.xlsx'
    _description = "Import XLXS"

    file = fields.Binary(string="Upload File")
    file_name = fields.Char(string="File Name")
    checklist_id = fields.Many2one('audit.checklist', string="Checklist")
    checklist_temp_id = fields.Many2one('audit.checklist.template', string="Checklist Template")
    # attachment_id = fields.Many2one('ir.attachment', string='Sample Checklist Import Format', attachment=True,
    #                                 default=lambda self: self._get_employee_bylaw())
    # store_fname = fields.Char('Stored Filename')
    # datas = fields.Binary('Employee Bylaw', attachment=True, compute='_compute_datas')
    #
    # @api.depends('store_fname')
    # def _compute_datas(self):
    #     bin_size = self._context.get('bin_size')
    #     for attach in self:
    #         if attach.store_fname:
    #             attach.datas = self._file_read(attach.store_fname, bin_size)
    #         else:
    #             attach.datas = attach.attachment_id.datas
    #
    # @api.depends('attachment_id')
    # def _get_employee_bylaw(self):
    #     attachment = self.env.ref('kg_supplier_audit.sample_checklist_xlsx_att')
    #     return attachment

    def button_download_sample_file(self):
        url = str('/kg_supplier_audit/static/src/xls/sample Checklist Template.xlsx')
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'self', 'tag': 'reload', }

    def import_file(self):
        try:
            file_string = tempfile.NamedTemporaryFile(suffix=".xlsx")
            file_string.write(binascii.a2b_base64(self.file))
            book = xlrd.open_workbook(file_string.name)
            sheet1 = book.sheet_by_index(0)
        except:
            raise UserError(_("Please choose the .xlsx file"))

        startline = True
        data = []
        for i in range(sheet1.nrows):
            if startline:
                startline = False
            else:
                line = sheet1.row_values(i)
                vals = self._update_lines(line)
                data.append((0, 0, vals))
        if self.checklist_id:
            self.checklist_id.update({'checklist_line_ids': data})
        if self.checklist_temp_id:
            self.checklist_temp_id.update({'checklist_line_ids': data})

    def _update_lines(self, record):
        def get(index):
            return record[index] if len(record) > index and record[index] else ''

        if record and record[0] and len(record) > 1 and not record[1]:
            line_ids = {
                'name': record[0],
                'display_type': 'line_note',
            }
        elif not record or not record[0]:
            line_ids = {
                'name': record[1] if len(record) > 1 and record[1] else '',
                'display_type': 'line_section',
            }
        else:
            line_ids = {
                'item': get(0),
                'name': get(1),
                'is_ko': get(2),
                'observations': get(3),
                'non_conformity': get(4),
            }
        return line_ids

