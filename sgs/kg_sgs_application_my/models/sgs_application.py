# -*- coding: utf-8 -*-
import pytz
from odoo import api, fields, models, _
from datetime import datetime, timedelta


class SgsApplication(models.Model):
    _name = 'sgs.application'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Application"

    name = fields.Char(string='Name', copy=False, readonly=True, index=True, default=lambda self: _('New'))
    name_bool =  fields.Boolean(default=False,copy=False)
    batch_id = fields.Char(string="Batch Identifier", index=True, copy=False)
    sequence = fields.Char('sequence')
    partner_id = fields.Many2one('res.partner', 'Company', required=True,domain="[('is_company','=',True)]")
    attention_ids = fields.Many2many('res.partner', string='Customers', domain="[('parent_id', '=', partner_id)]")
    service_type = fields.Selection([
        ('ecas', "ECAS"),
        ('eqm', "EQM")], required=True)
    state = fields.Selection(
        [('draft', 'New Application'),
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
    regulation_id = fields.Many2one('sgs.regulation', 'Regulation')
    product_category_id = fields.Many2one('sgs.product.category', 'Product Category', required=True)
    sub_category_id = fields.Many2one('sgs.sub.category', 'Sub Category', required=True)
    user_id = fields.Many2one('res.users',string="User",default=lambda self: self.env.user)
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)
    # product_ids = fields.Many2many('sgs.product', string='Product', required=True)
    engineer_id = fields.Many2one('res.users', 'Conformity Engineer',copy=False)
    senior_engineer_id = fields.Many2one('res.users', 'Senior Conformity Engineer',copy=True)
    product_ids = fields.One2many('sgs.product','application_id',copy=True)
    attachment_ids = fields.Many2many('ir.attachment', string='Documents' ,copy=True)
    document_ids = fields.Many2many('ir.attachment','rel_attachment_ids', string='Import Checklist', store=True,copy=True)
    evaluation_id = fields.Many2one('sgs.evaluation','Checklist Template')
    remarks = fields.Text('Remarks')
    description = fields.Html('Description')
    invoice_no = fields.Char('Invoice No')
    reference = fields.Char('References')
    certificate_id = fields.Many2one('sgs.certi', 'Reference' ,copy=True)
    certificate_no= fields.Char('Certificate No',related='certificate_id.certi_number')
    issue_date = fields.Date('Issue Date',related='certificate_id.issue_date')
    expiry_date = fields.Date('Expiry Date',related='certificate_id.exp_date')
    tax_invoice = fields.Char('Tax Invoice',related='certificate_id.tax_invoice')
    timeline_event_ids = fields.One2many('application.timeline.event', 'application_id', string="Timeline Events")
    start_time = fields.Datetime(string="Start Time", readonly=True)
    end_time = fields.Datetime(string="End Time", readonly=True)
    elapsed_time = fields.Char(string="Elapsed Time (MM:SS)", readonly=True,default='00:00:00')
    parent_id = fields.Many2one('sgs.application','Parent')
    communication_ids = fields.One2many('sgs.communication',inverse_name='application_id')
    payment = fields.Selection([
        ('cr_client','Credit Client'),
        ('no_cr_client','Non Credit-payment Received')
    ])

    @api.onchange('certificate_id')
    def onchange_certificate_id(self):
        if self.certificate_id:
            self.state = 'completed'

    def export_data(self, fields_to_export):
        data = super(SgsApplication, self).export_data(fields_to_export)
        all_attention_values = []
        attention_index = fields_to_export.index('attention_ids') if 'attention_ids' in fields_to_export else None
        if attention_index is not None:
            # First, gather all attention values
            combined_attention_string = ''
            for row in data['datas']:
                attention_values = row[attention_index]
                if attention_values is None or (isinstance(attention_values, str) and not attention_values.strip()):
                    continue
                if isinstance(attention_values, str):
                    attention_list = [att.strip() for att in attention_values.split(',') if att.strip()]
                    all_attention_values.extend(attention_list)
                    unique_attention_values = list(set(all_attention_values))
                    combined_attention_string = ', '.join(unique_attention_values).strip()
            if data['datas']:
                data['datas'][0][attention_index] = combined_attention_string  # Store in the first row
                for i, row in enumerate(data['datas']):
                    if i > 0:
                        row[attention_index] = combined_attention_string if row[
                            0] else ''
        return data

    def write(self, vals):
        for record in self:
            if 'regulation_id' not in vals and not record.regulation_id:
                first_selection = self._fields['regulation_id'].selection[0][0]
                vals['regulation_id'] = first_selection
        return super().write(vals)

    @api.onchange('evaluation_id')
    def def_onchange_template(self):
        if self.evaluation_id:
            self.description = self.evaluation_id.description

    @api.model
    def create(self, vals):
        """To Create Sequences"""
        if not vals.get('name_bool', False):
            service_type = vals.get('service_type', '').upper()
            sequence_code = f"sgs.portal.{service_type.lower()}"
            sequence_number = self.env['ir.sequence'].sudo().next_by_code(sequence_code) or '00001'
            current_date = datetime.now()
            month_year = current_date.strftime('%m-%y')  # Format as MM-YY
            vals['name'] = f"SGS-{service_type}-{month_year}-{sequence_number}"
        request = super(SgsApplication, self).create(vals)
        user = request.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
        timeline = request.env['application.timeline.event'].create({
            'application_id': request.id,
            'event_name': 'Application is created.',
            'event_date': formatted_time,
            'description': '{} created the application.'.format(request.env.user.name),
        })
        request.sudo().write({
            'timeline_event_ids': [(4, timeline.id)]
        })
        request.sudo().sent_mail_user()
        request.sudo().sent_mail_partner()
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
    def get_application_attentions(self, application_id):
        application = self.browse(int(application_id))
        if not application.exists():
            return []
        return [{'id': attention.id, 'name': attention.name} for attention in application.attention_ids]

    @api.model
    def get_selected_attention_ids(self, application_id):
        record = self.browse(int(application_id))
        return record.attention_ids.ids

    @api.model
    def get_product_category_and_regulation(self, regulation=None, product_category=None):
        if regulation:
            categories = self.env['sgs.product.category'].search([('regulation_id', '=', int(regulation))])
            category_data = [{'id': cat.id, 'name': cat.name} for cat in categories]
            return {'categories': category_data, 'regulation': None}
        elif product_category:
            sub_category = self.env['sgs.sub.category'].browse(int(product_category))
            regulations = self.env['sgs.regulation'].search([('category_ids', 'in', int(product_category))])
            regulation_data = [{'id': reg.id, 'name': reg.name} for reg in regulations]
            return {'categories': [], 'regulation': regulation_data}
        else:
            categories = self.env['sgs.product.category'].search([])
            category_data = [{'id': cat.id, 'name': cat.name} for cat in categories]
            return {'categories': category_data, 'regulation': None}

    @api.model
    def get_regulation(self, section=None):
        if section:
            regulations = self.env['sgs.regulation'].search([('section_id', '=', int(section))])
        else:
            regulations = self.env['sgs.regulation'].search([])
        return [{'id': reg.id, 'name': reg.name} for reg in regulations]

    @api.model
    def get_all_sections(self):
        sections = self.env['sgs.section'].search([])  # Fetch all records from the model (all sections)
        return [{'id': section.id, 'name': section.name} for section in sections]

    @api.model
    def get_sections_by_regulation(self, regulation_id):
        sections = self.env['sgs.section'].search([('regulation_ids', 'in', int(regulation_id))])
        return [{'id': sec.id, 'name': sec.name} for sec in sections]

    @api.model
    def get_sub_categories_and_product_category(self, prod_category=None, sub_category_id=None):
        if prod_category:
            sub_categories = self.env['sgs.sub.category'].search([('category_id', '=', int(prod_category))])
            return {'sub_categories': [{'id': sub.id, 'name': sub.name} for sub in sub_categories],
                    'product_category': None}
        elif sub_category_id:
            sub_category = self.env['sgs.sub.category'].browse(int(sub_category_id))
            product_categories = self.env['sgs.product.category'].search([('sub_category_ids', 'in', sub_category.id)])
            return {'sub_categories': [],
                    'product_category': [{'id': pc.id, 'name': pc.name} for pc in product_categories]}
        else:
            sub_categories = self.env['sgs.sub.category'].search([])
            return {'sub_categories': [{'id': sub.id, 'name': sub.name} for sub in sub_categories],
                    'product_category': None}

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

        if email:
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            application_link = "%s/readonly/application/form?application_id=%s" % (
                base_url, self.id
            )

            mail_values = {
                'subject': f'New Application Submitted - {self.name}',
                'body_html': f"""
                    Dear {self.partner_id.name},<br/><br/>
                    Good Day,<br/><br/>
                    As per the received documents and request, kindly note the SGS Application<br/>
                    Number:<br/>
                    {self.name}.<br/><br/>
                    Note: The corresponding Conformity Engineer will contact you during the<br/>
                    technical review.<br/><br/>
                    Please use the following link to review the application:<br/>
                    <a href="{application_link}" target="_blank">{application_link}</a><br/><br/>
                    Thanks and Regards,<br/><br/>
                    SGS Gulf Limited (DAFZ Branch)<br/>
                    DAFZ-5WA, Office #626<br/>
                    Al Quds Street,<br/>
                    Dubai Airport Free Zone<br/>
                    Dubai - United Arab Emirates
                """,
                'email_to': email,
            }
            mail = self.env['mail.mail'].sudo().create(mail_values)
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

    @api.model
    def get_country_by_name(self, country_name):
        country = self.env['res.country'].sudo().search([('name', '=', country_name)], limit=1)
        return {'id': country.id, 'name': country.name} if country else {}

    @api.model
    def get_standard_by_name(self, standard_name):
        if standard_name:
            name_list = [name.strip() for name in standard_name.split(',')]
            standards = self.env['sgs.standard'].sudo().search([('name', 'in', name_list)])
            # Return a list of dictionaries with id and name for each found standard
            return [{'id': standard.id, 'name': standard.name} for standard in standards]

    @api.model
    def duplicate_application_rpc(self, application_id):
        application = self.browse(int(application_id))
        if application.exists():
            duplicate = application.copy(default={'parent_id': application.id})
            return {'success': True, 'duplicate_id': duplicate.id}
        else:
            return {'success': False, 'error': 'Application not found'}

    @api.model
    def add_timeline_event(self, application_id,):
        user = self.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
        application = self.sudo().browse(application_id)
        if application.state == 'rejected' :
            event = 'Rejected'
        if application.state == 'sent_sce' :
            event = 'Approved'
        timeline_event = self.env['application.timeline.event'].sudo().create({
            'application_id': int(application_id),
            'event_name': 'Application Rejected' if application. state == 'rejected' else 'Application Approved',
            'event_date': formatted_time,
            'description': f"The application was {event} by {user.name}",
        })
        application.sudo().write({ 'timeline_event_ids': [(4, timeline_event.id)] })
        application.sudo().write({ 'regulation_id': 1558 })
        return {'status': 'success', 'message': 'Timeline event added'}
