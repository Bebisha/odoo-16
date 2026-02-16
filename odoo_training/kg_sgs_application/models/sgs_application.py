# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from datetime import datetime, timedelta



class SgsApplication(models.Model):
    _name = 'sgs.application'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Application"

    name = fields.Char(string='Name', copy=False, readonly=True, index=True, default=lambda self: _('New'))
    name_bool =  fields.Boolean(default=False)
    sequence = fields.Char('sequence')
    partner_id = fields.Many2one('res.partner', 'Company', required=True,domain="[('is_company','=',True)]")
    attention_ids = fields.Many2many('res.partner', string='Attention', domain="[('parent_id', '=', partner_id)]")
    service_type = fields.Selection([
        ('ecas', "ECAS"),
        ('eqm', "EQM")], required=True)
    state = fields.Selection(
        [('draft', 'Draft'),
         ('assigned', 'Assigned To CE'),
         ('send_back', 'Send Back To Client '),
         ('action_done', 'Corrective Actions Done'),
         ('wait', 'Checklist Submitted'),
         ('sent_sce', 'Checklist Approved'),
         ('payment_done', 'Payment Done'),
         ('pending', 'Pending Certificate'),
         ('completed', 'Completed'),
         ('rejected', 'Rejected'),
         ],
        default='draft', tracking=True
    )
    section_id = fields.Many2one('sgs.section', 'Sections', required=True)
    product_category_id = fields.Many2one('sgs.product.category', 'Product Category', required=True)
    sub_category_id = fields.Many2one('sgs.sub.category', 'Sub Category', required=True)
    user_id = fields.Many2one('res.users',string="User",default=lambda self: self.env.user)

    # product_ids = fields.Many2many('sgs.product', string='Product', required=True)
    engineer_id = fields.Many2one('res.users', 'Conformity Engineer')
    senior_engineer_id = fields.Many2one('res.users', 'Senior Conformity Engineer')
    product_ids = fields.One2many('sgs.product','application_id')
    attachment_ids = fields.Many2many('ir.attachment', string='Documents')
    document_ids = fields.Many2many('ir.attachment','rel_attachment_ids', string='Import Checklist', store=True)
    evaluation_id = fields.Many2one('sgs.evaluation','Checklist Template')
    remarks = fields.Text('Remarks')
    description = fields.Html('Description')
    invoice_no = fields.Char('Invoice No')
    reference = fields.Char('References')
    certificate_id = fields.Many2one('sgs.certi', 'Reference')
    certificate_no= fields.Char('Certificate No',related='certificate_id.certi_number')
    issue_date = fields.Date('Issue Date',related='certificate_id.issue_date')
    expiry_date = fields.Date('Expiry Date',related='certificate_id.exp_date')
    tax_invoice = fields.Char('Tax Invoice',related='certificate_id.tax_invoice')

    timeline_event_ids = fields.One2many('application.timeline.event', 'application_id', string="Timeline Events")

    start_time = fields.Datetime(string="Start Time", readonly=True)
    end_time = fields.Datetime(string="End Time", readonly=True)
    elapsed_time = fields.Char(string="Elapsed Time (MM:SS)", readonly=True,default='00:00:00')

    payment = fields.Selection([
        ('cr_client','Credit Client'),
        ('no_cr_client','Non Credit-payment Received')
    ])


    # @api.onchange('product_ids')
    # def _onchange_product_ids(self):
    #     for index, line in enumerate(self.product_ids, start=1):
    #         line.sl_no = index

    @api.onchange('evaluation_id')
    def def_onchange_template(self):
        if self.evaluation_id:
            self.description = self.evaluation_id.description

    @api.model
    def create(self, vals):
        """To Create Sequences"""
        if not vals.get('name_bool', False):  # Default to False if 'name_bool' is missing
            vals['name'] = self.env['ir.sequence'].next_by_code('sgs.portal.app') or _('New')

        request = super(SgsApplication, self).create(vals)

        timeline = request.env['application.timeline.event'].create({
            'application_id': request.id,
            'event_name': 'Application is created.',
            'event_date': fields.Datetime.now(),
            'description': '{} created the application.'.format(request.env.user.name),
        })
        request.write({
            'timeline_event_ids': [(4, timeline.id)]
        })
        request.sent_mail_user()
        request.sent_mail_partner()
        return request

    @api.onchange('product_category_id', 'section_id', 'sub_category_id',)
    def onchange_parent_field(self):
        """to autofill values in parent fields of each child fields"""
        if not self.section_id and self.product_category_id:
            section = self.section_id.search([('category_ids', 'in', self.product_category_id.id)], limit=1)
            self.section_id = section.id if section else False

        if not self.product_category_id and self.sub_category_id:
            category = self.product_category_id.search([('sub_category_ids', 'in', self.sub_category_id.id)], limit=1)
            self.product_category_id = category.id if category else False



    @api.model
    def get_attention(self, partner):
        if partner:
            attention = self.env['res.partner'].sudo().search([('parent_id.id', '=', partner)])
            attention_data = [{'id': attention.id, 'name': attention.name} for attention in attention]
            return attention_data
        else:
            []

    @api.model
    def get_product_category(self, section):
        if section:
            category = self.env['sgs.product.category'].search([('section_id.id', '=', section)])

            category_data = [{'id': category.id, 'name': category.name} for category in category]

            return category_data
        else:
            []

    @api.model
    def get_sub_category(self, prod_category):
        if prod_category:
            sub_category = self.env['sgs.sub.category'].search([('category_id.id', '=', prod_category)])

            sub_category_data = [{'id': category.id, 'name': category.name} for category in sub_category]

            return sub_category_data
        else:
            return []


    def cron_to_sent_mail(self):

        today = datetime.today()
        one_month_from_now = today + timedelta(days=30)

        records = self.search([('expiry_date', '=', one_month_from_now.strftime('%Y-%m-%d'))])

        for record in records:
            customer_email = record.partner_id.email

            if customer_email:
                mail_values = {
                    'subject': 'Your Certificate Expiry Reminder',
                    'body_html': '''
                               <p>Dear {},</p>
                               <p>This is a reminder that your certificate is expiring on {}.</p>
                               <p>Please take the necessary steps to renew it.</p>
                               <p>Best regards,<br/>{}</p>
                           '''.format(record.partner_id.name, record.expiry_date,self.env.company.name),
                    'email_to': customer_email,
                }

                mail = self.env['mail.mail'].create(mail_values)
                mail.send()


    def sent_mail_partner(self):
        """Send email to the company"""
        email = self.partner_id.email
        company_name = self.env.company.name

        if email:
            mail_values = {
                'subject': 'New Application Submited',
                'body_html': '''
                    <p>Dear {},</p>
                    <p>We are pleased to inform you that your application has been successfully created.</p>
                    <p>Details of your application are as follows:</p>
                    <ul>
                        <li>Application ID: {}</li>
                        <br/>
                        <li>Submitted by: {}</li>
                        </br/>
                    </ul>
                    <p>If you have any questions or need further assistance, feel free to reach out to us.</p>
                    <p>Best regards,<br/>{}</p>
                '''.format(self.partner_id.name, self.name, self.env.user.name, company_name),
                'email_to': email,
            }

            mail = self.env['mail.mail'].create(mail_values)
            mail.send()

    def sent_mail_user(self):
        """Send email to notify the user that a new application has been created"""
        email = self.env.user.partner_id.email
        company_name = self.env.company.name

        mail_values = {
            'subject': 'New Application Created',
            'body_html': '''
                <p>Dear {},</p>
                <p>This is to inform you that a new application has been successfully created.</p>
                <p>If you need further details or have any questions, please reach out to us.</p>
                <p>Best regards,<br/>{}</p>
            '''.format(self.env.user.name, company_name),
            'email_to': email,
        }

        mail = self.env['mail.mail'].create(mail_values)
        mail.send()



    @api.model
    def get_application_timeline(self, application_id):
        timeline_events = self.env['application.timeline.event'].search([('application_id.id', '=', application_id)])
        timeline_data = []
        for event in timeline_events:
            timeline_data.append({
                'name': event.event_name,
                'date': event.event_date.strftime('%Y-%m-%d %H:%M:%S'),
                'description': event.description,
                'user':event.user_id.name,
            })
        return timeline_data

    # @api.model
    # def get_user_completed_apps(self):
    #     # Retrieve completed applications for the current user
    #     user_id = self.env.uid  # Get the current user's ID
    #     completed_apps = self.search_read([
    #         ('state', '=', 'completed'),
    #         ('user_id', '=', user_id)
    #     ], fields=['name', 'completed'])  # Adjust fields as needed
    #
    #     # Return the data in the desired format
    #     return completed_apps














