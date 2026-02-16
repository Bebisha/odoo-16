from datetime import timedelta

from odoo import fields, models,api,_


class HRDocument(models.Model):
    _name = 'hr.document'
    _description = 'Document'
    _rec_name = 'name'
    _inherit = 'mail.thread'

    name = fields.Char(string='Doc No.', required=True, copy=False, readonly=True, index=True,
                       default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string="Employee", default=lambda self: self.env.user.employee_id.id,
                                  help='Name of the employee for whom the request is creating')
    department_id = fields.Many2one('hr.department', string="Department", related='employee_id.department_id',)
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    doc_attachment_id = fields.Many2many('ir.attachment', 'doc_attach_rel',
                                         'doc_id', 'attach_id3',
                                         string="Attachment",
                                         help='You can attach the copy of your document',
                                         copy=False)
    issue_date = fields.Date(string='Issue Date', default=fields.datetime.now(),
                             help="Date of issue", copy=False)
    document_type = fields.Many2one('hr.document.type', string="Document Type",
                                    help="Document type",required=True)
    description = fields.Text(string='Description', copy=False,
                              help="Description")
    expiry_date = fields.Date(string='Expiry Date',
                              help="Date of expiry")
    before_days = fields.Integer(string="Days",
                                 help="How many number of days before to get the notification email")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = "Document: " + self.env['hr.employee'].browse(
                vals['employee_id']).name + " /" + self.env['hr.document.type'].browse(vals['document_type']).name
        return super(HRDocument, self).create(vals_list)

    def mail_reminder(self):
        """ Function for mail notification for the Doc Expiry"""
        doc = self.search([])
        for rec in doc:
            if rec.expiry_date:
                exp_date = rec.expiry_date - timedelta(days=rec.before_days)
                if fields.Date.today() == rec.expiry_date or fields.Date.today() >= exp_date:
                    mail_template = self.env.ref('kg_head_quarters.doc_letter_email')
                    if mail_template:
                        mail_template.with_context(is_reminder=True).send_mail(
                            rec.id,
                            force_send=True,
                            raise_exception=False,
                        )


class DocumentType(models.Model):
    _name = 'hr.document.type'
    _description = 'Document Type'

    name = fields.Char(string="Name", required=True, help="Name")